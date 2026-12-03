# Colibri trust publication race — author submission

TASK ID: `CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001`  
Date: 2026-12-03 (+05:00)  
Status: IMPLEMENTED / AUTHOR OFFLINE PASS / INDEPENDENT REVIEW PENDING / LIVE HOLD  
Assigned H60 source SHA according to the task card: `021254e9ac190ff6eae87790df969876241a5be7`. Local Git/GitHub reads and writes were prohibited and not performed. [Baseline raw-byte hashes](evidence/baseline_hashes.json) identify the local files before implementation; manifest hashes identify the final files. Local Windows Python was 3.12.10, httpx 0.28.1 and jsonschema 4.26.0 ([environment](evidence/environment.json)); the coordinator's CI environment is a separate pin.

## Cause and fix

The original independent H60 oracle was extracted from the locally present `.github/workflows/gpt-web43-h60-independent.yml` into `evidence/web43_h60_original_probe.py` without changing its assertions or scheduling. It reproduced the reported RED exactly: `H60_CONNECT_OVERLAP True LATE_POLL UNAVAILABLE FINAL UNAVAILABLE`, exit 1, with no external network attempt. A permanent equivalent test also failed before the production edit.

`ManagedClient.act("connect")` incremented `_generation` before its network read. A concurrent forced refresh then captured that same generation and read the old connection. The explicit connect persisted and published AVAILABLE, but did not change generation at publication. The older refresh's late failure passed both the generation and binding equality checks and called `_mark_unavailable()`, overwriting the newer confirmation.

The successful explicit connect now increments `_generation` **after the durable `BindingStore.replace()` succeeds and before publishing the new in-memory connection**, within the existing catalog/store locks. This is the publication boundary: a refresh started during the connect's network phase is stale even when the durable trust value is identical. A refresh started after the connect commits captures the newer generation and can still report a real outage. No lock is held during either network read. Existing `_probe_inflight` single-flight behavior, Discovery/ACL/token/identity checks, targeted STANDARD admission, grant revocation and no-replay Turn behavior remain in place. No new registry, service or storage was created.

## Tests and evidence

Exact commands and exit codes: [commands.md](commands.md). All Python runs used isolated HOME/TEMP/APPDATA, synthetic Bridge responses and a guard against external socket/DNS. Counts below overlap; do not sum them.

| Check | Author result | Evidence |
| --- | --- | --- |
| Original independent H60 test before fix | Expected RED, 1 FAIL: `True / UNAVAILABLE / UNAVAILABLE`, exit 1 | [red_h60_original.log](evidence/red_h60_original.log) |
| New permanent H60 test before fix | Expected RED, 1 FAIL, exit 1 | [red_permanent.log](evidence/red_permanent.log) |
| Both H60 tests after fix | 2 PASS: `H60_CONNECT_OVERLAP True LATE_POLL AVAILABLE FINAL AVAILABLE` | [green_h60_targeted.log](evidence/green_h60_targeted.log) |
| Permanent race matrix: late failed/successful poll, two connects, Disconnect/Delete during connect, failed connect and later real outage/recovery | 5 PASS, 0 external network denials | [green_race_matrix.log](evidence/green_race_matrix.log) |
| Final version of the affected catalog test class after a test-only barrier cleanup | 31 PASS, 0 external network denials | [catalog_final.log](evidence/catalog_final.log) |
| H60 affected Python selector groups plus five new permanent tests, including earlier H59 single-flight, DEGRADED/READY, BUSY/stale/UNKNOWN, external API and history neighbors | 120 PASS, 0 external network denials | [python_final_regression.log](evidence/python_final_regression.log) |
| STANDARD/TEST entry and isolated TEST storage synthetic checks | 11 PASS, 0 external network denials | [launcher_targeted.log](evidence/launcher_targeted.log), [read-only CMD receipt](evidence/launcher_readonly.json) |

The five new methods are in the existing `test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests`. Tests use events/barriers to force operation order, without sleeps. Failed connect leaves the binding bytes unchanged; a subsequent fresh refresh detects offline and then recovers. Late successful/failed polls cannot replace the confirmed transport. Two competing connects and Disconnect/Delete invalidate their older in-flight operation. Original H59 permanent overlap remains green. After the 120-test run, one test barrier was changed from an executor thread-name check to a call counter; the final 31-test affected class passed on that exact test file. Production source did not change. The 144 unchanged UI tests had independently passed in H60 CI; they were not rerun because neither UI code nor UI tests changed in this task.

## Limits and handoff

PASS: author OFFLINE implementation and addressed regression. PARTIAL/FAIL: no final addressed failure. NOT RUN: new hosted Windows CI, physical STANDARD/TEST CMD launch, real Client/Manager, live or paid generation and independent WEB_44 review. The separate H60 launcher CI infrastructure errors remain with the coordinator; no CI workflow or launcher was modified. LIVE HOLD remains.

DOC IMPACT: no shared registry or coordination document was edited, as required by the task scope. Local integration plan read returned SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`; it was not changed. OPEN/NEXT: owner publishes this package; WEB_44 checks the exact published source and reruns the independent H60 oracle plus affected Windows CI gates, then decides technical acceptance. The mechanical finish/readback and HISTORY ID are preserved in `evidence/finish_*.json`; coordinator acceptance is separate.
