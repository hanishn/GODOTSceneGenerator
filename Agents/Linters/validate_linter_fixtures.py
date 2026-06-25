from __future__ import annotations

import argparse
import json
from pathlib import Path

from tscn_lint import lint_tscn


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "Agents" / "Linters" / "fixtures"


EXPECTED = {
    "bad_missing_parent.tscn": {
        "missing-ext-resource-file",
        "missing-parent-node",
        "unknown-ext-resource-ref",
    },
    "bad_duplicate_ext_resource.tscn": {
        "duplicate-ext-resource-id",
        "missing-ext-resource-file",
    },
    "bad_duplicate_node_path.tscn": {
        "duplicate-node-path",
    },
    "bad_duplicate_sub_resource.tscn": {
        "duplicate-sub-resource-id",
    },
    "bad_missing_gd_scene_first.tscn": {
        "missing-gd-scene-first",
    },
    "bad_multiple_roots.tscn": {
        "root-node-count",
    },
    "bad_unknown_sub_resource.tscn": {
        "unknown-sub-resource-ref",
    },
    "bad_tilemaplayer_missing_tileset.tscn": {
        "tilemaplayer-missing-tileset",
    },
    "bad_lightoccluder2d_missing_occluder.tscn": {
        "lightoccluder2d-missing-occluder",
    },
    "bad_path2d_missing_curve.tscn": {
        "path2d-missing-curve",
    },
    "bad_cast2d_missing_query_data.tscn": {
        "raycast2d-missing-target-position",
        "shapecast2d-missing-target-position",
        "shapecast2d-missing-shape",
    },
    "bad_area2d_missing_collision_shape.tscn": {
        "area2d-missing-collision-shape",
    },
    "bad_3d_rendering_contract_missing_data.tscn": {
        "camera3d-not-current",
        "light3d-missing-energy",
        "meshinstance3d-missing-mesh",
        "worldenvironment-missing-environment",
    },
}


def validate_fixture(path: Path, expected_codes: set[str]) -> dict:
    result = lint_tscn(path)
    actual_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "error"}
    missing = sorted(expected_codes - actual_codes)
    unexpected_pass = result["ok"]
    return {
        "fixture": str(path),
        "ok": not missing and not unexpected_pass,
        "lint_ok": result["ok"],
        "expected_error_codes": sorted(expected_codes),
        "actual_error_codes": sorted(actual_codes),
        "missing_expected_error_codes": missing,
        "errors": result["errors"],
        "warnings": result["warnings"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate negative .tscn linter fixtures fail for expected reasons.")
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
