from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


VALIDATOR = Path(__file__).with_name("validate_composition_serialized_animation.py")
SPEC_NAME = "composition_fantasy_camp_3d"


MUTATIONS = {
    "missing-animation-subresource": {
        "file": Path("resources/banner_sway_library.tres"),
        "old": '[sub_resource type="Animation" id="Animation_banner_sway"]',
        "new": '[sub_resource type="Animation" id="Animation_removed_for_fixture"]',
        "expected_code": "serialized-animation-missing-animation-subresource",
    },
    "wrong-track-path": {
        "file": Path("resources/banner_sway_library.tres"),
        "old": 'tracks/0/path = NodePath("CampBanner_01/BannerCloth:position")',
        "new": 'tracks/0/path = NodePath("CampBanner_01/BannerCloth:missing_position")',
        "expected_code": "serialized-animation-wrong-track-path",
    },
    "embedded-resource-regression": {
        "file": Path("scenes/main.tscn"),
        "old": '[node name="Main" type="Node3D"]',
        "new": '[sub_resource type="Animation" id="Animation_banner_sway"]\nlength = 1.0\n\n[node name="Main" type="Node3D"]',
        "expected_code": "serialized-animation-embedded-resource-regression",
    },
    "runtime-animation-regression": {
        "file": Path("scripts/main.gd"),
        "old": "func _validate_serialized_banner_animation() -> void:",
        "new": "func _validate_serialized_banner_animation() -> void:\n\tvar _fixture_runtime_animation := Animation.new()",
        "expected_code": "serialized-animation-runtime-construction-regression",
    },
}


def copy_fixture(source_project: Path, fixture_root: Path, mode: str) -> Path:
    fixture_project = fixture_root / mode / SPEC_NAME
    if fixture_project.exists():
        shutil.rmtree(fixture_project)
    fixture_project.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_project, fixture_project)
    return fixture_project


def mutate(fixture_project: Path, mode: str) -> str:
    mutation = MUTATIONS[mode]
    target = fixture_project / mutation["file"]
    text = target.read_text(encoding="utf-8")
    if mutation["old"] not in text:
        raise RuntimeError(f"Fixture mutation token not found for {mode}: {mutation['old']}")
    text = text.replace(mutation["old"], mutation["new"], 1)
    target.write_text(text, encoding="utf-8")
    return mutation["expected_code"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run negative fixtures for the serialized animation validator.")
    parser.add_argument("source_project", type=Path, help="Valid generated composition_fantasy_camp_3d project to mutate.")
    parser.add_argument("--fixture-root", type=Path, required=True, help="Directory where mutated fixtures are written.")
    parser.add_argument("--json-out", type=Path, required=True, help="JSON fixture report path.")
    args = parser.parse_args()

    results = []
    for mode in MUTATIONS:
        fixture_project = copy_fixture(args.source_project.resolve(), args.fixture_root.resolve(), mode)
        expected_code = mutate(fixture_project, mode)
        output_path = args.fixture_root / f"{mode}.json"
        completed = subprocess.run(
            [sys.executable, str(VALIDATOR), str(fixture_project), "--json-out", str(output_path)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        report = json.loads(output_path.read_text(encoding="utf-8"))
        issue_codes = sorted({issue["code"] for issue in report["issues"]})
        ok = completed.returncode != 0 and expected_code in issue_codes
        results.append(
            {
                "mode": mode,
                "ok": ok,
                "validator_exit_code": completed.returncode,
                "expected_code": expected_code,
                "issue_codes": issue_codes,
                "fixture_project": str(fixture_project),
                "report": str(output_path),
            }
        )

    summary = {
        "ok": all(result["ok"] for result in results),
        "fixture_count": len(results),
        "results": results,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
