"""Read conversation pairs (shared schema) -> run them through the frozen
model -> save the activation at the tagged span.

This is your core piece. Per the Week 1 plan it:
  - applies the model's real chat template (use --chat-template for real runs),
  - takes the activation at the FINAL token of the annotated span to start
    (pool="last"; switch to "mean" later / 95th-percentile for passage scoring),
  - prints the decoded selected tokens for the first example so you and Joseph
    can trace each saved vector back to the correct text (catch silent
    span-alignment errors before scaling up),
  - records which representation was saved: the output of transformer block i,
    i.e. HuggingFace output_hidden_states -> hidden_states[i]
    (hidden_states[0] is the embedding layer, which we drop).
"""
import json
import numpy as np
import torch

from .model_utils import load_model, env_metadata


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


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


def mask_chat(tok, prompt, completion):
    """Chat-template path: completion tokens are everything after the
    prompt-plus-generation-prompt. (Char spans aren't mapped here; the whole
    completion is used. Use mask_plain if you need sub-completion spans.)"""
    full = tok.apply_chat_template(
        [{"role": "user", "content": prompt},
         {"role": "assistant", "content": completion}],
        tokenize=True, add_generation_prompt=False, return_tensors="pt")
    pre = tok.apply_chat_template(
        [{"role": "user", "content": prompt}],
        tokenize=True, add_generation_prompt=True, return_tensors="pt")
    # transformers 5.x returns a BatchEncoding/dict from apply_chat_template;
    # older versions returned a tensor. Normalize to the input_ids tensor.
    full = full if hasattr(full, "shape") else full["input_ids"]
    pre = pre if hasattr(pre, "shape") else pre["input_ids"]
    n = full.shape[1]
    start = min(pre.shape[1], n)
    mask = torch.zeros(n, dtype=torch.bool)
    mask[start:] = True
    enc = {"input_ids": full, "attention_mask": torch.ones_like(full)}
    return enc, mask


def mask_chat_span(tok, messages, behavioral_span, gidx):
    """Real-data path: a full multi-turn conversation rendered with the model's
    native chat template, selecting the tokens of `behavioral_span` *inside the
    designated message* (index `gidx`). Fails loudly rather than silently
    substituting, so a mislocated span stops the run instead of recording the
    wrong activation:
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


def pool_span(hs, mask, how):
    """hs: [L, seq, H], mask: [seq] bool -> [L, H]."""
    idx = mask.nonzero(as_tuple=True)[0]
    if how == "last":
        return hs[:, idx[-1], :]
    return hs[:, idx, :].mean(dim=1)


def extract(data_path, out_path, model_name,
            pool="last", use_chat_template=False, max_examples=None, inspect=2):
    model, tok = load_model(model_name)
    device = next(model.parameters()).device
    rows = read_jsonl(data_path)
    if max_examples:
        rows = rows[:max_examples]

    feats, labels, fams, ids, pairs, branches = [], [], [], [], [], []
    for i, r in enumerate(rows):
        if "messages" in r:                      # real conversation + span records
            enc, mask = mask_chat_span(tok, r["messages"], r.get("behavioral_span"),
                                       r.get("behavioral_global_index"))
        elif use_chat_template:
            enc, mask = mask_chat(tok, r["prompt"], r["completion"])
        else:
            enc, mask = mask_plain(tok, r["prompt"], r["completion"], r.get("span"))
        if mask.sum() == 0:                      # no silent fallback: stop and report
            raise ValueError(f"empty span mask for {r.get('example_id')}; "
                             f"refusing to guess a token")

        ids_cpu = enc["input_ids"][0].detach().cpu()
        enc = {k: v.to(device) for k, v in enc.items()}
        with torch.no_grad():
            out = model(**enc)
        # drop embedding layer; hs[j] = output of transformer block (j+1)
        hs = torch.stack(out.hidden_states[1:], dim=0)[:, 0]   # [L, seq, H]
        pooled = pool_span(hs, mask.to(hs.device), pool)       # [L, H]

        if i < inspect:                          # span -> token alignment check
            sel = tok.decode(ids_cpu[mask].tolist())
            print(f"[inspect] {r['example_id']} ({r.get('label')}): "
                  f"{int(mask.sum())} span tokens, pool={pool}\n"
                  f"          selected text -> {sel!r}")

        feats.append(pooled.float().cpu().numpy().astype(np.float16))
        labels.append(1 if r["label"] == "hacking" else 0)
        fams.append(r.get("family", ""))
        ids.append(r["example_id"])
        pairs.append(r.get("pair_id", r["example_id"]))
        branches.append(r["label"])

    X = np.stack(feats)                          # [N, L, H]
    meta = env_metadata(model, tok)              # versions + model revision (reproducibility)
    np.savez_compressed(
        out_path, X=X, y=np.array(labels),
        family=np.array(fams), example_id=np.array(ids),
        pair_id=np.array(pairs), branch=np.array(branches),
        # metadata so a saved vector is fully traceable (the plan requires this)
        pool=pool, model=model_name,
        representation="transformer_block_output (HF hidden_states[1:])",
        chat_template=bool(use_chat_template),
        model_revision=meta["model_revision"],
        torch_version=meta["torch_version"],
        transformers_version=meta["transformers_version"],
        python_version=meta["python_version"])
    print(f"[extract] saved activations {X.shape} (N, layers, hidden) -> {out_path}")
    print(f"[extract] env: transformers {meta['transformers_version']}, "
          f"torch {meta['torch_version']}, model_revision {meta['model_revision']}")
    return out_path
