from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from build_composition_dashboard import build_dashboard
from validate_composition_shell import validate_project as validate_shell_project
from validate_composition_visual_regions import validate_project as validate_visual_project


SPEC_NAME = "composition_fantasy_camp_3d"


def replace_required(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise ValueError(f"Could not find mutation target: {label}")
    return text.replace(old, new, 1)


def remove_block(text: str, start: str, end: str, label: str) -> str:
    start_index = text.find(start)
    if start_index < 0:
        raise ValueError(f"Could not find block start: {label}")
    end_index = text.find(end, start_index)
    if end_index < 0:
        raise ValueError(f"Could not find block end: {label}")
    end_index += len(end)
    return text[:start_index] + text[end_index:]


def copy_fixture(source_project: Path, fixture_root: Path, name: str) -> Path:
    fixture = fixture_root / name / SPEC_NAME
    if fixture.parent.exists():
        shutil.rmtree(fixture.parent)
    shutil.copytree(source_project, fixture)
    return fixture


def shell_issue_codes(report: dict) -> set[str]:
    return {item.get("code", "") for item in report.get("issues", [])}


def run_missing_overlay(source_project: Path, fixture_root: Path) -> dict:
    fixture = copy_fixture(source_project, fixture_root, "missing_overlay")
    scene_path = fixture / "scenes" / "main.tscn"
    text = scene_path.read_text(encoding="utf-8")
    text = remove_block(
        text,
        '[node name="Overlay" type="CanvasLayer" parent="."]',
        'modulate = Color(0.78, 0.82, 0.9, 1)\n\n',
        "overlay block",
    )
    scene_path.write_text(text, encoding="utf-8", newline="\n")
    report = validate_shell_project(fixture)
    expected = {"composition-shell-missing-scene-token", "composition-overlay-missing-required-labels", "composition-overlay-insufficient-label-count"}
    return {
        "name": "missing_overlay",
        "validator": "validate_composition_shell.py",
        "expected_failure": sorted(expected),
        "ok": report.get("ok") is False and expected.issubset(shell_issue_codes(report)),
        "report_ok": report.get("ok"),
        "issue_codes": sorted(shell_issue_codes(report)),
        "fixture": str(fixture),
    }


def run_missing_world_label(source_project: Path, fixture_root: Path) -> dict:
    fixture = copy_fixture(source_project, fixture_root, "missing_world_label")
    scene_path = fixture / "scenes" / "main.tscn"
    text = scene_path.read_text(encoding="utf-8")
    text = remove_block(
        text,
        '[node name="LabelTreeLine" type="Label3D" parent="Labels"]',
        'outline_modulate = Color(0.02, 0.015, 0.01, 1)\n\n',
        "tree-line label block",
    )
    scene_path.write_text(text, encoding="utf-8", newline="\n")
    report = validate_shell_project(fixture)
    expected = {"composition-shell-missing-scene-token", "composition-labels-missing-required-labels", "composition-labels-insufficient-count", "composition-labels-missing-text"}
    return {
        "name": "missing_world_label",
        "validator": "validate_composition_shell.py",
        "expected_failure": sorted(expected),
        "ok": report.get("ok") is False and expected.issubset(shell_issue_codes(report)),
        "report_ok": report.get("ok"),
        "issue_codes": sorted(shell_issue_codes(report)),
        "fixture": str(fixture),
    }


def run_bad_prop_count(source_project: Path, fixture_root: Path) -> dict:
    fixture = copy_fixture(source_project, fixture_root, "bad_prop_count")
    scene_path = fixture / "scenes" / "main.tscn"
    text = scene_path.read_text(encoding="utf-8")
    for node_name, transform in [
        ("TreeProxy_06", "transform = Transform3D(0.98, 0, -0.19, 0, 1, 0, 0.19, 0, 0.98, 3.75, 0.02, 3.0)\n\n"),
        ("TreeProxy_07", "transform = Transform3D(0.82, 0, -0.57, 0, 1, 0, 0.57, 0, 0.82, 0.15, 0.02, -3.05)\n\n"),
        ("TreeProxy_08", "transform = Transform3D(0.76, 0, 0.65, 0, 1, 0, -0.65, 0, 0.76, -2.15, 0.02, -2.55)\n\n"),
    ]:
        text = remove_block(
            text,
            f'[node name="{node_name}" parent="World" instance=ExtResource("6_tree")]',
            transform,
            f"{node_name} block",
        )
    scene_path.write_text(text, encoding="utf-8", newline="\n")
    report = validate_shell_project(fixture)
    expected = {"composition-prop-instance-count-out-of-range"}
    return {
        "name": "bad_prop_count",
        "validator": "validate_composition_shell.py",
        "expected_failure": sorted(expected),
        "ok": report.get("ok") is False and expected.issubset(shell_issue_codes(report)),
        "report_ok": report.get("ok"),
        "issue_codes": sorted(shell_issue_codes(report)),
        "fixture": str(fixture),
    }


def run_missing_capture(source_project: Path, fixture_root: Path) -> dict:
    fixture = copy_fixture(source_project, fixture_root, "missing_capture")
    capture = fixture / "captures" / f"{SPEC_NAME}.png"
    if capture.exists():
        capture.unlink()
    report = validate_visual_project(fixture)
    expected_fragment = "missing capture"
    issues = report.get("issues", [])
    return {
        "name": "missing_capture",
        "validator": "validate_composition_visual_regions.py",
        "expected_failure": [expected_fragment],
        "ok": report.get("ok") is False and any(expected_fragment in issue for issue in issues),
        "report_ok": report.get("ok"),
        "issues": issues,
        "fixture": str(fixture),
    }


def run_missing_dashboard_evidence(source_project: Path, fixture_root: Path, source_evidence: Path) -> dict:
    fixture_evidence = fixture_root / "missing_dashboard_evidence"
    if fixture_evidence.exists():
        shutil.rmtree(fixture_evidence)
    shutil.copytree(source_evidence, fixture_evidence, ignore=shutil.ignore_patterns("negative-fixtures-workspace"))
    missing_path = fixture_evidence / "composition-shell-lint.json"
    if missing_path.exists():
        missing_path.unlink()
    error = None
    try:
        build_dashboard(
            evidence_root=fixture_evidence,
            project=source_project,
            sprint="negative-fixture",
            todo="negative-fixture",
        )
    except FileNotFoundError as exc:
        error = str(exc)
    return {
        "name": "missing_dashboard_evidence",
        "validator": "build_composition_dashboard.py",
        "expected_failure": ["FileNotFoundError", "composition-shell-lint.json"],
        "ok": error is not None and "composition-shell-lint.json" in error,
        "error": error,
        "fixture": str(fixture_evidence),
    }


def run_fixtures(source_project: Path, source_evidence: Path, workspace: Path) -> dict:
    source_project = source_project.resolve()
    source_evidence = source_evidence.resolve()
    workspace = workspace.resolve()
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    results = [
        run_missing_overlay(source_project, workspace),
        run_missing_world_label(source_project, workspace),
        run_bad_prop_count(source_project, workspace),
        run_missing_capture(source_project, workspace),
        run_missing_dashboard_evidence(source_project, workspace, source_evidence),
    ]
    return {
        "ok": all(item["ok"] for item in results),
        "source_project": str(source_project),
        "source_evidence": str(source_evidence),
        "workspace": str(workspace),
        "fixture_count": len(results),
        "failed_fixture_count": sum(1 for item in results if not item["ok"]),
        "fixtures": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run negative fixtures for focused Godot composition validators.")
    parser.add_argument("--source-project", type=Path, required=True)
    parser.add_argument("--source-evidence", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    report = run_fixtures(args.source_project, args.source_evidence, args.workspace)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "fixture_count": report["fixture_count"],
        "failed_fixture_count": report["failed_fixture_count"],
        "workspace": report["workspace"],
    }, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
