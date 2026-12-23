# Neuropolis Manager — Windows x64, A/B offline test delivery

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
