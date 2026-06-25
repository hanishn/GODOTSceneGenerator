from __future__ import annotations

import argparse
import json
from pathlib import Path

from tscn_lint import Issue, normalize_res_path, parse_sections, resource_refs


def lint_resource(path: Path, project_root: Path | None = None) -> dict:
    path = path.resolve()
    project_root = project_root.resolve() if project_root else path.parent.resolve()
    sections, issues = parse_sections(path)

    if not sections:
        issues.append(Issue("error", 0, "empty-resource", "No valid sections found."))
        return result(path, project_root, sections, issues)

    first = sections[0]
    if first.kind != "gd_resource":
        issues.append(Issue("error", first.line, "missing-gd-resource-first", "First section must be [gd_resource ...]."))
    else:
        if not first.attrs.get("type"):
            issues.append(Issue("error", first.line, "gd-resource-missing-type", "Resource header is missing type."))
        fmt = first.attrs.get("format")
        if fmt != "3":
            issues.append(Issue("warning", first.line, "unexpected-format", f"Expected format=3 for Godot 4.x text resources, got {fmt!r}."))

    valid_kinds = {"gd_resource", "ext_resource", "sub_resource", "resource"}
    for section in sections:
        if section.kind not in valid_kinds:
            issues.append(Issue("warning", section.line, "unknown-section-kind", f"Unknown section kind [{section.kind}]."))

    gd_resource_count = sum(1 for section in sections if section.kind == "gd_resource")
    if gd_resource_count != 1:
        issues.append(Issue("error", 0, "gd-resource-count", f"Expected exactly one [gd_resource], found {gd_resource_count}."))
    if not any(section.kind == "resource" for section in sections):
        issues.append(Issue("error", 0, "gd-resource-missing-resource-section", "Text resources must include a [resource] body section for Godot to load properties."))

    ext_ids = {}
    sub_ids = {}
    for section in sections:
        if section.kind == "ext_resource":
            rid = section.attrs.get("id")
            rpath = section.attrs.get("path")
            if not rid:
                issues.append(Issue("error", section.line, "ext-resource-missing-id", "External resource is missing id."))
            elif rid in ext_ids:
                issues.append(Issue("error", section.line, "duplicate-ext-resource-id", f"Duplicate ext_resource id {rid!r}; first seen on line {ext_ids[rid].line}."))
            else:
                ext_ids[rid] = section
            if not rpath:
                issues.append(Issue("error", section.line, "ext-resource-missing-path", "External resource is missing path."))
            else:
                full = normalize_res_path(path, rpath, project_root)
                if full is None:
                    issues.append(Issue("warning", section.line, "non-res-resource-path", f"External resource path is not res://: {rpath}"))
                elif not full.exists():
                    issues.append(Issue("error", section.line, "missing-ext-resource-file", f"External resource file does not exist: {full}"))

        if section.kind == "sub_resource":
            rid = section.attrs.get("id")
            if not rid:
                issues.append(Issue("error", section.line, "sub-resource-missing-id", "Sub-resource is missing id."))
            elif rid in sub_ids:
                issues.append(Issue("error", section.line, "duplicate-sub-resource-id", f"Duplicate sub_resource id {rid!r}; first seen on line {sub_ids[rid].line}."))
            else:
                sub_ids[rid] = section

    for section in sections:
        ext_refs, sub_refs = resource_refs(section)
        for lineno, rid in ext_refs:
            if rid not in ext_ids:
                issues.append(Issue("error", lineno, "unknown-ext-resource-ref", f"ExtResource({rid!r}) is not declared."))
        for lineno, rid in sub_refs:
            if rid not in sub_ids:
                issues.append(Issue("error", lineno, "unknown-sub-resource-ref", f"SubResource({rid!r}) is not declared."))

    return result(path, project_root, sections, issues)


def result(path: Path, project_root: Path, sections, issues: list[Issue]) -> dict:
    errors = sum(1 for issue in issues if issue.severity == "error")
    warnings = sum(1 for issue in issues if issue.severity == "warning")
    return {
        "path": str(path),
        "project_root": str(project_root),
        "ok": errors == 0,
        "errors": errors,
        "warnings": warnings,
        "section_count": len(sections),
        "issues": [issue.__dict__ for issue in sorted(issues, key=lambda item: (item.severity != "error", item.line, item.code))],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint Godot .tres text resource files.")
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--project-root", type=Path, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    files = []
    for path in args.paths:
        if path.is_dir():
            files.extend(sorted(path.rglob("*.tres")))
        elif path.suffix.lower() == ".tres":
            files.append(path)
    results = [lint_resource(path, args.project_root) for path in files]
    report = {
        "ok": all(item["ok"] for item in results),
        "resource_count": len(results),
        "results": results,
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Resources: {report['resource_count']}")
        print("Status:", "OK" if report["ok"] else "FAIL")
        for item in results:
            if item["issues"]:
                print(f"- {item['path']}")
                for issue in item["issues"]:
                    print(f"  {issue['severity'].upper()} line {issue['line']}: {issue['code']} - {issue['message']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
