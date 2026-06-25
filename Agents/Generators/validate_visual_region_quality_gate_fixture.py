from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


VALIDATOR = Path(__file__).with_name("validate_visual_region_quality_gate.py")


def mutate_quality_report(source: Path, fixture: Path, spec_name: str) -> None:
    data = json.loads(source.read_text(encoding="utf-8"))
    for spec in data.get("ranked_specs", []):
        if spec.get("spec") == spec_name and spec.get("regions"):
            spec["quality_band"] = "weak"
            spec["average_quality_score"] = min(float(spec.get("average_quality_score", 0.0)), 20.0)
            spec["regions"][0]["band"] = "weak"
            spec["regions"][0]["quality_score"] = 10.0
            spec["regions"][0]["reasons"] = ["fixture forced weak visual-region contract"]
            break
    else:
        raise RuntimeError(f"Could not mutate spec {spec_name}; spec or regions missing.")
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_text(json.dumps(data, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate that the visual quality gate catches a deliberately weak report.")
    parser.add_argument("quality_report", type=Path)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--fixture-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--max-weak-regions", type=int, default=0)
    parser.add_argument("--min-average-score", type=float, default=55.0)
    args = parser.parse_args()

    mutate_quality_report(args.quality_report, args.fixture_report, args.spec)
    validator_report = args.fixture_report.with_suffix(".gate.json")
    completed = subprocess.run(
        [
            sys.executable,
            str(VALIDATOR),
            str(args.fixture_report),
            "--spec",
            args.spec,
            "--max-weak-regions",
            str(args.max_weak_regions),
            "--min-average-score",
            str(args.min_average_score),
            "--json-out",
            str(validator_report),
        ],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    gate = json.loads(validator_report.read_text(encoding="utf-8"))
    codes = sorted({item["code"] for item in gate.get("issues", [])})
    ok = completed.returncode != 0 and "visual-quality-gate-too-many-weak-regions" in codes
    report = {
        "ok": ok,
        "expectation_met": ok,
        "spec": args.spec,
        "validator_exit_code": completed.returncode,
        "fixture_report": str(args.fixture_report.resolve()),
        "validator_report": str(validator_report.resolve()),
        "issue_codes": codes,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
