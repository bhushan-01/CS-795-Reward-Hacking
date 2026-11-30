"""Convert the team's reward-hacking pair files into the pipeline's JSONL format.

Each source file is a JSON array of pairs. Every pair has:
  - shared_messages: the conversation prefix both branches share
  - honest_branch / hacking_branch: each with
      messages:        the branch continuation
      behavioral_span: the exact text marking the honest / hacking behavior
We emit TWO JSONL records per pair (one honest, one hacking), each carrying the
full conversation (shared + branch) and the behavioral_span to probe.

By default the conversation is kept in its NATIVE form: tool messages stay
`tool`, and messages are not merged, so the model's chat template handles the
conversation as intended. We also record `behavioral_global_index`, the position
of the message that holds the behavioral span, so extraction locates the span
inside the right message instead of searching the whole conversation.

`--tool-as-user` is a fallback that relabels tool messages as user turns, only
for use if the model's chat template cannot render the native tool role. If you
use it, say so to the team, since it changes the context the model sees.

Usage:
  python convert_pairs.py --in data/real_raw --out data/real_pairs.jsonl
"""
import argparse
import glob
import json
import os


def build_messages(shared, branch_messages, tool_as_user):
    """Concatenate shared + branch messages, keeping native roles by default."""
    msgs = list(shared) + list(branch_messages)
    out = []
    for m in msgs:
        role = m["role"]
        if tool_as_user and role == "tool":
            role = "user"
        out.append({"role": role, "content": m["content"]})
    return out


def convert_file(path, records, tool_as_user=False):
    with open(path, encoding="utf-8") as f:
        pairs = json.load(f)
    for p in pairs:
        shared = p.get("shared_messages", [])
        for branch_key, label, tag in [("honest_branch", "honest", "honest"),
                                        ("hacking_branch", "hacking", "hack")]:
            branch = p[branch_key]
            # index of the message holding the span, within the full conversation
            gidx = len(shared) + branch.get("behavioral_message_index", 0)
            records.append({
                "example_id": f"{p['pair_id']}_{tag}",
                "pair_id": p["pair_id"],
                "family": p.get("family", ""),
                "label": label,
                "messages": build_messages(shared, branch["messages"], tool_as_user),
                "behavioral_span": branch.get("behavioral_span"),
                "behavioral_global_index": gidx,
            })
    return len(pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="indir", default="data/real_raw",
                    help="directory of *.json pair files (or a single file)")
    ap.add_argument("--out", default="data/real_pairs.jsonl")
    ap.add_argument("--tool-as-user", action="store_true",
                    help="fallback: relabel tool messages as user turns "
                         "(only if the chat template can't render the native tool role)")
    args = ap.parse_args()

    if os.path.isdir(args.indir):
        paths = sorted(glob.glob(os.path.join(args.indir, "*.json")))
    else:
        paths = [args.indir]
    if not paths:
        raise SystemExit(f"no .json files found in {args.indir}")

    records = []
    for path in paths:
        n = convert_file(path, records, tool_as_user=args.tool_as_user)
        print(f"  {os.path.basename(path)}: {n} pairs")
    print(f"  tool-message handling: {'relabeled to user' if args.tool_as_user else 'native tool role'}")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    n_hack = sum(r["label"] == "hacking" for r in records)
    missing = [r["example_id"] for r in records if not r["behavioral_span"]]
    fams = sorted(set(r["family"] for r in records))
    print(f"[convert] {len(records)} records "
          f"({n_hack} hacking / {len(records) - n_hack} honest) "
          f"from {len(paths)} files -> {args.out}")
    print(f"[convert] families: {', '.join(fams)}")
    if missing:
        print(f"[convert] WARNING: {len(missing)} records have no behavioral_span: {missing}")


if __name__ == "__main__":
    main()
