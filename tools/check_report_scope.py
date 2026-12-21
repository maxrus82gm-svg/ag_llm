"""Read-only inventory of report files before handoff or publication."""

import argparse
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STANDARD = frozenset({
    ".gitattributes", "report.md", "manifest.json", "task_record.json", "finish.json",
    "handoff_task.md", "review.md",
})
LOCAL = frozenset({"evidence", "runs", "raw", "screenshots", "traces"})


def classify(name):
    parts = PurePosixPath(name).parts
    if parts == ("reports", "task_history_sequences.json"):
        return "history"
    if len(parts) < 3 or parts[0] != "reports":
        return "review"
    if parts[1] in {"_local", "_transfer"} or parts[2] in LOCAL:
        return "local"
    if len(parts) == 3 and (parts[2] in STANDARD or re.fullmatch(r"review_web[0-9]+\.md", parts[2])):
        return "standard"
    if len(parts) >= 5 and parts[2] == "issues":
        return "issue"
    return "review"


def task_files(root, task):
    if not task.isascii() or not task[0:1].isalnum() or not all(
        c.isalnum() or c in "_-" for c in task
    ):
        raise ValueError("expected a single TASK ID")
    folder = root / "reports" / task
    if not folder.is_dir() or folder.resolve() != folder:
        raise ValueError("expected an existing report directory without links")
    def walk(directory):
        for path in directory.iterdir():
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ValueError("linked report entry")
            if path.is_dir():
                yield from walk(path)
            else:
                yield path.relative_to(root).as_posix()

    yield from walk(folder)


def staged_files(root):
    # No rename inference: moving a file into reports must show up as an addition.
    output = subprocess.check_output(
        ["git", "--no-optional-locks", "diff", "--cached", "--no-renames",
         "--name-only", "-z", "--diff-filter=ACMRTUXB", "--", "reports/"],
        cwd=root,
    )
    for entry in output.split(b"\0"):
        if entry:
            yield os.fsdecode(entry)


def check(files, *, staged):
    counts = {}
    examples = []
    for name in files:
        kind = classify(name)
        counts[kind] = counts.get(kind, 0) + 1
        if kind in {"issue", "review"} or (staged and kind == "local"):
            if len(examples) < 8:
                examples.append(name)
    print("report inventory:", sum(counts.values()), dict(sorted(counts.items())))
    for name in examples:
        print("inspect:", ascii(name))
    if counts.get("issue"):
        print("Review issue evidence for necessity and private data.")
    if counts.get("review") or (staged and counts.get("local")):
        print("REVIEW: check unexpected files before publishing.")
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--task", help="scan reports/TASK on disk without Git")
    mode.add_argument("--staged", action="store_true",
                      help="inspect non-deleted changes already in the Git index")
    args = parser.parse_args()
    try:
        names = staged_files(ROOT) if args.staged else task_files(ROOT, args.task)
        return check(names, staged=args.staged)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print("Inventory unavailable:", error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
