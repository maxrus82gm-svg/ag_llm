# Author validation receipt — 2026-12-01

- Baseline `git rev-parse HEAD`: `38d952f6e99bade7540bec6ddd1777926fb1a9aa` (Studio #725).
- Windows `.venv`: Python 3.12.10, httpx 0.28.1, pywin32 import OK.
- Baseline diagnostic: 2 expected failures, wrapper exit 0 only when both E2/E3 failures reproduce.
- Final guarded Python regression: 100 tests, OK, exit 0, `OFFLINE_NETWORK_DENIALS=0`.
- Final guarded Python focused: 7 tests, OK, exit 0, `OFFLINE_NETWORK_DENIALS=0`.
- Final Node EVM and Ultra Chat UI: 140 tests, 140 pass, 0 fail, exit 0.
- `git diff --check`: PASS, exit 0.
- No real API request, paid generation, physical browser or Git publication.
- LOCAL-PLAN-01: shared plan read only; SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`; no plan update.
- Preexisting worktree changes in the Codex task card and `AI_Info.pur` were left untouched by the implementation.
- Standard finish: dry run OK, `--apply` ROTATED, readback OK; БЛОК 1 `WAITING`, БЛОК 1.1 exact task, `H-CODEX-000057` in `task_record.json`. See `finish_dry_run.json` and `finish_apply.json`.

Intermediate failures: system Python 3.13 lacked the project `httpx`; a later guarded run exposed the retired `API не проверено` substring in the new UI label. Both were corrected in the test setup/text, then final suites passed. Evidence logs capture final invocations; earlier UI diagnostic is retained in `ui_first_fail.log`.

Automatic approval review rejected recursive deletion of the verified isolated scratch directory `M:\GitHub\ag_llm\runtime\CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001` with reason `blocked by policy`. It remains as temporary OFFLINE test data; the completed submission does not depend on cleanup.
