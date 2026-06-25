from __future__ import annotations

import argparse
import json
from pathlib import Path

from validate_capture_baselines import DEFAULT_SPECS as CAPTURE_BASELINE_SPECS
from validate_visual_regions import REGION_SPECS


def validate_coverage(
    baseline_specs: list[str],
    region_specs: list[str],
    *,
    allow_extra_regions: bool,
) -> dict:
    baseline_set = set(baseline_specs)
    region_set = set(region_specs)
    missing_region_specs = sorted(baseline_set - region_set)
    extra_region_specs = sorted(region_set - baseline_set)
    issues = []
    if missing_region_specs:
        issues.append("capture baseline specs missing visual-region coverage")
    if extra_region_specs and not allow_extra_regions:
        issues.append("visual-region specs without capture baselines")
    return {
        "ok": not issues,
        "baseline_spec_count": len(baseline_specs),
        "region_spec_count": len(region_specs),
        "missing_region_specs": missing_region_specs,
        "extra_region_specs": extra_region_specs,
        "allow_extra_regions": allow_extra_regions,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate that every capture baseline spec has matching visual-region coverage."
    )
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument(
        "--allow-extra-regions",
        action="store_true",
        help="Permit visual-region specs that are not yet capture baselines.",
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
        help="Test hook: remove a region spec from the checked set.",
    )
    args = parser.parse_args()

    baseline_specs = [spec for spec in CAPTURE_BASELINE_SPECS if spec not in set(args.drop_baseline_spec)]
    region_specs = [spec for spec in sorted(REGION_SPECS) if spec not in set(args.drop_region_spec)]
    report = validate_coverage(
        baseline_specs,
        region_specs,
        allow_extra_regions=args.allow_extra_regions,
    )
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "baseline_spec_count": report["baseline_spec_count"],
        "region_spec_count": report["region_spec_count"],
    }, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

