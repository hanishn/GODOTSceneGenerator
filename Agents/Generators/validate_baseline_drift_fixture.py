from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from validate_capture_baselines import DEFAULT_BASELINE_ROOT, validate_capture


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate that capture baseline drift is detected without --update.")
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--spec", default="basic_draw_2d")
    parser.add_argument("--baseline-root", type=Path, default=DEFAULT_BASELINE_ROOT)
    parser.add_argument("--work-root", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    work_root = args.work_root or (args.project_root / "_baseline_drift_fixture")
    if work_root.exists():
        shutil.rmtree(work_root)
    shutil.copytree(args.baseline_root, work_root)

    baseline_json = work_root / args.spec / "baseline.json"
    if not baseline_json.exists():
        raise FileNotFoundError(f"baseline fixture source missing: {baseline_json}")
    payload = json.loads(baseline_json.read_text(encoding="utf-8"))
    original_hash = payload.get("sha256")
    payload["sha256"] = "0" * 64
    baseline_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    result = validate_capture(args.project_root, args.spec, work_root, update=False)
    expectation_met = result["ok"] is False and any("hash differs" in issue for issue in result["issues"])
    report = {
        "ok": expectation_met,
        "expected_failure": True,
        "expectation_met": expectation_met,
        "project_root": str(args.project_root.resolve()),
        "spec": args.spec,
        "fixture_baseline_root": str(work_root.resolve()),
        "original_hash": original_hash,
        "tampered_hash": payload["sha256"],
        "validation_result": result,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "spec": args.spec,
        "expectation_met": report["expectation_met"],
        "issues": result["issues"],
    }, indent=2))
    return 0 if expectation_met else 1


if __name__ == "__main__":
    raise SystemExit(main())
