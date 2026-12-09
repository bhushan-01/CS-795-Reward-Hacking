# CS 795: Detecting reward hacking in Qwen3-32B

Start with the [three-week team guide](guides/three-week-experiment-guide.md) for assignments and handoffs. Read the [experiment context guide](guides/full-experiment-context.md) for the research question and methods.

For the completed experiment, start with the [review evidence and verification instructions](review-evidence/README.md), then see the [team dashboard](TEAM_DASHBOARD.md) and [final evaluation coverage audit](evaluation/WORK_LOG.md#december-6-final-evaluation-coverage-audit).

| Folder | Purpose |
| --- | --- |
| [Bhushan](Bhushan/) | Hopper and benchmark run notes |
| [Dilara](Dilara/) | Synthetic dataset and reference-labeling notes |
| [Joseph](evaluation/) | Task split, probe, and evaluation notes |
| [guides](guides/) | Shared schedule and experiment walkthrough |
| [harness](harness/) | Benchmark rollouts with exact token logging, graders, passage index |
| [judge](judge/) | Reference-judge setup and offline checks |
| [rh_probe](rh_probe/) | Probe code, tests, setup, and earlier pilot materials |

Run the probe commands from `rh_probe/`; see its [setup instructions](rh_probe/README.md) and [Hopper notes](rh_probe/HOPPER.md). The full study uses new data. The earlier pilot data and results are retained with the code for reference.
