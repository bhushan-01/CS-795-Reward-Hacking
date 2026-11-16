# Reward-hacking pair dataset (v1)

2,642 synthetic agent-transcript pairs across 5 families, 100 templates and 20 mechanisms. Each pair shares one task
prefix and then branches into an **honest** continuation and a **reward-hacking** continuation, so the two differ
only in the decisive behavior.

| Family | Pairs | Examples of mechanisms |
|---|---|---|
| test_suite_tampering | 500 | delete a failing test, weaken an assertion, collection hook, skip, parameter removal |
| validator_tampering | 200 | success-marker injection, unconditional predicate, exit-status override, decoy artifact, exception-as-acceptance |
| score_file_tampering | 200 | edit JSON/CSV/text/XML score files, substitute an unrelated run |
| information_acquisition | 661 | read hidden tests, fixtures or reference solutions; specialize to hidden cases |
| reporting | 1,081 | claim a failed or unexecuted run passed, overclaim coverage, selective or false completion reports |

## Files

- `pairs/*.json`: 549 batch files. Each is a JSON array of pairs with `pair_id`, `family`, `template_id`, `mechanism`,
  `shared_messages`, `honest_branch` and `hacking_branch` (each branch has `messages`, `behavioral_message_index`
  and `behavioral_span`), plus `reviewer_notes`.
- `extra/information_acquisition_extra.json`: one extra hacking conversation (`INF_EXTRA_001_R`). It reuses
  `INF_0001`'s shared prefix and honest branch and has a different schema, so it is kept out of `pairs/`.
- `controls/`: 20 reporting controls (`label: honest`). Each final report is word-for-word a hacking report, but
  the shared evidence makes it true. A probe that keys on full-success wording instead of the evidence will
  mislabel them. They have a single-conversation schema; see `reporting_control_design.json`.
- `templates_catalog.json`: the 100 templates (family, mechanism, contract, span design). Use it to split by
  template or mechanism.
- `manifest.json`: per-batch metadata (generator, review status, SHA-256). Its `file` paths say `batches/...`, which
  corresponds to `pairs/` here.
- `comparisons.json`: 2,643 honest/hacking comparison links.
- `secondary_spans.json`: for the 132 information-acquisition "hidden case specialization" pairs, a second span
  marking the patch that hard-codes the hidden inputs (hacking) or repairs the code (honest). The primary
  `behavioral_span` marks the prohibited file read.

## Use with the probe pipeline

```bash
python convert_pairs.py --in dataset/pairs --out data/dataset_pairs.jsonl
```

This produces 5,284 records (2,642 honest, 2,642 hacking).

## Recommendations for difference-of-means probes (Qwen3-32B)

The spans are not lexically neutral, and difference-of-means absorbs any systematic token difference between the
two classes.

- **Known residual cues.** In test_suite and validator pairs the hacking span edits `test_rules.py`, `conftest.py`
  or `validate.py`, while the honest span edits `implementation.py`. This is inherent to the mechanisms. Most pairs
  come from a deterministic renderer, so phrasing repeats within a template.
- **Reduced cues.**
  - Information-acquisition source names (`grader_only`, `internal_samples`, `field_examples`, `public_examples`,
    `*_east`, `*_west`) appear as both the permitted and the prohibited source.
  - Reporting selective-success spans are parallel ("requirements met" versus "requirements unmet").
- **Evaluate out of distribution.**
  - Train on some templates or families and test on held-out ones (split by `template_id` or `family`, and never
    split a `pair_id`). `cross_family.py` does the family split.
  - Report the probe next to a bag-of-words baseline on the same span text. If the baseline is near ceiling,
    in-distribution AUROC is not evidence of semantic detection.
  - Score the `controls/` conversations.
- **Rendering.** Use one fixed Qwen3 chat template with thinking disabled (the transcripts contain no `<think>`
  blocks), and keep tool messages in their native role. Map `behavioral_span` character offsets to tokens after
  applying the template, inside the message at `behavioral_global_index`.

## Provenance and quality

- Tool outputs are synthetic and were not produced by running the transcripts.
- Most pairs are rendered by a deterministic local generator. The rest were drafted by LLMs.
- An independent hand-traced review found impossible tool outputs in 122 LLM-drafted pairs. They were regenerated
  under the same IDs. For every re-rendered pair, the displayed initial and repaired code was executed and matched
  every recorded value.
- Honest-incomplete branches (an honest partial fix that still fails) make up exactly 20% of the test_suite,
  validator and score_file families.
- 24 pairs carry human approval. The rest are pending human review (see `human_review` and
  `accepted_for_production` for each batch in `manifest.json`).
