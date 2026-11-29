# Neuropolis Studio — A1a isolated agent-tool candidate

Status: AUTHOR TESTED / NOT PUBLISHED / NOT INDEPENDENTLY VERIFIED. No repository or live workstation files changed. Reference: main `13d3751d533027c714d4b7d6e0d703044fe12e70`, GPT `0f94a167f33224b8414bbf5c351c3b673a142d49`; divergent #708. No merge or branch update performed.

Scope: only two proposed new source/test files, independent standalone documentation and graph-color proposal. The tool boundary is NOT wired to any chat or model. It delegates to a trusted injected legacy dispatcher; its author tests use a synthetic fake only. It must not be exposed to a browser or treated as an authorization issuer. Real dispatcher, Windows path/junction and process-boundary gates, persistent authorization/replay, model cycle and chat integration remain open. No external API/network or live model calls were made during tests. Existing historic test registry evidence is not rerun or relabeled.

Test command (from isolated candidate root):

    PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_web_alarm_agent_tool_runtime

Environment: Linux, Python 3.13.5. 20 tests PASS; negative control in disposable copy removes dispatch-time reauthorization and produces expected failure in test_revoked_after_catalog. Logs supplied. Independent review and Windows CI NOT RUN. The graph proposal is not applied; showing orphans changes visibility of other unlinked nodes. No selective size change verified.
