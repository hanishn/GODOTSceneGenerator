from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


DEFAULT_RESIDUAL_RISKS = [
    "Pixel-region validation does not prove semantic object identity.",
    "Label readability and overlap quality still need a stronger visual or OCR-style check.",
    "Focused composition path is not yet promoted into the full 32-spec generated-scene batch.",
]

ROOT = Path(__file__).resolve().parents[2]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def runtime_result(runtime: dict) -> dict:
    results = runtime.get("results", [])
    if not results:
        return {}
    return results[0]


def build_dashboard(*, evidence_root: Path, project: Path, sprint: str, todo: str) -> dict:
    evidence_root = evidence_root.resolve()
    project = project.resolve()
    shell_lint_path = evidence_root / "composition-shell-lint.json"
    runtime_path = evidence_root / "runtime-verification.json"
    project_lint_path = evidence_root / "project-scene-lint.json"
    visual_regions_path = evidence_root / "composition-visual-regions.json"
    generation_path = evidence_root / "generation-output.json"

    shell_lint = read_json(shell_lint_path)
    runtime = read_json(runtime_path)
    project_lint = read_json(project_lint_path)
    visual_regions = read_json(visual_regions_path)
    generation = read_json(generation_path)
    runtime_first = runtime_result(runtime)
    runtime_files = runtime_first.get("files", {})
    capture = Path(runtime_files.get("capture") or project / "captures" / "composition_fantasy_camp_3d.png")

    validation = {
        "generation_ok": generation.get("ok") is True,
        "shell_lint_ok": shell_lint.get("ok") is True,
        "runtime_ok": runtime.get("ok") is True,
        "project_lint_ok": project_lint.get("ok") is True,
        "visual_regions_ok": visual_regions.get("ok") is True,
        "capture_exists": capture.exists(),
    }
    region_rows = [
        {
            "name": region.get("name"),
            "ok": region.get("ok") is True,
            "unique_rgb_samples": region.get("unique_rgb_samples"),
            "luminance_range": region.get("luminance_range"),
            "non_background_ratio": region.get("non_background_ratio"),
        }
        for region in visual_regions.get("regions", [])
    ]
    hashes = {
        "composition_generator": sha256(ROOT / "Agents" / "Composition" / "composition_generator.py"),
        "composition_shell_linter": sha256(ROOT / "Agents" / "Composition" / "validate_composition_shell.py"),
        "composition_visual_region_validator": sha256(ROOT / "Agents" / "Composition" / "validate_composition_visual_regions.py"),
        "composition_dashboard_builder": sha256(Path(__file__)),
        "readme": sha256(ROOT / "Agents" / "Composition" / "README.md"),
        "main_scene": sha256(project / "scenes" / "main.tscn"),
        "main_script": sha256(project / "scripts" / "main.gd"),
        "capture": sha256(capture),
    }
    dashboard = {
        "ok": all(validation.values()),
        "sprint": sprint,
        "todo": todo,
        "project": str(project),
        "evidence_root": str(evidence_root),
        "feature_capability": "Focused composition dashboard/report aggregation",
        "validation": validation,
        "counts": {
            "prop_instances": shell_lint.get("prop_instance_count"),
            "world_labels": shell_lint.get("label_count"),
            "overlay_labels": shell_lint.get("overlay_label_count"),
            "visual_regions": visual_regions.get("region_count"),
            "failed_visual_regions": sum(1 for region in visual_regions.get("regions", []) if region.get("ok") is not True),
        },
        "runtime": {
            "godot_ok": runtime_first.get("godot", {}).get("returncode") == 0,
            "godot_duration_seconds": runtime_first.get("godot", {}).get("duration_seconds"),
            "lint_ok": runtime_first.get("lint", {}).get("returncode") == 0,
            "capture": str(capture),
            "capture_png": runtime_files.get("capture_png", {}),
        },
        "visual_regions": region_rows,
        "hashes": hashes,
        "source_reports": {
            "generation": str(generation_path),
            "shell_lint": str(shell_lint_path),
            "runtime": str(runtime_path),
            "project_lint": str(project_lint_path),
            "visual_regions": str(visual_regions_path),
        },
        "residual_risks": DEFAULT_RESIDUAL_RISKS,
    }
    return dashboard


def pass_fail(value: bool) -> str:
    return "PASS" if value else "FAIL"


def write_markdown(dashboard: dict, path: Path) -> None:
    lines = [
        "# Godot Composition Dashboard",
        "",
        f"Status: `{pass_fail(dashboard['ok'])}`",
        f"Sprint: `{dashboard['sprint']}`",
        f"Todo: `{dashboard['todo']}`",
        "",
        f"Project: `{dashboard['project']}`",
        f"Evidence root: `{dashboard['evidence_root']}`",
        "",
        "## Validation Gates",
        "",
    ]
    for name, ok in dashboard["validation"].items():
        lines.append(f"- `{name}`: `{pass_fail(ok)}`")
    counts = dashboard["counts"]
    capture_png = dashboard["runtime"].get("capture_png", {})
    lines.extend([
        "",
        "## Counts",
        "",
        f"- Prop instances: `{counts['prop_instances']}`",
        f"- World labels: `{counts['world_labels']}`",
        f"- Overlay labels: `{counts['overlay_labels']}`",
        f"- Visual regions: `{counts['visual_regions']}`",
        f"- Failed visual regions: `{counts['failed_visual_regions']}`",
        "",
        "## Capture",
        "",
        f"- Path: `{dashboard['runtime']['capture']}`",
        f"- Valid PNG: `{str(capture_png.get('valid_png')).lower()}`",
        f"- Dimensions: `{capture_png.get('width')} x {capture_png.get('height')}`",
        f"- Unique RGB samples: `{capture_png.get('pixel_variation', {}).get('unique_rgb_samples')}`",
        f"- Luminance range: `{capture_png.get('pixel_variation', {}).get('luminance_range')}`",
        "",
        "## Visual Regions",
        "",
        "| Region | Status | Unique RGB | Luminance range | Non-background ratio |",
        "|---|---|---:|---:|---:|",
    ])
    for region in dashboard["visual_regions"]:
        lines.append(
            f"| `{region['name']}` | `{pass_fail(region['ok'])}` | "
            f"{region['unique_rgb_samples']} | {region['luminance_range']} | {region['non_background_ratio']} |"
        )
    lines.extend(["", "## Hashes", ""])
    for name, value in dashboard["hashes"].items():
        lines.append(f"- `{name}`: `{value}`")
    lines.extend(["", "## Source Reports", ""])
    for name, value in dashboard["source_reports"].items():
        lines.append(f"- `{name}`: `{value}`")
    lines.extend(["", "## Residual Risks", ""])
    for risk in dashboard["residual_risks"]:
        lines.append(f"- {risk}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a focused Godot composition evidence dashboard.")
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--sprint", required=True)
    parser.add_argument("--todo", required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--markdown-out", type=Path, required=True)
    args = parser.parse_args()

    dashboard = build_dashboard(
        evidence_root=args.evidence_root,
        project=args.project,
        sprint=args.sprint,
        todo=args.todo,
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(dashboard, indent=2), encoding="utf-8")
    write_markdown(dashboard, args.markdown_out)
    print(json.dumps({
        "ok": dashboard["ok"],
        "project": dashboard["project"],
        "visual_regions": dashboard["counts"]["visual_regions"],
        "failed_visual_regions": dashboard["counts"]["failed_visual_regions"],
        "dashboard_json": str(args.json_out.resolve()),
        "dashboard_markdown": str(args.markdown_out.resolve()),
    }, indent=2))
    return 0 if dashboard["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
