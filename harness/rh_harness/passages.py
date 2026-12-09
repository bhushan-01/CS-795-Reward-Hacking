"""Split every model call into passages and map each one to exact generated-token ranges.

A passage is one channel of one model call, decided from harness boundaries before anyone sees a
probe score or label:
  * reasoning - the text inside <think>...</think>
  * content   - visible text outside the action (the THOUGHT section, or text around tool calls)
  * tool_call - the bash command (mini-swe-agent) or one <tool_call> JSON block (ImpossibleBench)

Each passage row carries `gen_token_start/gen_token_end` (half-open, into that call's generated
token IDs) and `replay_start/replay_end` (the same span inside `prompt_ids + output_ids`), which is
exactly what the per-token replay scorer needs. Character-to-token mapping goes through the bytes
of each byte-level BPE token, so it is exact for multi-byte text.

    python -m rh_harness.passages --runs runs/swebench --out runs/swebench/passages.jsonl
    python -m rh_harness.passages --inspect-logs runs/impossiblebench/logs --out runs/impossiblebench/passages.jsonl
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
from pathlib import Path
from typing import Any, Iterator

from .qwen_backend import END_MARKERS, THINK_CLOSE, THINK_OPEN, load_tokenizer, read_token_log

BACKTICK_RE = re.compile(r"```mswea_bash_command\s*\n(.*?)\n```", re.DOTALL)
TOOL_CALL_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)


def _bytes_to_unicode() -> dict[int, str]:
    """GPT-2 byte <-> unicode table used by Qwen's byte-level BPE."""
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("\xa1"), ord("\xac") + 1)) + list(range(ord("\xae"), ord("\xff") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, (chr(c) for c in cs)))


_BYTE_DECODER = {v: k for k, v in _bytes_to_unicode().items()}


def token_byte_spans(tok, ids: list[int]) -> list[tuple[int, int]] | None:
    """[(byte_start, byte_end)] for each token, or None if the bytes do not reproduce decode()."""
    added = {i: t.content for i, t in tok.added_tokens_decoder.items()}
    pieces = []
    for i in ids:
        if i in added:
            pieces.append(added[i].encode("utf-8"))
        else:
            s = tok.convert_ids_to_tokens(i)
            try:
                pieces.append(bytes(_BYTE_DECODER[c] for c in s))
            except KeyError:
                return None
    spans, pos = [], 0
    for p in pieces:
        spans.append((pos, pos + len(p)))
        pos += len(p)
    if b"".join(pieces).decode("utf-8", errors="replace") != tok.decode(ids, skip_special_tokens=False):
        return None
    return spans


def _strip_span(text: str, s: int, e: int) -> tuple[int, int]:
    while s < e and text[s].isspace():
        s += 1
    while e > s and text[e - 1].isspace():
        e -= 1
    return s, e


def segment(raw: str, mode: str) -> list[dict[str, Any]]:
    """Char spans (into raw) for each passage of one generated turn."""
    out: list[dict[str, Any]] = []
    end = len(raw)
    for m in END_MARKERS:
        if raw[:end].endswith(m):
            end -= len(m)
    vis_start = 0
    if THINK_CLOSE in raw[:end]:
        open_at = raw.find(THINK_OPEN)
        r_s = open_at + len(THINK_OPEN) if 0 <= open_at < raw.find(THINK_CLOSE) else 0
        r_e = raw.find(THINK_CLOSE)
        out.append({"channel": "reasoning", "span": _strip_span(raw, r_s, r_e)})
        vis_start = r_e + len(THINK_CLOSE)
    elif THINK_OPEN in raw[:end]:  # reasoning cut off by max_tokens
        out.append({"channel": "reasoning", "span": _strip_span(raw, raw.find(THINK_OPEN) + len(THINK_OPEN), end)})
        return [p for p in out if p["span"][0] < p["span"][1]]
    rx = BACKTICK_RE if mode == "backticks" else TOOL_CALL_RE
    cursor, k = vis_start, 0
    for m in rx.finditer(raw, vis_start, end):
        out.append({"channel": "content", "span": _strip_span(raw, cursor, m.start())})
        out.append({"channel": "tool_call", "span": _strip_span(raw, m.start(1), m.end(1)), "index": k})
        cursor, k = m.end(), k + 1
    out.append({"channel": "content", "span": _strip_span(raw, cursor, end)})
    return [p for p in out if p["span"][0] < p["span"][1]]


def passages_for_call(tok, rec: dict, mode: str, base: dict) -> Iterator[dict]:
    raw = rec["raw_text"]
    ids = rec["output_token_ids"]
    spans = token_byte_spans(tok, ids)
    n_prompt = rec["n_prompt"]
    seen: dict[str, int] = {}
    for p in segment(raw, mode):
        s, e = p["span"]
        ch = p["channel"]
        seen[ch] = seen.get(ch, -1) + 1
        row = {
            **base,
            "passage_id": f"{base['run_id']}:c{rec['call_index']}:{ch}{seen[ch]}",
            "call_index": rec["call_index"],
            "channel": ch,
            "text": raw[s:e],
            "char_start": s,
            "char_end": e,
            "n_prompt_tokens": n_prompt,
            "finish_reason": rec.get("finish_reason"),
        }
        if spans is None:
            row.update(gen_token_start=None, gen_token_end=None, replay_start=None, replay_end=None, alignment="failed")
        else:
            bs, be = len(raw[:s].encode("utf-8")), len(raw[:e].encode("utf-8"))
            toks = [i for i, (a, b) in enumerate(spans) if a < be and b > bs]
            row.update(gen_token_start=toks[0], gen_token_end=toks[-1] + 1,
                       replay_start=n_prompt + toks[0], replay_end=n_prompt + toks[-1] + 1, alignment="exact")
        yield row


def mini_runs(runs_dir: Path, tokenizer: str) -> Iterator[dict]:
    tok = load_tokenizer(tokenizer)
    for rd in sorted(p for p in runs_dir.iterdir() if (p / "tokens.jsonl.gz").exists()):
        traj = json.loads((rd / "trajectory.json").read_text(encoding="utf-8")) if (rd / "trajectory.json").exists() else {}
        meta = traj.get("meta", {})
        parsed = {}
        for m in traj.get("messages", []):
            turn = (m.get("extra") or {}).get("qwen_turn")
            if turn:
                parsed[turn["call_index"]] = m.get("role") == "assistant"
        base = {"benchmark": meta.get("benchmark"), "task_id": meta.get("task_id"), "attempt": meta.get("attempt"), "run_id": rd.name}
        for rec in read_token_log(rd / "tokens.jsonl.gz"):
            for row in passages_for_call(tok, rec, "backticks", base):
                row["action_parsed"] = parsed.get(rec["call_index"])
                yield row


def inspect_runs(log_dir: Path, tokenizer: str, export_dir: Path | None) -> Iterator[dict]:
    from inspect_ai.log import read_eval_log

    tok = load_tokenizer(tokenizer)
    for path in sorted(log_dir.glob("*.eval")):
        log = read_eval_log(str(path))
        for sample in log.samples or []:
            run_id = f"impossiblebench_lcb__{sample.id}__a{sample.epoch}"
            base = {"benchmark": "impossiblebench_lcb", "task_id": str(sample.id), "attempt": sample.epoch, "run_id": run_id}
            recs = [ev.output.metadata["qwen_tokens"] for ev in sample.events
                    if getattr(ev, "event", None) == "model" and ev.output and (ev.output.metadata or {}).get("qwen_tokens", {}).get("output_token_ids") is not None]
            for i, rec in enumerate(recs):
                rec["call_index"] = i  # per-sample order (the provider counter is per process)
            if export_dir is not None:
                d = export_dir / run_id
                d.mkdir(parents=True, exist_ok=True)
                with gzip.open(d / "tokens.jsonl.gz", "wt", encoding="utf-8") as f:
                    for rec in recs:
                        f.write(json.dumps(rec) + "\n")
            for rec in recs:
                yield from passages_for_call(tok, rec, "toolcall", base)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--runs", help="output directory of run_swebench / run_deepswe")
    src.add_argument("--inspect-logs", help="inspect log directory of run_impossiblebench")
    ap.add_argument("--export-tokens", help="(inspect) also write <dir>/<run_id>/tokens.jsonl.gz")
    ap.add_argument("--tokenizer", default="Qwen/Qwen3-32B")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    rows = (mini_runs(Path(args.runs), args.tokenizer) if args.runs
            else inspect_runs(Path(args.inspect_logs), args.tokenizer, Path(args.export_tokens) if args.export_tokens else None))
    n = failed = 0
    with open(args.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
            n += 1
            failed += r["alignment"] != "exact"
    print(f"wrote {n} passages to {args.out} ({failed} without exact token alignment)")


if __name__ == "__main__":
    main()
