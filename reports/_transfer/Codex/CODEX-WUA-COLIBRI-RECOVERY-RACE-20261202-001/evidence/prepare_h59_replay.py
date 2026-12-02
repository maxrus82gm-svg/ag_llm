"""Copy the locally archived H59 source into an isolated, disposable replay tree."""
import hashlib
from pathlib import Path
import shutil


REPO = Path(__file__).resolve().parents[3]
TASK = "CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001"
TARGET = REPO / "runtime" / TASK / "h59_replay"
SOURCE = (REPO / "reports" / "_transfer" / "Codex" /
          "CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001" /
          "snapshot" / "web_alarm" / "colibri_binding.py")

if not TARGET.resolve().is_relative_to((REPO / "runtime").resolve()):
    raise SystemExit("replay target outside runtime")
if TARGET.exists():
    raise SystemExit("replay target already exists; refuse to mix source versions")
if not SOURCE.is_file():
    raise SystemExit("local H59 source snapshot missing")
TARGET.mkdir(parents=True)
shutil.copytree(REPO / "web_alarm", TARGET / "web_alarm",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
shutil.copyfile(SOURCE, TARGET / "web_alarm" / "colibri_binding.py")
shutil.copyfile(REPO / "test_web_alarm_colibri_bridge_transport.py",
                TARGET / "test_web_alarm_colibri_bridge_transport.py")
print("H59_REPLAY_ROOT", TARGET)
print("H59_BINDING_RAW_SHA256", hashlib.sha256(SOURCE.read_bytes()).hexdigest())
print("CURRENT_TEST_RAW_SHA256", hashlib.sha256(
    (TARGET / "test_web_alarm_colibri_bridge_transport.py").read_bytes()).hexdigest())
