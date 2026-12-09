# CS 795 project work log

For Joseph's CS 795 work, update [Joseph/WORK_LOG.md](Joseph/WORK_LOG.md) on the private GitHub project after each substantive work block. Record the change, the relevant settings or artifact identifiers, the verification performed, and any remaining blocker. Verify that the log is visible on GitHub. Keep bulk data and raw transcripts and model responses in their existing project storage.

Keep the work log dashboard sections `Doing now`, `Ready next`, `Waiting on`, `Handoffs`, and `Done recently` current as well as the dated `Recent work` history. After each substantive block, update affected task and handoff statuses, record which downstream step the work unlocks, and move completed work out of the active list. Record the owner, recipient, artifact or job ID, last verified status, verification check, and source. Mark stale or unverified status explicitly. Push and verify the update on `joseph/evaluation-handoff` and preserve existing history.

## Bhushan — CS 795
For Bhushan CS 795 benchmark and scoring tasks, follow Bhushan/AGENTS.md and update Bhushan/WORK_LOG.md after every substantive work block.

## Dilara's CS 795 tasks

For Dilara's CS 795 work (reference judge runs and vote handoffs), update [Dilara/WORK_LOG.md](Dilara/WORK_LOG.md) on the `judge` branch after each substantive work block. Update both the snapshot at the top (`Doing now`, `Ready next`, `Waiting on`, `Handoffs`, `Done recently`) and the dated `Recent work` history, and preserve the existing history. Use December 2, 2026 as the team deadline.

For each vote handoff, record the benchmark, split, assignment group, vote number, saved and missing counts, and the Hopper paths of the vote JSONL, its `.meta.json` and its raw log. Record the request archive, assignment CSV, rubric and judge settings used, and note any interrupted or resumed run whose metadata is incomplete. Mark an uploaded vote `available for verification` until the intake checks pass. When a handoff completes a dependency, update the handoff and the matching task in the same work block. If a status cannot be verified, record the last verified state and what needs checking.

Keep raw transcripts, model responses and bulk exports on Hopper, not in the repository. Commit and push to `judge`, then verify that the updated log is visible on the remote branch.
