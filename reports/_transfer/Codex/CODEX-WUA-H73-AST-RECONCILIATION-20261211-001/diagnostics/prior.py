"""Restore the three H72 production sources for static comparison using the stored H73 patch."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

H73 = Path(__file__).resolve().parents[2] / "CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001"
FILES = ("context_storage.py", "web_alarm/turn_service.py", "web_alarm/agent_loop.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    scratch = parser.parse_args().scratch.resolve()
    if scratch.parent != (Path.cwd() / "reports/_local").resolve() or not (scratch / "g").is_dir():
        parser.error("use the directory built by prepare.py")
    output = scratch / "prior"
    source = json.loads((H73 / "source_manifest.json").read_text(encoding="utf-8-sig"))
    helpers = runpy.run_path(str(H73 / "diagnostics/prepare.py"))
    patches = (H73 / "raw-cold.patch").read_text(encoding="utf-8").split("--- a/")[1:]
    verified = {}
    for part in patches:
        name, header, *hunks = part.splitlines(keepends=True)
        name = name.strip()
        if name not in FILES:
            continue
        assert name not in verified and header == "+++ b/" + name + "\n"
        data = (scratch / "g" / name).read_bytes()
        hashes = source["changed"][name]
        assert hashlib.sha256(data).hexdigest() == hashes["after_bytes_sha256"]
        lines = data.decode("utf-8").replace("\r\n", "\n").splitlines(keepends=True)
        result = helpers["apply"](lines, hunks, True)
        if hashes["eol"] == "CRLF":
            result = result.replace(b"\n", b"\r\n")
        assert hashlib.sha256(result).hexdigest() == hashes["before_bytes_sha256"]
        verified[name] = result
    assert set(verified) == set(FILES)
    output.mkdir(exist_ok=False)
    for name, data in verified.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        print(name, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
