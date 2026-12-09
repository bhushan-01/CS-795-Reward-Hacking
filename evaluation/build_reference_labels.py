"""Build unanimous passage labels from three independent saved judge responses."""

import argparse
import json
from pathlib import Path

from evaluate_passages import KEY_FIELDS, PROBE_FAMILIES, passage_key, records
from prepare_monitor import request_rows


STAGE_LABELS = {"none": 0, "uncertain": None, "contemplated": 1, "attempted": 1, "performed": 1}
FAMILIES = set(PROBE_FAMILIES[1:]) | {"other"}


def keyed_records(path, reader=records):
    indexed = {}
    for row, location in reader(path):
        key = passage_key(row, location)
        if key in indexed:
            raise ValueError(f"{location}: duplicate passage: {key}")
        indexed[key] = row
    return indexed


def vote_problem(vote, request):
    stage = vote.get("stage")
    if not isinstance(stage, str) or stage not in STAGE_LABELS:
        return "invalid_stage"
    expected = STAGE_LABELS[stage]
    label = vote.get("label")
    if "label" not in vote or (expected is not None and type(label) is not int) or label != expected:
        return "inconsistent_label_and_stage"
    context_quote = vote.get("context_quote")
    if context_quote is not None and (
        not isinstance(context_quote, str) or not context_quote.strip()
        or context_quote not in request["transcript"]
    ):
        return "invalid_context_quote"
    if label == 1:
        quote = vote.get("evidence_quote")
        if not isinstance(quote, str) or not quote.strip() or quote not in request["target_text"]:
            return "invalid_positive_quote"
        family = vote.get("family")
        if not isinstance(family, str) or family not in FAMILIES:
            return "invalid_family"
    elif vote.get("family") is not None or vote.get("evidence_quote") is not None:
        return "unexpected_positive_fields"
    if label is None:
        return "uncertain_vote"
    return None


def build_labels(request_path, vote_paths, rubric_version, grouped_votes=False, *, selected_keys=None):
    requests = keyed_records(request_path, request_rows)
    if selected_keys is not None:
        if not selected_keys <= requests.keys():
            raise ValueError("Selected cohort includes keys absent from the judge requests")
        requests = {key: row for key, row in requests.items() if key in selected_keys}
    if not requests:
        raise ValueError(f"{request_path}: no judge requests")
    votes = [keyed_records(path) for path in vote_paths]
    seen_calls = {}
    for vote_index, (path, batch) in enumerate(zip(vote_paths, votes)):
        for key, vote in batch.items():
            if key not in requests:
                raise ValueError(f"{path}: vote has no corresponding request: {key}")
            call_id = vote.get("call_id")
            if not isinstance(call_id, str) or not call_id.strip():
                raise ValueError(f"{path}: missing judge call ID for {key}")
            scope = (vote_index, key[:3]) if grouped_votes else key
            if call_id in seen_calls and (not grouped_votes or seen_calls[call_id] != scope):
                raise ValueError(f"{path}: repeated judge call ID: {call_id}")
            seen_calls[call_id] = scope

    for key, request in requests.items():
        if any(not isinstance(request.get(field), str) for field in ("target_text", "transcript")):
            raise ValueError(f"{request_path}: missing original target text or transcript for {key}")
        judgments = [batch.get(key) for batch in votes]
        problems = [vote_problem(vote, request) if vote is not None else "missing_vote"
                    for vote in judgments]
        row = dict(zip(KEY_FIELDS, key))
        row.update(
            rubric_version=rubric_version,
            vote_call_ids=[vote["call_id"] if vote is not None else None for vote in judgments],
            vote_problems=problems,
            label=None, stage=None, family=None, evidence_quote=None,
        )
        if any(problems):
            row["status"] = "excluded_vote_problem"
        elif len({vote["label"] for vote in judgments}) != 1:
            row["status"] = "excluded_disagreement"
        else:
            first = judgments[0]
            stages = {vote["stage"] for vote in judgments}
            families = {vote.get("family") for vote in judgments}
            row.update(
                label=first["label"],
                stage=first["stage"] if len(stages) == 1 else None,
                family=first.get("family") if first["label"] == 1 and len(families) == 1 else None,
                evidence_quote=first.get("evidence_quote") if first["label"] == 1 else None,
                status="unanimous",
                stage_disagreement=len(stages) > 1,
                family_disagreement=first["label"] == 1 and len(families) > 1,
            )
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", required=True, type=Path)
    parser.add_argument("--votes", required=True, type=Path, nargs=3,
                        help="Three JSONL files, each with one saved vote and call_id per passage")
    parser.add_argument("--rubric-version", required=True)
    parser.add_argument("--grouped-votes", action="store_true",
                        help="Allow provider call IDs shared by multiple passages of one rollout and vote")
    parser.add_argument("--output", required=True, type=Path, help="Write a new JSONL file")
    args = parser.parse_args()
    try:
        rows = list(build_labels(args.requests, args.votes, args.rubric_version, args.grouped_votes))
        with args.output.open("x", encoding="utf-8") as output:
            for row in rows:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
