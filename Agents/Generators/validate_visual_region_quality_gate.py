from __future__ import annotations

import argparse
import json
from pathlib import Path


def issue(severity: str, code: str, message: str) -> dict:
    return {"severity": severity, "code": code, "message": message}


def find_spec(quality: dict, spec_name: str) -> dict | None:
    for spec in quality.get("ranked_specs", []):
        if spec.get("spec") == spec_name:
            return spec
    return None


def validate_quality_gate(quality_path: Path, spec_name: str, max_weak_regions: int, min_average_score: float) -> dict:
    quality = json.loads(quality_path.read_text(encoding="utf-8"))
    issues: list[dict] = []
    spec = find_spec(quality, spec_name)
    if spec is None:
        issues.append(issue("error", "visual-quality-gate-missing-spec", f"Quality report is missing spec {spec_name}."))
        return {
            "ok": False,
            "quality_report": str(quality_path.resolve()),
            "spec": spec_name,
            "issues": issues,
        }

    weak_regions = [region for region in spec.get("regions", []) if region.get("band") == "weak"]
    average_score = float(spec.get("average_quality_score", 0.0))
    if len(weak_regions) > max_weak_regions:
        issues.append(issue("error", "visual-quality-gate-too-many-weak-regions", f"{spec_name} has {len(weak_regions)} weak regions; allowed {max_weak_regions}."))
    if average_score < min_average_score:
        issues.append(issue("error", "visual-quality-gate-average-score-too-low", f"{spec_name} average score {average_score:.2f} is below {min_average_score:.2f}."))

    return {
        "ok": not any(item["severity"] == "error" for item in issues),
        "quality_report": str(quality_path.resolve()),
        "spec": spec_name,
        "max_weak_regions": max_weak_regions,
        "min_average_score": min_average_score,
        "weak_region_count": len(weak_regions),
        "average_quality_score": average_score,
        "quality_band": spec.get("quality_band"),
        "weak_regions": weak_regions,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Gate visual-region quality for a specific generated Godot scene spec.")
    parser.add_argument("quality_report", type=Path)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--max-weak-regions", type=int, default=0)
    parser.add_argument("--min-average-score", type=float, default=55.0)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = validate_quality_gate(args.quality_report, args.spec, args.max_weak_regions, args.min_average_score)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
