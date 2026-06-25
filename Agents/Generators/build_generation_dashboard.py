from __future__ import annotations

import argparse
import json
from pathlib import Path


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def spec_names(report: dict) -> set[str]:
    return {item.get("spec", "") for item in report.get("results", []) if item.get("spec")}


def build_dashboard(
    *,
    manifest_path: Path,
    package_index_path: Path,
    batch_report_path: Path,
    capture_baseline_report_path: Path,
    visual_region_report_path: Path,
    visual_region_coverage_report_path: Path,
    visual_region_fixtures_report_path: Path,
) -> dict:
    manifest = read_json(manifest_path)
    package_index = read_json(package_index_path)
    batch_report = read_json(batch_report_path)
    capture_baseline_report = read_json(capture_baseline_report_path)
    visual_region_report = read_json(visual_region_report_path)
    visual_region_coverage_report = read_json(visual_region_coverage_report_path)
    visual_region_fixtures_report = read_json(visual_region_fixtures_report_path)

    projects = manifest.get("projects", [])
    project_names = {project.get("name", "") for project in projects if project.get("name")}
    baseline_specs = spec_names(capture_baseline_report)
    visual_specs = spec_names(visual_region_report)
    projects_without_baseline = sorted(project_names - baseline_specs)
    projects_without_visual_regions = sorted(project_names - visual_specs)
    baseline_without_visual_regions = sorted(baseline_specs - visual_specs)

    complexity_ladder = [
        {
            "name": project.get("name"),
            "complexity": project.get("complexity"),
            "has_capture_baseline": project.get("name") in baseline_specs,
            "has_visual_regions": project.get("name") in visual_specs,
            "object_families": project.get("object_families", []),
            "resource_families": project.get("resource_families", []),
            "runtime_assertions": project.get("runtime_assertions", []),
            "composition_counts": project.get("composition_counts", {}),
        }
        for project in sorted(projects, key=lambda item: (item.get("complexity") is None, item.get("complexity"), item.get("name", "")))
    ]

    validation = {
        "batch_ok": batch_report.get("ok") is True,
        "capture_baselines_ok": capture_baseline_report.get("ok") is True,
        "visual_regions_ok": visual_region_report.get("ok") is True,
        "visual_region_coverage_ok": visual_region_coverage_report.get("ok") is True,
        "visual_region_fixtures_ok": visual_region_fixtures_report.get("ok") is True,
    }
    dashboard = {
        "ok": all(validation.values()) and not baseline_without_visual_regions,
        "generated_root": manifest.get("generated_root"),
        "project_count": len(projects),
        "capture_baseline_count": capture_baseline_report.get("spec_count", len(baseline_specs)),
        "visual_region_spec_count": visual_region_report.get("spec_count", len(visual_specs)),
        "visual_region_fixture_count": visual_region_fixtures_report.get("fixture_count"),
        "object_family_count": package_index.get("object_family_count"),
        "resource_family_count": package_index.get("resource_family_count"),
        "runtime_assertion_family_count": package_index.get("runtime_assertion_family_count"),
        "validation": validation,
        "coverage": {
            "projects_without_capture_baseline_count": len(projects_without_baseline),
            "projects_without_capture_baseline": projects_without_baseline,
            "projects_without_visual_regions_count": len(projects_without_visual_regions),
            "projects_without_visual_regions": projects_without_visual_regions,
            "baseline_without_visual_regions_count": len(baseline_without_visual_regions),
            "baseline_without_visual_regions": baseline_without_visual_regions,
        },
        "complexity_ladder": complexity_ladder,
        "source_reports": {
            "manifest": str(manifest_path.resolve()),
            "package_index": str(package_index_path.resolve()),
            "batch_report": str(batch_report_path.resolve()),
            "capture_baseline_report": str(capture_baseline_report_path.resolve()),
            "visual_region_report": str(visual_region_report_path.resolve()),
            "visual_region_coverage_report": str(visual_region_coverage_report_path.resolve()),
            "visual_region_fixtures_report": str(visual_region_fixtures_report_path.resolve()),
        },
    }
    return dashboard


def yes_no(value: bool) -> str:
    return "yes" if value else "no"


def write_markdown(dashboard: dict, path: Path) -> None:
    lines = [
        "# Godot Generation Coverage Dashboard",
        "",
        f"Generated root: `{dashboard['generated_root']}`",
        f"Overall status: `{'PASS' if dashboard['ok'] else 'FAIL'}`",
        "",
        "## Summary",
        "",
        f"- Generated projects: `{dashboard['project_count']}`",
        f"- Capture baselines: `{dashboard['capture_baseline_count']}`",
        f"- Visual-region specs: `{dashboard['visual_region_spec_count']}`",
        f"- Visual-region fixtures: `{dashboard['visual_region_fixture_count']}`",
        f"- Object families: `{dashboard['object_family_count']}`",
        f"- Resource families: `{dashboard['resource_family_count']}`",
        f"- Runtime assertion families: `{dashboard['runtime_assertion_family_count']}`",
        "",
        "## Validation Gates",
        "",
    ]
    for name, ok in dashboard["validation"].items():
        lines.append(f"- `{name}`: `{'PASS' if ok else 'FAIL'}`")
    coverage = dashboard["coverage"]
    lines.extend([
        "",
        "## Coverage Gaps",
        "",
        f"- Projects without capture baselines: `{coverage['projects_without_capture_baseline_count']}`",
        f"- Projects without visual-region specs: `{coverage['projects_without_visual_regions_count']}`",
        f"- Capture baselines without visual-region specs: `{coverage['baseline_without_visual_regions_count']}`",
        "",
        "## Projects Without Capture Baselines",
        "",
    ])
    lines.extend([f"- `{name}`" for name in coverage["projects_without_capture_baseline"]] or ["- none"])
    lines.extend(["", "## Projects Without Visual Regions", ""])
    lines.extend([f"- `{name}`" for name in coverage["projects_without_visual_regions"]] or ["- none"])
    lines.extend(["", "## Complexity Ladder Coverage", "", "| # | Spec | Baseline | Visual regions |", "|---:|---|---|---|"])
    for item in dashboard["complexity_ladder"]:
        lines.append(
            f"| {item['complexity']} | `{item['name']}` | {yes_no(item['has_capture_baseline'])} | {yes_no(item['has_visual_regions'])} |"
        )
    count_items = [
        item for item in dashboard["complexity_ladder"]
        if item.get("composition_counts")
    ]
    lines.extend(["", "## Composition Count Contracts", ""])
    if count_items:
        for item in count_items:
            counts = item["composition_counts"]
            lines.extend([
                f"### `{item['name']}`",
                "",
                "| Count | Value |",
                "|---|---:|",
            ])
            for key in sorted(counts):
                lines.append(f"| `{key}` | {counts[key]} |")
            lines.append("")
    else:
        lines.append("- none")
    lines.extend(["", "## Source Reports", ""])
    for label, report_path in dashboard["source_reports"].items():
        lines.append(f"- `{label}`: `{report_path}`")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a combined Godot generated-scene coverage dashboard.")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--package-index", type=Path, required=True)
    parser.add_argument("--batch-report", type=Path, required=True)
    parser.add_argument("--capture-baseline-report", type=Path, required=True)
    parser.add_argument("--visual-region-report", type=Path, required=True)
    parser.add_argument("--visual-region-coverage-report", type=Path, required=True)
    parser.add_argument("--visual-region-fixtures-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--markdown-out", type=Path, default=None)
    args = parser.parse_args()

    dashboard = build_dashboard(
        manifest_path=args.manifest,
        package_index_path=args.package_index,
        batch_report_path=args.batch_report,
        capture_baseline_report_path=args.capture_baseline_report,
        visual_region_report_path=args.visual_region_report,
        visual_region_coverage_report_path=args.visual_region_coverage_report,
        visual_region_fixtures_report_path=args.visual_region_fixtures_report,
    )
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(dashboard, indent=2), encoding="utf-8")
    if args.markdown_out:
        write_markdown(dashboard, args.markdown_out)
    print(json.dumps({
        "ok": dashboard["ok"],
        "project_count": dashboard["project_count"],
        "capture_baseline_count": dashboard["capture_baseline_count"],
        "visual_region_spec_count": dashboard["visual_region_spec_count"],
        "projects_without_capture_baseline_count": dashboard["coverage"]["projects_without_capture_baseline_count"],
        "projects_without_visual_regions_count": dashboard["coverage"]["projects_without_visual_regions_count"],
    }, indent=2))
    return 0 if dashboard["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
