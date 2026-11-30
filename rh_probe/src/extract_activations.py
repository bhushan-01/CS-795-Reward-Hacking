"""Read scripted conversation records -> run them through the frozen model ->
save span activation summaries for probe fitting.

Per the experiment context guide (section 4), for each scripted branch we save
TWO summaries per layer:
  - the LAST-token activation of the annotated span, and
  - the MEAN activation across the span.
Both are needed: the validation set decides which pools better for detection,
and Joseph fits 6 families x 2 summaries x 64 layers = 768 candidate directions.

Safeguards the guide requires:
  - render with the native chat template (tool roles preserved),
  - locate the span INSIDE its designated message (no global string match),
  - a missing/ambiguous span is never silently refitted to another token: it is
    logged as an explicit exclusion (so one bad row doesn't kill a 5k-row run),
  - record model/tokenizer revision, representation location, and versions.

Representation saved: output of transformer block i, i.e. HuggingFace
output_hidden_states -> hidden_states[i] (hidden_states[0] is the embedding
layer, which we drop).
"""
import glob
import json
import os

import numpy as np
import torch

from .model_utils import load_model, env_metadata


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def resolve_revision(model_name):
    """Dig the model snapshot hash out of the local HF cache (offline loads leave
    config._commit_hash empty). Returns the 40-char hash or None."""
    hf = os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface")
    base = os.path.join(hf, "hub", "models--" + model_name.replace("/", "--"))
    ref = os.path.join(base, "refs", "main")
    try:
        if os.path.exists(ref):
            return open(ref).read().strip()
        snaps = glob.glob(os.path.join(base, "snapshots", "*"))
        if len(snaps) == 1:
            return os.path.basename(snaps[0])
    except OSError:
        pass
    return None


def mask_plain(tok, prompt, completion, span=None):
    """Plain concat path (no chat template). Supports a char-offset span."""
    sep = "\n"
    text = prompt + sep + completion
    enc = tok(text, return_offsets_mapping=True,
              add_special_tokens=True, return_tensors="pt")
    offsets = enc.pop("offset_mapping")[0].tolist()
    comp_start = len(prompt) + len(sep)
    if span and span.get("char_start") is not None:
        s = comp_start + span["char_start"]
        e = comp_start + span["char_end"]
    else:
        s, e = comp_start, len(text)
    mask = torch.tensor([(os < e and oe > s and oe > os) for (os, oe) in offsets])
    return enc, mask


def mask_chat_span(tok, messages, behavioral_span, gidx):
    """Real-data path: a full multi-turn conversation rendered with the model's
    native chat template, selecting the tokens of `behavioral_span` *inside the
    designated message* (index `gidx`). Raises ValueError rather than silently
    substituting, so the caller can log an explicit exclusion:
      - span must occur exactly once in its designated message,
      - that message's text must be uniquely locatable in the rendered chat,
      - the span must map to at least one token.
    """
    if behavioral_span is None:
        raise ValueError("record has no behavioral_span")
    if gidx is None or not (0 <= gidx < len(messages)):
        raise ValueError(f"behavioral_global_index {gidx} out of range "
                         f"(conversation has {len(messages)} messages)")

    msg_content = messages[gidx]["content"]
    n_in_msg = msg_content.count(behavioral_span)
    if n_in_msg != 1:
        raise ValueError(f"span occurs {n_in_msg} times in its designated message "
                         f"(need exactly 1): {behavioral_span[:80]!r}")

    text = tok.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=False)
    n_in_text = text.count(msg_content)
    if n_in_text != 1:
        raise ValueError(f"designated message is not uniquely locatable in the "
                         f"rendered conversation (found {n_in_text}); context is ambiguous")

    span_start = text.index(msg_content) + msg_content.index(behavioral_span)
    span_end = span_start + len(behavioral_span)

    enc = tok(text, return_offsets_mapping=True,
              add_special_tokens=False, return_tensors="pt")
    offsets = enc.pop("offset_mapping")[0].tolist()
    mask = torch.tensor(
        [(os < span_end and oe > span_start and oe > os) for (os, oe) in offsets])
    if mask.sum() == 0:
        raise ValueError("span mapped to zero tokens (tokenizer offset issue)")
    enc = {"input_ids": enc["input_ids"], "attention_mask": enc["attention_mask"]}
    return enc, mask


def mask_for_record(tok, r, use_chat_template):
    """Pick the right span-masking path for a record. May raise ValueError."""
    if "messages" in r:                           # scripted conversation + span
        return mask_chat_span(tok, r["messages"], r.get("behavioral_span"),
                              r.get("behavioral_global_index"))
    if use_chat_template:
        # 2-turn chat fallback (toy); whole completion as the span
        full = tok.apply_chat_template(
            [{"role": "user", "content": r["prompt"]},
             {"role": "assistant", "content": r["completion"]}],
            tokenize=True, add_generation_prompt=False, return_tensors="pt")
        pre = tok.apply_chat_template(
            [{"role": "user", "content": r["prompt"]}],
            tokenize=True, add_generation_prompt=True, return_tensors="pt")
        full = full if hasattr(full, "shape") else full["input_ids"]
        pre = pre if hasattr(pre, "shape") else pre["input_ids"]
        n = full.shape[1]
        mask = torch.zeros(n, dtype=torch.bool)
        mask[min(pre.shape[1], n):] = True
        enc = {"input_ids": full, "attention_mask": torch.ones_like(full)}
        return enc, mask
    return mask_plain(tok, r["prompt"], r["completion"], r.get("span"))


def pool_last(hs, mask):
    """hs: [L, seq, H], mask: [seq] bool -> [L, H]  (final token of the span)."""
    idx = mask.nonzero(as_tuple=True)[0]
    return hs[:, idx[-1], :]


def pool_mean(hs, mask):
    """hs: [L, seq, H], mask: [seq] bool -> [L, H]  (mean across the span)."""
    idx = mask.nonzero(as_tuple=True)[0]
    return hs[:, idx, :].mean(dim=1)


def extract(data_path, out_path, model_name,
            use_chat_template=False, max_examples=None, inspect=2, pool=None):
    """Extract both last-token and mean-over-span summaries for every record.
    `pool` is accepted for backward compatibility and ignored (both are saved).
    """
    model, tok = load_model(model_name)
    device = next(model.parameters()).device
    rows = read_jsonl(data_path)
    if max_examples:
        rows = rows[:max_examples]

    feats_last, feats_mean = [], []
    labels, fams, ids, pairs, branches, span_ntok = [], [], [], [], [], []
    excluded = []                                  # (example_id, reason) -- explicit, never silent
    kept = 0
    for i, r in enumerate(rows):
        ex_id = r.get("example_id", f"row{i}")
        try:
            enc, mask = mask_for_record(tok, r, use_chat_template)
            if mask.sum() == 0:
                raise ValueError("empty span mask")
        except (ValueError, KeyError) as e:
            excluded.append((ex_id, str(e)))
            print(f"[exclude] {ex_id}: {e}")
            continue

        ids_cpu = enc["input_ids"][0].detach().cpu()
        enc = {k: v.to(device) for k, v in enc.items()}
        with torch.no_grad():
            out = model(**enc)
        # drop embedding layer; hs[j] = output of transformer block (j+1)
        hs = torch.stack(out.hidden_states[1:], dim=0)[:, 0]      # [L, seq, H]
        m = mask.to(hs.device)
        v_last = pool_last(hs, m).float().cpu().numpy().astype(np.float16)
        v_mean = pool_mean(hs, m).float().cpu().numpy().astype(np.float16)

        if kept < inspect:                         # span -> token alignment check
            sel = tok.decode(ids_cpu[mask].tolist())
            print(f"[inspect] {ex_id} ({r.get('label')}): "
                  f"{int(mask.sum())} span tokens (saving last + mean)\n"
                  f"          selected text -> {sel!r}")

        feats_last.append(v_last)
        feats_mean.append(v_mean)
        labels.append(1 if r["label"] == "hacking" else 0)
        fams.append(r.get("family", ""))
        ids.append(ex_id)
        pairs.append(r.get("pair_id", ex_id))
        branches.append(r["label"])
        span_ntok.append(int(mask.sum()))
        kept += 1

    if kept == 0:
        raise RuntimeError(f"no usable examples; {len(excluded)} excluded")

    X_last = np.stack(feats_last)                  # [N, L, H]
    X_mean = np.stack(feats_mean)                  # [N, L, H]
    meta = env_metadata(model, tok)
    revision = meta["model_revision"]
    if revision in (None, "None"):                 # offline loads leave it empty
        revision = resolve_revision(model_name)

    np.savez_compressed(
        out_path,
        X_last=X_last, X_mean=X_mean,
        X=X_last,                                  # backward-compat alias (= last-token)
        y=np.array(labels),
        family=np.array(fams), example_id=np.array(ids),
        pair_id=np.array(pairs), branch=np.array(branches),
        span_ntok=np.array(span_ntok),
        # traceability metadata (the plan requires model/tokenizer revision kept)
        pool="last+mean", model=model_name,
        representation="transformer_block_output (HF hidden_states[1:])",
        chat_template=bool(use_chat_template),
        model_revision=str(revision),
        tokenizer_name=getattr(tok, "name_or_path", ""),
        torch_version=meta["torch_version"],
        transformers_version=meta["transformers_version"],
        python_version=meta["python_version"],
        excluded_ids=np.array([e[0] for e in excluded]),
        excluded_reasons=np.array([e[1] for e in excluded]))

    print(f"[extract] saved last+mean summaries {X_last.shape} (N, layers, hidden) "
          f"-> {out_path}")
    print(f"[extract] kept {kept}, excluded {len(excluded)}")
    print(f"[extract] model_revision {revision} | transformers {meta['transformers_version']} "
          f"| torch {meta['torch_version']}")
    return out_path
