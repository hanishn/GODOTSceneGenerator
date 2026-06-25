from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
LINTER = ROOT / "Agents" / "Linters" / "lint_godot_project_scenes.py"
FIXTURES = ROOT / "Agents" / "Linters" / "project_fixtures"


EXPECTED = {
    "missing_project_godot": {
        "returncode": 2,
        "stdout_contains": "project.godot not found",
    },
    "empty_scene_project": {
        "returncode": 1,
        "stdout_contains": "project-has-no-scene-files",
    },
    "bad_gdscript_packedvector2array": {
        "returncode": 1,
        "stdout_contains": "gdscript-packedvector2array-varargs",
    },
}


def validate_fixture(name: str, expectation: dict) -> dict:
    path = FIXTURES / name
    proc = subprocess.run(
        [sys.executable, str(LINTER), str(path)],
        cwd=str(ROOT),
        text=True,
        capture_output=True,
    )
    combined = proc.stdout + proc.stderr
    return {
        "fixture": str(path),
        "ok": proc.returncode == expectation["returncode"] and expectation["stdout_contains"] in combined,
        "returncode": proc.returncode,
        "expected_returncode": expectation["returncode"],
        "expected_text": expectation["stdout_contains"],
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate project-level Godot linter fixtures.")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    results = [validate_fixture(name, expectation) for name, expectation in sorted(EXPECTED.items())]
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
