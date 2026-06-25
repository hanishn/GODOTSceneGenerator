from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from verify_generated_scenes import verify_project


ROOT = Path(__file__).resolve().parents[2]
BLANK_CAPTURE_PROJECT = ROOT / "Agents" / "Generators" / "fixtures" / "blank_capture_project"
DEFAULT_EVIDENCE = ROOT / "Agents" / "GenerationEvidence" / "VerifierFixtures"


def validate_blank_capture(evidence_root: Path) -> dict:
    result = verify_project(BLANK_CAPTURE_PROJECT, evidence_root, run_godot=True)
    variation = result["files"]["capture_png"].get("pixel_variation", {})
    stdout = result["godot"].get("stdout", "") if result["godot"] else ""
    expected_failure = (
        not result["ok"]
        and result["lint"]["returncode"] == 0
        and result["godot"] is not None
        and result["godot"]["returncode"] == 0
        and "GENERATED_SCENE: PASS" in stdout
        and variation.get("checked")
        and not variation.get("nonblank")
    )
    return {
        "fixture": str(BLANK_CAPTURE_PROJECT),
        "ok": expected_failure,
        "verifier_result_ok": result["ok"],
        "lint_returncode": result["lint"]["returncode"],
        "godot_returncode": result["godot"]["returncode"] if result["godot"] else None,
        "pass_marker_seen": "GENERATED_SCENE: PASS" in stdout,
        "pixel_variation": variation,
        "expected_failure_reason": "valid PNG capture lacks enough sampled pixel variation",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate verifier negative fixtures.")
    parser.add_argument("--evidence-root", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    results = [validate_blank_capture(args.evidence_root)]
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
