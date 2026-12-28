# Neuropolis - Windows x64, unified Setup and A/B offline test delivery

## Current isolated delivery: SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001

This task uses the pinned W61D input (154 files, Colibri №225) and W61AB runtime
archives from the accepted GPT №1235 base. Build and test in fresh **direct
child** directories of `W61D/run/w62gui`; the overlay is created at
`W61D/work/w62gui/<build-name>`. Do not reuse the H100 output, old trust files,
working Manager/Client profiles or production models.

```powershell
$env:W61D_BUILD_DIR = Join-Path (Get-Location) '_ultra_agent_test\W61D\run\w62gui\build-NEW'
New-Item -ItemType Directory -Force $env:W61D_BUILD_DIR, (Join-Path $env:W61D_BUILD_DIR 'temp')
$env:TEMP = Join-Path $env:W61D_BUILD_DIR 'temp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
.venv\Scripts\python.exe -B windows_delivery\build.py
$env:W61D_TEST_REPORT_DIR = Join-Path (Get-Location) 'reports\_local\SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001\full-NEW'
windows_delivery\run_checks.cmd
```

The wizard uses the installed Manager's private setup worker instead of writing
`draft_not_applied`. A selected engine/models directory, loopback HTTPS port
(0 chooses a concrete port), and slots are validated through that worker;
configuration save is not proof of a running core/model. The user can defer
configuration and open the installed roles. The Studio remains OFFLINE TEST.

`NeuropolisDelivery.exe open-gui` opens/reopens the installed ordinary Electron
shell. The GUI uses the protected `Data/manager-core-v1/manager.json` and one
stable `core_supervisor.py` owner. The earlier unconfigured diagnostic panel
and its legacy `Data/manager.json` test profile remain for regression tests;
legacy check/approval/tick mutations are denied for configured GUI profiles.
The GUI's existing native identity, TLS and ACL checks are required. The local
protected observer can request only maintenance operations through the same gate;
Client update grants are explicit, and the gate revalidates the request and its
rights. A manual stop closes admission and waits for durable saved replies and
an idle scheduler, with a nonce bound to the owned core. Shell minimize/close
must never stop the service. Existing work/permissions are not inferred from a
PID, cached display or unauthenticated status. An inaccessible native TCP
owner inventory produces unknown state, not a bypass.

The Client profile creation now installs its owner and protected DACL together
on the new directory, with the same user/SYSTEM/Administrators principals as
`Prepare-ClientPrivate.ps1`. The existing independent ACL check is retained;
existing unsafe directories are rejected without changing their ACLs.

For [H101 follow-up](../reports/CHATGPT-WUA-H101-RECEIPTS-HISTORY-20261228-001/report.md), the Client writes a
receipt into SQLite with the answer. If the file outbox is unavailable, the
next maintenance poll for the same Manager can retry the receipt after the
directory recovers. A closed JSON response socket does not imply a failed
database write. Run `python -B windows_delivery/gui_checks.py manual` with
a fresh report directory to cover transaction rollback, the Manager match,
HTTP disconnects, and propagation of unrelated errors.

The installed startup test sends its first update check immediately. A successful
start must allow this check to obtain the signed B offer without an extra sleep.
The supervisor leaves a published outcome in place while the new core consumes
it. Test both client views after a switch or rollback. The reverse rollback test
exercises a failed B launch. Verify successful B in both orders separately.
See the [H101 review](../reports/SOL-WUA-WINDOWS-MANAGER-GUI-20261227-001/review_web62.md) for the Windows test scope.
The negative signature test needs the same cryptography dependency as the build.

Additional permanent checks (use a **fresh** `W61D_TEST_REPORT_DIR` under the
current task's local report directory for each):

- `gui_checks.py manual`: simulated manual drain/nonce, delivery-lock contention,
  and ready-shell reopening. No claim of native GUI or TCP evidence.
- `gui_checks.py client`: actual installed Client, atomic protected profile
  creation, existing unsafe profile rejection and HTTP startup.
- `gui_checks.py installed`: real shell and protected setup worker; preserve the
  exact native failures rather than faking readiness.
- `wizard_check.py --apply-config`: real wizard, synthetic engine layout,
  installed worker, Unicode paths, persisted configuration and actual auto port.
- `wizard_check.py`, `WizardKeys.cs`, `review_windows.py faults|rollback|reverse|nodes`,
  and `review_stream.py`: prior regression/acceptance entry points.

Use the report/manifest for the actual verified version and results. Neither a
failed native check nor an unavailable Windows event log authorizes disabling
Electron sandboxing, weakening ACLs, bypassing process-identity checks, or
claiming the end-to-end GUI flow passed. Build keys and raw diagnostics remain
private; publish only source changes, permanent tests, and minimal sanitized
issue evidence after independent review.

---

## W61D, task SOL-WUA-WINDOWS-DEFER-2CLIENTS-20261224-001 (historical)

This revision is an experimental, isolated build, not a production distribution.
It uses the verified W61D input (Colibri 225 and the two W61AB runtime archives),
leaves the original inputs and existing installation read-only, and writes all
build/runtime output to `_ultra_agent_test/W61D/work` and `W61D/run`.

```powershell
.venv\Scripts\python.exe -B windows_delivery\build.py
windows_delivery\run_checks.cmd
```

The unified `W61D/run/Setup.exe` contains separately signed Manager A, Client,
and Studio role payloads; the B Manager package remains in the local test feed.
The final r3 validation uses `W61D/run/rebuild-03/Setup.exe` instead; set
`W61D_BUILD_DIR` to that directory for the build/checks and
`W61D_TEST_REPORT_DIR` to a new run directory under the task's local reports.
Never mix test trust files or signed packages from different build directories.
For isolated automated install use `Setup.exe --root <empty-test-directory>
--roles Manager,Client,Studio` (any nonempty subset). Data directories are
separate. Manager-only legacy command `--root <empty-test-directory>` remains
for the regression suite. The Studio role intentionally uses the approved
`ordinary-core-offline` profile and `--require-test`; it is not the standard
live Studio deployment. No system trust settings or services are installed.

`colibri/prepare.py` applies exact-anchor overlays to the verified Colibri
copy. `core_supervisor.py` runs the actual Manager service only for a separately
provisioned loopback test node (`Data/manager.json`), uses the signed local
offer, and observes its durable maintenance gate. It is not yet a production
replacement for the Electron desktop host. Client ACKs follow the real
`append_exchange` transaction; missing/unknown evidence must not authorize a
switch. Do not combine a manually running supervisor with the legacy GUI
launch/tick workflow in the same profile. Do not use any working profile.

See the W61D task report for the exact build hashes, executed and open tests,
and publication readiness. Test keys, generated payloads and local logs must
not be published. `--legacy-only` / `--deferred-only` run the two acceptance
groups independently for diagnosis; default runs both.

### Repeating the WEB_62 review on HOME

Use a disposable checkout with the pinned W61D inputs. Choose a new
`W61D_BUILD_DIR` below `_ultra_agent_test/W61D/run` **before** building.
Keep the previous installation and trust material in their own directory.
The checks use protected profiles, signed test releases, loopback TLS and
a synthetic engine. Run them from an interactive desktop. If native access
fails, preserve the failure and collect the private logs in the test directory.
Never relax the sandbox or the ACL to make an assertion pass.

The full command above includes the legacy scenarios, maintenance regressions,
seven role selections, duplicate owner, occupied port and unsafe path checks.
Without an explicit report path the command chooses a new run directory.
For each additional test set a fresh `W61D_TEST_REPORT_DIR` under
`reports/_local/SOL-WUA-WINDOWS-DEFER-2CLIENTS-20261224-001/`.

| Entry point under windows_delivery | Independent checks |
| --- | --- |
| `review_checks.py` | Offline gate transitions and storage faults |
| `review_windows.py faults` | Early exit diagnostics, launch ownership, failed replacement and lost ACK |
| `review_windows.py rollback` | Refused B start after two actual SQLite commits |
| `review_windows.py reverse` | Denied and authorized cancellation, new approval, K2 saved first, refused B |
| `review_windows.py nodes` | Five loopback nodes, two Clients, offline, denied, busy and selected update |
| `review_stream.py` | Disconnect the first HTTP view after metadata, check both stored replies and one restart |
| `wizard_check.py` | Three presets, summary, invalid port, back and cancel on the test process |
| `WizardKeys.cs` | Compile separately with Framework64 csc and references System.Windows.Forms and System.Drawing. Pass the build directory. Exercises WinForms dialog keys and a simulated 1.5× resize |

Run Python checks with the project virtual environment and `-B`. For an early
Manager exit, correlate the launcher's reason with `control/<nonce>/exit.json`,
`app.log` and, if Chromium initialized, `chromium.log`. The reported restricted
token describes the launcher. It cannot establish the cause of a past crash.
Keep diagnostic files private. A committed reply with `maintenance_ack=pending`
is retried on status refresh. With `storage_error` preserve the database,
inspect storage access and reconcile the outstanding receipt before switching.
Do not repeat the chat request to acknowledge an existing answer.

---

## Previous W61AB baseline (historical)

Task `SOL-WUA-WINDOWS-SETUP-AB-20261223-001` (HOME). This is an isolated test kit, **not a production distribution**. Application version remains `0.3.0`; kit versions are `1.0.0-test.A` and `1.0.0-test.B`.

## Build and checks (developer)

From the repository root, with the prepared `_ultra_agent_test/W61AB` input and the local developer venv containing `cryptography`:

```powershell
.venv\Scripts\python.exe -B windows_delivery\build.py
windows_delivery\run_checks.cmd
```

The build requires the Windows x64 .NET Framework C# compiler, not a network or NuGet. `--reuse-releases` verifies and reuses previously generated signed A/B payloads when rebuilding only the wrapper/controller. All build output, test private keys, installation directories and runtime data stay under `_ultra_agent_test/W61AB/run/`; full test logs are under `reports/_local/SOL-WUA-WINDOWS-SETUP-AB-20261223-001/`. Do not publish the private keys, payload binaries or local logs.

## Recipient test kit

`_ultra_agent_test/W61AB/run/Setup.exe` contains A, Python 3.13 embeddable runtime, controller and pinned test verification material. No installed Python, Node, development tools or external API needed. Requires Windows x64 with .NET Framework 4.x supporting `ZipArchive`/WinForms, and a working Electron environment. No claim of clean-Windows certification without a real clean machine test.

Run Setup.exe and select an empty directory in the isolated test root (or `Setup.exe --root "<test directory>"` from an automation harness). The stable `NeuropolisDelivery.exe` presents the application/kit version, last verified refresh in UTC, source check, confirmation/cancellation, waiting, launch/stop and removal. For offline check, select the folder `_ultra_agent_test/W61AB/run/packages/B`; loopback HTTPS requires the test CA bundled in the kit. No system trust changes. Checking downloads/verifies a candidate but does not activate it. Test support files and data are separate from immutable Manager release directories.

CLI (run from the installation directory): `NeuropolisDelivery.exe status`, `check <folder-or-loopback-HTTPS>`, `approve <unique-id>`, `cancel`, `tick`, `launch`, `stop`, `uninstall`. GUI status is backed by the same controller. Removal retains `Data`, the replay ledger and support/controller so reinstalls can retain the profile. It is not a Windows MSI or Add/Remove Programs integration.

The application launches only with explicit `NEUROPOLIS_DEV_PROFILE` and isolated runtime directories. The build overlays a minimal test-only readiness/quit handshake on the pinned Desktop `main.cjs` inside each generated release; no edits to the prepared input. The application executable itself is unchanged. Before launch, the controller verifies the pinned signed release and exact installed file inventory. Manifest and package signatures are distinct RSA/SHA-256 signatures; staged files are digest-checked; the single active pointer and pending journal are in atomically replaced `state.json`. Unconfirmed, expired, revoked or unknown work state never switches the active pointer. Fixture tests simulate two workers and saved results; **the deployed real scheduler adapter is not connected**. The GUI/CLI `tick` therefore intentionally reports unknown and never automatically applies an update on a production workload. The acceptance harness alone supplies simulated work authorization.

## First check and recovery

For this offline test, keep the matching `packages/B` beside `Setup.exe` to check B automatically after installing A. The source must match the keys bundled with that setup. With only Setup.exe, A remains usable and the date stays empty until a successful check. Failed source checks cannot activate B. Checking the current A successfully clears any older offer and approval. A consumed ID stays consumed.

The controller records the pending switch before asking A to stop. It checks the Windows process state even while another observer holds a handle. On interruption, use the installed launcher's `launch` action for recovery. A failed rollback retains the recovery record. Preserve Data, both releases and the control directory until recovery succeeds. Never repeat an approval to work around an unknown work state.

## Acceptance limitations

See the [original results](../reports/SOL-WUA-WINDOWS-SETUP-AB-20261223-001/report.md), [independent review](../reports/SOL-WUA-WINDOWS-SETUP-AB-20261223-001/review.md) and [follow-up build](../reports/CHATGPT-WUA-WINDOWS-REVIEW-20261223-001/report.md). The A and B windows, signed test feeds and rollback were exercised on HOME. Work state and saved jobs are fixtures. Real scheduler, identity and rights integration, a clean Windows machine, and independent review of the follow-up changes are outstanding. Rebuilding issues local test materials. Do not mix releases or trust files from separate builds.
