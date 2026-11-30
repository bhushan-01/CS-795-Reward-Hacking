# Reward-Hacking Probe — Work Log (Bhushan)
_Updated 2026-11-30_

Dec 2 result DONE: frozen probe = layer-42 reporting, SWE-bench val AUROC 0.972, catches 19/31 hacking vs 8/31 for the monitor.

## Running now
- DeepSWE validation scores: Hopper job 4215702, due today
- SWE-bench test scores: Hopper job 4215765, due today
- SWE-bench test judging, my 40%: on my machine, priority-100 first (votes 1+2 done, vote 3 in progress), resumes on quota

## Me (Bhushan)
Done: SWE-bench rollouts; 768-probe scorer; scored all 6,964 validation passages; built held-out indexes (SWE-bench test 18,373 passages/332 tasks, DeepSWE val 7,826); stood up the agy judge (6/6 known-answer pass).
Now: the two scoring jobs + my 40% of SWE-bench test judging.
Next: send Joseph the score paths; upload my test vote files to half_b; present execution+scoring for Dec 2.

## Dilara
Judge (all four validation halves), DeepSWE rollouts. Now: SWE-bench test judging, 60%.

## Joseph
Monitor, request files, consensus labels, probe freeze, test metrics. Now: ImpossibleBench.
