from __future__ import annotations

import argparse
import json
from pathlib import Path

from validate_capture_baselines import DEFAULT_SPECS as CAPTURE_BASELINE_SPECS
from validate_visual_region_coverage import validate_coverage
from validate_visual_regions import REGION_SPECS


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the visual-region coverage guard negative fixture.")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    dropped_spec = CAPTURE_BASELINE_SPECS[0]
    baseline_specs = list(CAPTURE_BASELINE_SPECS)
    region_specs = [spec for spec in sorted(REGION_SPECS) if spec != dropped_spec]
    validation = validate_coverage(baseline_specs, region_specs, allow_extra_regions=False)
    expected_issue = "capture baseline specs missing visual-region coverage"
    expectation_met = (
        not validation["ok"]
        and dropped_spec in validation["missing_region_specs"]
        and expected_issue in validation["issues"]
    )
    report = {
        "ok": expectation_met,
        "expected_failure": True,
        "expectation_met": expectation_met,
        "dropped_region_spec": dropped_spec,
        "validation_result": validation,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "dropped_region_spec": dropped_spec,
        "expectation_met": expectation_met,
    }, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

