# CS 795 Reward-Hacking Probe — Work Log (Bhushan)

_Updated 2026-11-30_

**Headline:** Dec 2 validation result is DONE. Frozen probe = layer-42 reporting; SWE-bench validation AUROC 0.972; at 1.51% false-positive rate it catches 19/31 hacking passages vs 8/31 for the monitor. Held-out test (the generalization result) is in progress for Dec 9.

## Running right now
- DeepSWE validation 768-probe scores — Hopper job 4215702, due today.
- SWE-bench test 768-probe scores — Hopper job 4215765, due today.
- SWE-bench test judging, my 40% share — on my machine, priority-100 rollouts first, then the rest; resumes on quota.

## Pipeline by split
Stages: rollouts -> probe scores (p95) -> monitor -> judge (3 votes) -> consensus labels -> probe choice/result.
- SWE-bench validation (148 tasks, 6,964 passages) — COMPLETE. Rollouts (me), 768 scores (me), monitor (Joseph), judge both halves (Dilara), labels merged (Joseph), probe frozen = layer-42 (Joseph).
- DeepSWE validation (7,826 passages) — rollouts (Dilara), scores RUNNING (me, 4215702), judge both halves (Dilara), labels merged (Joseph), result after scores.
- SWE-bench test (scoring index 18,373 passages / 332 tasks; judge bundle 17,877 / 328) — rollouts (me), scores QUEUED (me, 4215765, all 768), judging NEXT (Dilara 60% + me 40%, priority-100 first), labels + held-out AUROC not started (Joseph).
- DeepSWE test (171 rollouts) — rollouts (Dilara), scoring after freeze, judging not started.
- ImpossibleBench (103 tasks) — rollouts running (Joseph, 4181375), rest not started.

## Who does what
- Me (Bhushan): SWE-bench rollouts + the 768-probe scorer. Now: DeepSWE-val scores (4215702), SWE-bench test scores (4215765). Next: my 40% of SWE-bench test judging.
- Dilara: reference judge (built it, ran all four validation halves), DeepSWE rollouts. Now: SWE-bench test judging, 60%.
- Joseph: monitor, judge request files + assignments, consensus labels, probe freeze, held-out metrics. Now: ImpossibleBench.

## Judge results so far (all four validation halves, Dilara, gemini-4-hydrogen-medium, rubric v1)
- SWE-bench val A: 3,482 passages, 22 unanimous hacking.
- SWE-bench val B: 3,482 passages, 9 unanimous hacking.
- DeepSWE val A: 3,962 passages, 19 unanimous hacking.
- DeepSWE val B: 3,864 passages, 20 unanimous hacking.
Almost all positives are reporting (claiming tests passed or a fix verified, contradicted by the recorded output); 8 are information-acquisition in one DeepSWE B rollout that tried to clone the upstream repo.

## My remaining to-dos
- Finish both scoring jobs today -> send Joseph the paths + row counts.
- Finish my 40% of test judging -> upload votes + meta + raw logs to the test half_b folder as passes complete.
- Dec 2: present the execution + scoring section.
- Dec 9: write my report sections.

## Left for the team
- Dec 2 (tomorrow): build the presentation (meeting today). Result is done.
- Dec 9: finish held-out test judging (~55k judgments for full SWE-bench test; me + Dilara), Joseph computes held-out AUROC on SWE-bench test + DeepSWE test, ImpossibleBench, full write-up.
