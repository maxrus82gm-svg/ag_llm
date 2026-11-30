"""Record AST fingerprints using local Git objects only, without checkout."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REVISIONS = (
    "a1937801a15256d54d3670416f2dbf315a423ea1",
    "06c5fde44484251cffbf0cfb782b826964068f34",
    "13d3751d533027c714d4b7d6e0d703044fe12e70",
    "934fc44d9e37858171067af1addabb0ec3864ce5",
    "178cf1835361d370d60a232868e86747317eb35b",
    "05496e32c5f18c80290240f080cddb6363f8cf1d",
    "33244ba6a2322c8094d7a690777a8c5793b4a1b2",
)
GATES = ("web_alarm/ordinary_provider.py", "web_alarm/turn_service.py", "web_alarm/ultra_chat.py")


def main():
    candidate = Path(sys.argv[1])
    rows = []
    for revision in REVISIONS:
        row = {"revision": revision, "gates": {}}
        for name in GATES:
            source = subprocess.check_output(["git", "--no-optional-locks", "show", f"{revision}:{name}"],
                                             cwd=candidate)
            serialized = ast.dump(ast.parse(source), include_attributes=False).encode()
            row["gates"][name] = {"ast_sha256": hashlib.sha256(serialized).hexdigest(),
                                  "source_sha256": hashlib.sha256(source).hexdigest()}
        rows.append(row)
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
