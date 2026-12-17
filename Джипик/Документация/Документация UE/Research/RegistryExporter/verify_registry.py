"""Validate a local Gipik registry capture; no network and no source-content import."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
import re

ACTION = "gipik.ue.registry.action.v1"
MANIFEST = "gipik.ue.registry.manifest.v1"
ID = re.compile(r"UE-ACT-[0-9a-f]{40}")
CATEGORIES = ["discovered", "exported", "missing_spawner", "missing_id_candidate",
              "templates_attempted", "templates_present", "rows_with_pins", "verified", "described"]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


_ASCII_FOLD = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def fold_category_counts(counts):
    # Unreal's FString keys aggregate case variants; preserve original row spelling.
    # Limit this QA normalization to ASCII rather than merging unrelated Unicode names.
    if not isinstance(counts, dict) or not all(isinstance(k, str) and type(n) is int and n >= 0
                                               for k, n in counts.items()):
        raise ValueError("invalid exported_per_category")
    result = Counter()
    for category, count in counts.items():
        result[category.translate(_ASCII_FOLD)] += count
    return result


def validate(folder: Path, expected_version: str):
    require(not any(folder.glob("*.part")), "capture has unfinished .part files")
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    require(manifest.get("schema") == MANIFEST, "manifest schema mismatch")
    version = manifest.get("engine_version")
    require(isinstance(version, str) and re.match(r"^" + re.escape(expected_version) + r"(?:[.+-]|$)", version),
            "wrong engine version")
    r = manifest.get("run_id")
    require(isinstance(r, str) and bool(re.fullmatch(r"[0-9a-f]{32}", r, re.I)), "invalid run ID")
    require(manifest.get("project") == "GipikRegistryFixture", "unexpected project")
    require(manifest.get("complete_for_engine") is False, "unproven completeness claim")
    plugins = manifest.get("enabled_plugins")
    require(isinstance(plugins, list), "missing plug-in inventory")
    names = [p.get("name") for p in plugins if isinstance(p, dict)]
    require(len(names) == len(plugins) and all(isinstance(p, str) and p for p in names)
            and len(names) == len(set(names)), "invalid plug-in list")
    for field in CATEGORIES:
        count = manifest.get(field)
        require(type(count) is int and count >= 0, f"invalid counter: {field}")
    require(manifest["discovered"] == manifest["exported"] + manifest["missing_spawner"],
            "discovered count mismatch")
    require(manifest["verified"] == manifest["described"] == 0, "unverified capture claimed as checked")
    categories, ids = Counter(), Counter()
    rows = missing_id = attempted = with_template = with_pins = 0
    with (folder / "actions.jsonl").open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            require(line.endswith("\n"), f"truncated record {line_no}")
            row = json.loads(line)
            require(row.get("schema") == ACTION and row.get("run_id") == r, f"wrong schema/run on line {line_no}")
            identity = row.get("id_candidate")
            if identity is None:
                missing_id += 1
            else:
                require(isinstance(identity, str) and ID.fullmatch(identity), f"invalid candidate ID on line {line_no}")
                ids[identity] += 1
            categories[row.get("category") or "<unknown>"] += 1
            status = row.get("template_status")
            require(status in {"not_requested_or_not_selected", "template_returned", "template_unavailable"},
                    f"invalid template status on line {line_no}")
            pins = row.get("pins")
            attempted += status != "not_requested_or_not_selected"
            with_template += status == "template_returned"
            if status == "template_returned":
                require(isinstance(pins, list), f"missing pin array on line {line_no}")
                for pin in pins:
                    require(pin.get("direction") in {"input", "output"} and isinstance(pin.get("name"), str),
                            f"malformed pin on line {line_no}")
                with_pins += bool(pins)
            else:
                require(pins is None, f"unknown pins must stay null on line {line_no}")
            require(row.get("availability") == "registered_context_not_validated", f"unsupported context claim on line {line_no}")
            rows += 1
    require(rows > 0, "empty registry is not an accepted capture")
    for field, observed in (("exported", rows), ("missing_id_candidate", missing_id),
                            ("templates_attempted", attempted), ("templates_present", with_template),
                            ("rows_with_pins", with_pins)):
        require(manifest.get(field) == observed, f"counter mismatch: {field}")
    declared_categories = manifest.get("exported_per_category")
    category_case_aliases = declared_categories != dict(categories)
    require(fold_category_counts(declared_categories) == fold_category_counts(categories),
            "counter mismatch: exported_per_category")
    if manifest["mode"] == "registry_only":
        require(attempted == 0, "unexpected template sampling")
    # Duplicate identity candidates are reported, not deleted or conflated.
    return {"version": version, "run_id": r, "rows": rows, "by_category": dict(sorted(categories.items())),
            "category_case_aliases": category_case_aliases, "category_groups": len(fold_category_counts(categories)),
            "duplicate_id_candidates": sum(v > 1 for v in ids.values()),
            "without_identity": missing_id, "templates_with_pins": with_pins,
            "runtime_independent_verification": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    p.add_argument("--version", choices=("5.8", "5.9"), required=True)
    args = p.parse_args()
    try:
        print(json.dumps(validate(args.capture, args.version), ensure_ascii=False, sort_keys=True))
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as error:
        p.exit(2, f"INVALID: {error}\n")


if __name__ == "__main__":
    main()
