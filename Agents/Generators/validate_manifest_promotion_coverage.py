from __future__ import annotations

import argparse
import json
from pathlib import Path

from validate_capture_baselines import DEFAULT_SPECS as CAPTURE_BASELINE_SPECS
from validate_visual_regions import REGION_SPECS


def manifest_project_names(manifest_path: Path) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return sorted(project.get("name", "") for project in manifest.get("projects", []) if project.get("name"))


def validate_promotion_coverage(
    manifest_specs: list[str],
    baseline_specs: list[str],
    region_specs: list[str],
    *,
    allow_extra_promotions: bool,
) -> dict:
    manifest_set = set(manifest_specs)
    baseline_set = set(baseline_specs)
    region_set = set(region_specs)

    missing_baselines = sorted(manifest_set - baseline_set)
    missing_regions = sorted(manifest_set - region_set)
    extra_baselines = sorted(baseline_set - manifest_set)
    extra_regions = sorted(region_set - manifest_set)
    issues = []
    if missing_baselines:
        issues.append("manifest projects missing capture baseline coverage")
    if missing_regions:
        issues.append("manifest projects missing visual-region coverage")
    if not allow_extra_promotions and extra_baselines:
        issues.append("capture baseline specs not present in generated manifest")
    if not allow_extra_promotions and extra_regions:
        issues.append("visual-region specs not present in generated manifest")

    return {
        "ok": not issues,
        "manifest_spec_count": len(manifest_specs),
        "baseline_spec_count": len(baseline_specs),
        "region_spec_count": len(region_specs),
        "missing_baseline_specs": missing_baselines,
        "missing_region_specs": missing_regions,
        "extra_baseline_specs": extra_baselines,
        "extra_region_specs": extra_regions,
        "allow_extra_promotions": allow_extra_promotions,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate that every generated manifest project has capture-baseline and visual-region promotion coverage."
    )
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument(
        "--allow-extra-promotions",
        action="store_true",
        help="Permit baseline or region specs that are not in the current generated manifest.",
    )
    parser.add_argument(
        "--drop-baseline-spec",
        action="append",
        default=[],
        help="Test hook: remove a baseline spec from the checked set.",
    )
    parser.add_argument(
        "--drop-region-spec",
        action="append",
        default=[],
        help="Test hook: remove a visual-region spec from the checked set.",
    )
    args = parser.parse_args()

    baseline_drops = set(args.drop_baseline_spec)
    region_drops = set(args.drop_region_spec)
    baseline_specs = [spec for spec in CAPTURE_BASELINE_SPECS if spec not in baseline_drops]
    region_specs = [spec for spec in sorted(REGION_SPECS) if spec not in region_drops]
    report = validate_promotion_coverage(
        manifest_project_names(args.manifest),
        baseline_specs,
        region_specs,
        allow_extra_promotions=args.allow_extra_promotions,
    )
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "manifest_spec_count": report["manifest_spec_count"],
        "baseline_spec_count": report["baseline_spec_count"],
        "region_spec_count": report["region_spec_count"],
    }, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

