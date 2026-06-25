from __future__ import annotations

import argparse
import json
from pathlib import Path

from resource_lint import lint_resource


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "Agents" / "Linters" / "fixtures"


EXPECTED = {
    "bad_missing_gd_resource_first.tres": {
        "missing-gd-resource-first",
    },
    "bad_resource_missing_type.tres": {
        "gd-resource-missing-type",
    },
    "bad_resource_missing_body.tres": {
        "gd-resource-missing-resource-section",
    },
    "bad_resource_unknown_subresource.tres": {
        "unknown-sub-resource-ref",
    },
}


def validate_fixture(path: Path, expected_codes: set[str]) -> dict:
    result = lint_resource(path)
    actual_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "error"}
    missing = sorted(expected_codes - actual_codes)
    return {
        "fixture": str(path),
        "ok": not missing and not result["ok"],
        "lint_ok": result["ok"],
        "expected_error_codes": sorted(expected_codes),
        "actual_error_codes": sorted(actual_codes),
        "missing_expected_error_codes": missing,
        "errors": result["errors"],
        "warnings": result["warnings"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate negative .tres resource linter fixtures fail for expected reasons.")
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    results = []
    for filename, expected_codes in sorted(EXPECTED.items()):
        path = args.fixtures / filename
        if not path.exists():
            results.append({
                "fixture": str(path),
                "ok": False,
                "missing_file": True,
                "expected_error_codes": sorted(expected_codes),
                "actual_error_codes": [],
                "missing_expected_error_codes": sorted(expected_codes),
            })
            continue
        results.append(validate_fixture(path, expected_codes))

    report = {
        "ok": all(item["ok"] for item in results),
        "fixture_count": len(results),
        "results": results,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "fixture_count": report["fixture_count"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
