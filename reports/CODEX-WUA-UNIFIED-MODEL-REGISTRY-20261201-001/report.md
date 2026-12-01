# E2/E3 unified model registry — author submission

TASK ID: `CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001`  
Date: 2026-12-01 (+05:00)  
Status: IMPLEMENTED / AUTHOR OFFLINE PASS / INDEPENDENT REVIEW PENDING / LIVE HOLD  
Base: Studio #725 `38d952f6e99bade7540bec6ddd1777926fb1a9aa`.

## Result and architecture

- `UltraConnections.registry_snapshot()` now composes the existing builtin `ModelRegistryView` with the durable external specs and a supplied validated local catalog under its existing lock. `OrdinaryApplicationChatService.capability()` uses that single assembly when STANDARD Colibri supplies a catalog. A local refresh or failed Bridge read can no longer replace the external projection. No registry, chat core, transport or store was added.
- The Cloud.ru configuration remains in EVM when disabled. Its durable `external_api.enabled` controls the card and the ordinary chat capability. The registry `ModelSpec.enabled=False` remains a deliberate legacy selection barrier: the connections view shows configured status separately from `selectable`, and the ordinary chat accepts Cloud.ru only through its existing synthetic catalog check and server send checks. The picker labels a registered but nonselectable model as unavailable and a disabled model as disabled.
- The synthetic Cloud.ru readiness check now compares the currently DPAPI-resolved credential with the fixture credential as well as the catalog pin. A changed or unreadable key loses readiness. Existing model ID, profile ownership, CAS revision, DPAPI storage, saved choice, Turn Service, RAW History and Run Store are reused. The code does not perform real Cloud.ru calls.
- Local and external switches are evaluated independently. A disabled external model disappears from a new ordinary chat capability but stays in the EVM catalog; reenabling returns one instance. A saved chat reference and its history survive disabling, while a new selection and send are refused server side. No automatic replacement of a selected model was introduced.

## Evidence and tests

Exact reproducible commands are in [commands.md](commands.md); source/test/artifact SHA256 values are in [manifest.json](manifest.json). The reused guarded runner uses isolated HOME/TEMP/APPDATA, strips provider and proxy variables, and denies external network access. Windows `.venv` is Python 3.12.10 with `httpx 0.28.1` and pywin32.

| Check | Result | Evidence |
| --- | --- | --- |
| Studio #725 baseline method, two new E2/E3 assertions | 2 expected failures; diagnostic wrapper exits 0 only for both | [baseline_red.py](evidence/baseline_red.py), [baseline_red.log](evidence/baseline_red.log) |
| Guarded Python: Cloud.ru application, external API, read-only Colibri catalog, STANDARD wiring, EVM cards and connection selection | 100 PASS; zero external network denials | [offline_green_final.log](evidence/offline_green_final.log) |
| Focused Python: three new Cloud.ru cases and existing EVM Turn handoff | 7 PASS; zero external network denials | [final_python.log](evidence/final_python.log) |
| EVM and Ultra Chat Node harness | 140 PASS, 0 FAIL | [final_ui.log](evidence/final_ui.log) |
| `git diff --check` | See final validation receipt | [validation.md](evidence/validation.md) |

The Python sets overlap; their counts must not be added as distinct coverage. The Node harness is a deterministic UI adapter, not a physical browser. Baseline RED uses the exact pinned method via AST extraction inside a scratch process, without changing repository source. The initial rerun with system Python 3.13 could not load `httpx`; the project `.venv` was used for the final evidence. A subsequent full run caught a new UI indicator text containing the retired phrase `API не проверено`; that text was corrected and the 100-test set rerun green.

## Scope and limits

Changed existing production modules: `web_alarm/ultra_connections.py`, `web_alarm/model_cards.py`, `web_alarm/ordinary_provider.py`, `web_alarm/ui.py`. Existing addressable tests extended: `test_web_alarm_ordinary_application.py`, `test_web_alarm_external_api.py`, `test_web_alarm_evm_ui.js`. Test registry №36.4 received the author delta. `model_registry.py` and `web_alarm/server.py` were reviewed but need no edit because existing `ModelRegistryView` and server authorization path can be reused. No Bridge v1.0.0, local_LLM, B1 trusted binding recovery, or E1 profile migration changes.

OPEN: independent WEB42 source and runtime review; hosted Windows CI at exact candidate source; physical GUI acceptance; real external catalog/generation authorization and paid budget path. Prior synthetic Cloud.ru scope remains synthetic. A production Bridge with real manager/slot/instance and live API were not exercised. No Git/GitHub publication or LIVE request was made.

NEXT: WEB42 checks package hashes and architecture, runs Windows CI, then owner decides acceptance. B1 and E1 remain separate tasks; LIVE remains HOLD until separately authorized.

DOC IMPACT: №36.4 test registry delta only. Existing №36.5 architectural contract and shared integration plan remain unchanged; no contract migration is implied.
