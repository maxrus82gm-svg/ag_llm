"""Verify exported samples and recompute nearest-rank p95."""
from pathlib import Path
import json
import statistics
import math

root = Path(__file__).parent
for label in ("histBaselinePhysical", "histActive16", "histActive32", "histActive64",
              "histBaselineSSD", "hist16SSD", "hist32SSD", "hist64SSD"):
    row = json.loads((root / (label + ".json")).read_text("utf8"))
    assert row["exit"] == 0
    data = row["result"]
    table = data["rows"]
    for kind, n in (("repeat", 100), ("traverse", 40)):
        series = [r for r in table if r["label"] == kind]
        times = sorted(r["ms"] for r in series)
        assert len(times) == n
        assert data["summary"][kind] == dict(n=n, median=statistics.median(times),
            p95=times[math.ceil(0.95*n)-1], maximum=times[-1])
        assert sum(r["payload_reads"] for r in series) == (0 if data["budget_mib"] else n*2000)
    if data["budget_mib"]:
        assert max(r["retained"] for r in table) <= data["budget_mib"]*1024*1024
        assert next(r for r in table if r["label"] == "replace")["payload_reads"] == 1
        assert next(r for r in table if r["label"] == "sidebar")["payload_reads"] == 0
        assert next(r for r in table if r["label"] == "jump")["payload_reads"] == 0
    print(label, table[0]["ms"], data["summary"]["repeat"], data["summary"]["traverse"])
