from __future__ import annotations

import argparse
import json
from pathlib import Path

from resource_lint import lint_resource
from tscn_lint import lint_tscn


DEFAULT_EXCLUDES = {".godot", ".git", "addons/.cache"}


def should_skip(path: Path, root: Path) -> bool:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    parts = set(rel.parts)
    return any(excluded in parts for excluded in DEFAULT_EXCLUDES)


def lint_gdscript(path: Path, root: Path) -> dict:
    issues = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines, start=1):
        if "PackedVector2Array(" in line and "Vector2" in line and "PackedVector2Array([" not in line:
            issues.append({
                "severity": "error",
                "line": index,
                "code": "gdscript-packedvector2array-varargs",
                "message": "PackedVector2Array must be constructed from an array, for example PackedVector2Array([Vector2(...)]).",
            })
        stripped = line.strip()
        if stripped.startswith("var ") and ":=" in stripped and any(pattern in stripped for pattern in ["_sample_points[", "max(", "abs("]):
            issues.append({
                "severity": "error",
                "line": index,
                "code": "gdscript-ambiguous-variant-inference",
                "message": "Generated GDScript must use explicit type annotations for variables inferred from Variant-prone expressions such as array indexing, max(), or abs().",
            })
    return {
        "path": str(path.relative_to(root)),
        "ok": not issues,
        "errors": sum(1 for issue in issues if issue["severity"] == "error"),
        "warnings": sum(1 for issue in issues if issue["severity"] == "warning"),
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint every .tscn scene in a Godot project.")
    parser.add_argument("project_root", type=Path, help="Path containing project.godot.")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON report path.")
    parser.add_argument("--print-json", action="store_true", help="Print JSON report to stdout.")
    args = parser.parse_args()

    root = args.project_root.resolve()
    if not (root / "project.godot").exists():
        print(f"ERROR: project.godot not found under {root}")
        return 2

    files = [path for path in sorted(root.rglob("*.tscn")) if not should_skip(path, root)]
    resources = [path for path in sorted(root.rglob("*.tres")) if not should_skip(path, root)]
    scripts = [path for path in sorted(root.rglob("*.gd")) if not should_skip(path, root)]
    results = [lint_tscn(path, root) for path in files]
    resource_results = [lint_resource(path, root) for path in resources]
    script_results = [lint_gdscript(path, root) for path in scripts]
    project_errors = []
    if not files:
        project_errors.append({
            "severity": "error",
            "line": 0,
            "code": "project-has-no-scene-files",
            "message": "Project contains project.godot but no .tscn scene files.",
        })
    report = {
        "project_root": str(root),
        "scene_count": len(files),
        "resource_count": len(resources),
        "script_count": len(scripts),
        "ok": all(item["ok"] for item in results) and all(item["ok"] for item in resource_results) and all(item["ok"] for item in script_results) and not project_errors,
        "error_count": sum(item["errors"] for item in results) + sum(item["errors"] for item in resource_results) + sum(item["errors"] for item in script_results) + len(project_errors),
        "warning_count": sum(item["warnings"] for item in results) + sum(item["warnings"] for item in resource_results) + sum(item["warnings"] for item in script_results),
        "project_issues": project_errors,
        "results": results,
        "resource_results": resource_results,
        "script_results": script_results,
    }

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.print_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Project: {root}")
        print(f"Scenes: {report['scene_count']}")
        print(f"Resources: {report['resource_count']}")
        print(f"Scripts: {report['script_count']}")
        print(f"Errors: {report['error_count']}")
        print(f"Warnings: {report['warning_count']}")
        print("Status:", "OK" if report["ok"] else "FAIL")
        for issue in project_errors:
            print(f"  {issue['severity'].upper()} line {issue['line']}: {issue['code']} - {issue['message']}")
        for result in results:
            if result["issues"]:
                print(f"- {result['path']}")
                for issue in result["issues"]:
                    print(f"  {issue['severity'].upper()} line {issue['line']}: {issue['code']} - {issue['message']}")
        for result in resource_results:
            if result["issues"]:
                print(f"- {result['path']}")
                for issue in result["issues"]:
                    print(f"  {issue['severity'].upper()} line {issue['line']}: {issue['code']} - {issue['message']}")
        for result in script_results:
            if result["issues"]:
                print(f"- {result['path']}")
                for issue in result["issues"]:
                    print(f"  {issue['severity'].upper()} line {issue['line']}: {issue['code']} - {issue['message']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
