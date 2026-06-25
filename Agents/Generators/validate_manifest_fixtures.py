from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "Agents" / "Generators" / "validate_generated_manifest.py"
FIXTURES = ROOT / "Agents" / "Generators" / "fixtures"


FIXTURE_NAMES = [
    "manifest_bad_missing_fields.json",
    "manifest_bad_count.json",
]


def validate_fixture(name: str, evidence_root: Path) -> dict:
    fixture = FIXTURES / name
    json_out = evidence_root / f"{fixture.stem}-report.json"
    proc = subprocess.run(
        [sys.executable, str(VALIDATOR), str(fixture), "--expect-fail", "--json-out", str(json_out)],
        cwd=str(ROOT),
        text=True,
        capture_output=True,
    )
    report = json.loads(json_out.read_text(encoding="utf-8")) if json_out.exists() else {}
    return {
        "fixture": str(fixture),
        "ok": proc.returncode == 0 and report.get("expectation_met") is True,
        "returncode": proc.returncode,
        "report": str(json_out),
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated manifest negative fixtures.")
    parser.add_argument("--evidence-root", type=Path, default=ROOT / "Agents" / "GenerationEvidence" / "ManifestFixtures")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    results = [validate_fixture(name, args.evidence_root) for name in FIXTURE_NAMES]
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
