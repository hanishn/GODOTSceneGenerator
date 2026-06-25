from __future__ import annotations

import argparse
import json
from pathlib import Path

from validate_generation_dashboard_markdown import composition_count_blocks, validate


def first_count_row_parts(dashboard_json: Path) -> tuple[str, int, str]:
    blocks = composition_count_blocks(dashboard_json)
    if not blocks:
        raise ValueError(f"No composition_counts blocks found in {dashboard_json}")
    first = blocks[0]
    key = sorted(first["counts"])[0]
    value = first["counts"][key]
    return key, value, f"| `{key}` | {value} |"


def mutate_missing_row(source: str, expected_row: str) -> tuple[str, dict]:
    return source.replace(expected_row + "\n", "", 1), {
        "mode": "missing-row",
        "removed_row": expected_row,
    }


def mutate_wrong_value(source: str, key: str, value: int, expected_row: str) -> tuple[str, dict]:
    wrong_value = value + 1
    mutated_row = f"| `{key}` | {wrong_value} |"
    return source.replace(expected_row, mutated_row, 1), {
        "mode": "wrong-value",
        "expected_row": expected_row,
        "mutated_row": mutated_row,
    }


def mutate_malformed_table(source: str) -> tuple[str, dict]:
    expected_separator = "|---|---:|"
    malformed_separator = "|--- ---:|"
    if expected_separator not in source:
        raise ValueError(f"source dashboard markdown did not contain expected table separator: {expected_separator}")
    return source.replace(expected_separator, malformed_separator, 1), {
        "mode": "malformed-table",
        "expected_separator": expected_separator,
        "mutated_separator": malformed_separator,
    }


def run_fixture(markdown_path: Path, dashboard_json: Path, fixture_markdown: Path, mode: str) -> dict:
    source = markdown_path.read_text(encoding="utf-8")
    key, value, expected_row = first_count_row_parts(dashboard_json)
    if expected_row not in source:
        return {
            "ok": False,
            "expectation_met": False,
            "mode": mode,
            "expected_row": expected_row,
            "fixture_markdown": str(fixture_markdown.resolve()),
            "issues": [f"source dashboard markdown did not contain expected row: {expected_row}"],
        }
    if mode == "missing-row":
        mutated_source, mutation = mutate_missing_row(source, expected_row)
    elif mode == "wrong-value":
        mutated_source, mutation = mutate_wrong_value(source, key, value, expected_row)
    elif mode == "malformed-table":
        mutated_source, mutation = mutate_malformed_table(source)
    else:
        raise ValueError(f"Unsupported fixture mode: {mode}")
    fixture_markdown.parent.mkdir(parents=True, exist_ok=True)
    fixture_markdown.write_text(mutated_source, encoding="utf-8", newline="\n")
    validation = validate(fixture_markdown, dashboard_json)
    if mode == "malformed-table":
        expectation_met = validation["ok"] is False and any("malformed composition count table" in issue for issue in validation["issues"])
    else:
        expectation_met = validation["ok"] is False and any(expected_row in issue for issue in validation["issues"])
    return {
        "ok": expectation_met,
        "expectation_met": expectation_met,
        **mutation,
        "fixture_markdown": str(fixture_markdown.resolve()),
        "validation": validation,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Negative fixture for generated dashboard Markdown composition count validation.")
    parser.add_argument("dashboard_markdown", type=Path)
    parser.add_argument("--dashboard-json", type=Path, required=True)
    parser.add_argument("--fixture-markdown", type=Path, required=True)
    parser.add_argument("--mode", choices=("missing-row", "wrong-value", "malformed-table"), default="missing-row")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = run_fixture(args.dashboard_markdown, args.dashboard_json, args.fixture_markdown, args.mode)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = {
        "ok": report["ok"],
        "expectation_met": report["expectation_met"],
        "mode": report["mode"],
        "fixture_markdown": report["fixture_markdown"],
    }
    if "removed_row" in report:
        summary["removed_row"] = report["removed_row"]
    if "mutated_row" in report:
        summary["mutated_row"] = report["mutated_row"]
    if "mutated_separator" in report:
        summary["mutated_separator"] = report["mutated_separator"]
    print(json.dumps(summary, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
