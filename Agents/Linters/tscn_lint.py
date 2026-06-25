from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


SECTION_RE = re.compile(r"^\[(?P<kind>[A-Za-z_]+)(?P<attrs>[^\]]*)\]\s*$")
ATTR_RE = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)=(?:"([^"]*)"|([^\s]+))')
EXT_REF_RE = re.compile(r'ExtResource\("([^"]+)"\)')
SUB_REF_RE = re.compile(r'SubResource\("([^"]+)"\)')
UID_RE = re.compile(r'^uid://[A-Za-z0-9_]+$')


@dataclass
class Issue:
    severity: str
    line: int
    code: str
    message: str


@dataclass
class Section:
    kind: str
    attrs: dict[str, str]
    line: int
    body: list[tuple[int, str]] = field(default_factory=list)


def parse_attrs(raw: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    for match in ATTR_RE.finditer(raw):
        key = match.group(1)
        val = match.group(2) if match.group(2) is not None else match.group(3)
        attrs[key] = val
    return attrs


def parse_sections(path: Path) -> tuple[list[Section], list[Issue]]:
    issues: list[Issue] = []
    sections: list[Section] = []
    current: Section | None = None
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except UnicodeDecodeError:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        issues.append(Issue("warning", 0, "encoding-replacement", "File needed replacement decoding. Check encoding."))

    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith(";"):
            continue
        section_match = SECTION_RE.match(stripped)
        if section_match:
            current = Section(section_match.group("kind"), parse_attrs(section_match.group("attrs")), lineno)
            sections.append(current)
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            issues.append(Issue("error", lineno, "bad-section-header", f"Could not parse section header: {stripped}"))
            current = None
            continue
        if current is None:
            issues.append(Issue("error", lineno, "content-before-section", "Content appears before a valid section header."))
        else:
            current.body.append((lineno, line))
    return sections, issues


def node_path(section: Section) -> str:
    name = section.attrs.get("name", "")
    parent = section.attrs.get("parent")
    if parent in (None, "."):
        return name
    return f"{parent}/{name}"


def resource_refs(section: Section) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    ext: list[tuple[int, str]] = []
    sub: list[tuple[int, str]] = []
    for lineno, line in section.body:
        ext.extend((lineno, match.group(1)) for match in EXT_REF_RE.finditer(line))
        sub.extend((lineno, match.group(1)) for match in SUB_REF_RE.finditer(line))
    for key in ("instance",):
        value = section.attrs.get(key, "")
        ext.extend((section.line, match.group(1)) for match in EXT_REF_RE.finditer(value))
        sub.extend((section.line, match.group(1)) for match in SUB_REF_RE.finditer(value))
    return ext, sub


def normalize_res_path(scene_path: Path, res_path: str, project_root: Path | None) -> Path | None:
    if not res_path.startswith("res://"):
        return None
    if project_root is None:
        # Fall back to the scene's nearest ancestor. This is less accurate but still
        # useful for direct single-file linting.
        project_root = find_project_root(scene_path.parent)
    return project_root / res_path.removeprefix("res://")


def find_project_root(start: Path) -> Path:
    current = start.resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "project.godot").exists():
            return candidate
    return start.resolve()


def lint_tscn(path: Path, project_root: Path | None = None) -> dict:
    path = path.resolve()
    project_root = project_root.resolve() if project_root else find_project_root(path.parent)
    sections, issues = parse_sections(path)

    if not sections:
        issues.append(Issue("error", 0, "empty-scene", "No valid sections found."))
        return result(path, project_root, sections, issues)

    first = sections[0]
    if first.kind != "gd_scene":
        issues.append(Issue("error", first.line, "missing-gd-scene-first", "First section must be [gd_scene ...]."))
    else:
        fmt = first.attrs.get("format")
        if fmt != "3":
            issues.append(Issue("warning", first.line, "unexpected-format", f"Expected format=3 for Godot 4.x text scenes, got {fmt!r}."))
        uid = first.attrs.get("uid")
        if uid and not UID_RE.match(uid):
            issues.append(Issue("warning", first.line, "bad-scene-uid", f"Scene uid does not look like uid://...: {uid!r}"))

    valid_kinds = {"gd_scene", "ext_resource", "sub_resource", "node", "connection", "editable", "resource"}
    for section in sections:
        if section.kind not in valid_kinds:
            issues.append(Issue("warning", section.line, "unknown-section-kind", f"Unknown section kind [{section.kind}]."))

    gd_scene_count = sum(1 for section in sections if section.kind == "gd_scene")
    if gd_scene_count != 1:
        issues.append(Issue("error", 0, "gd-scene-count", f"Expected exactly one [gd_scene], found {gd_scene_count}."))

    ext_ids: dict[str, Section] = {}
    sub_ids: dict[str, Section] = {}
    node_paths: dict[str, Section] = {}
    root_nodes: list[Section] = []
    saw_node = False

    for section in sections:
        if section.kind in {"ext_resource", "sub_resource"} and saw_node:
            issues.append(Issue("warning", section.line, "resource-after-node", f"[{section.kind}] appears after [node]; Godot usually writes resources before nodes."))
        if section.kind == "node":
            saw_node = True

        if section.kind == "ext_resource":
            rid = section.attrs.get("id")
            rtype = section.attrs.get("type")
            rpath = section.attrs.get("path")
            if not rid:
                issues.append(Issue("error", section.line, "ext-resource-missing-id", "External resource is missing id."))
            elif rid in ext_ids:
                issues.append(Issue("error", section.line, "duplicate-ext-resource-id", f"Duplicate ext_resource id {rid!r}; first seen on line {ext_ids[rid].line}."))
            else:
                ext_ids[rid] = section
            if not rtype:
                issues.append(Issue("warning", section.line, "ext-resource-missing-type", "External resource is missing type."))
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
            rtype = section.attrs.get("type")
            if not rid:
                issues.append(Issue("error", section.line, "sub-resource-missing-id", "Sub-resource is missing id."))
            elif rid in sub_ids:
                issues.append(Issue("error", section.line, "duplicate-sub-resource-id", f"Duplicate sub_resource id {rid!r}; first seen on line {sub_ids[rid].line}."))
            else:
                sub_ids[rid] = section
            if not rtype:
                issues.append(Issue("warning", section.line, "sub-resource-missing-type", "Sub-resource is missing type."))

        if section.kind == "node":
            name = section.attrs.get("name")
            ntype = section.attrs.get("type")
            parent = section.attrs.get("parent")
            instance = section.attrs.get("instance")
            if not name:
                issues.append(Issue("error", section.line, "node-missing-name", "Node is missing name."))
                continue
            if not ntype and not instance:
                issues.append(Issue("error", section.line, "node-missing-type", f"Node {name!r} must have type or instance."))
            if parent is None:
                root_nodes.append(section)
            full_path = node_path(section)
            if full_path in node_paths:
                issues.append(Issue("error", section.line, "duplicate-node-path", f"Duplicate node path {full_path!r}; first seen on line {node_paths[full_path].line}."))
            else:
                node_paths[full_path] = section
            if parent not in (None, ".") and parent not in node_paths:
                issues.append(Issue("error", section.line, "missing-parent-node", f"Parent path {parent!r} not declared before node {name!r}."))
            if ntype == "TileMapLayer":
                has_tile_set = any(line.strip().startswith("tile_set = ") for _, line in section.body)
                if not has_tile_set:
                    issues.append(Issue("error", section.line, "tilemaplayer-missing-tileset", f"TileMapLayer node {name!r} must declare tile_set so generated tile scenes do not silently render empty."))
            if ntype == "LightOccluder2D":
                has_occluder = any(line.strip().startswith("occluder = ") for _, line in section.body)
                if not has_occluder:
                    issues.append(Issue("error", section.line, "lightoccluder2d-missing-occluder", f"LightOccluder2D node {name!r} must declare an OccluderPolygon2D occluder so generated shadow scenes do not silently render without shadows."))
            if ntype == "Path2D":
                has_curve = any(line.strip().startswith("curve = ") for _, line in section.body)
                if not has_curve:
                    issues.append(Issue("error", section.line, "path2d-missing-curve", f"Path2D node {name!r} must declare a Curve2D curve so generated path-follow scenes do not silently produce zero-length paths."))
            if ntype == "RayCast2D":
                has_target = any(line.strip().startswith("target_position = ") for _, line in section.body)
                if not has_target:
                    issues.append(Issue("error", section.line, "raycast2d-missing-target-position", f"RayCast2D node {name!r} must declare target_position so generated sensing scenes have a deterministic query ray."))
            if ntype == "ShapeCast2D":
                has_target = any(line.strip().startswith("target_position = ") for _, line in section.body)
                has_shape = any(line.strip().startswith("shape = ") for _, line in section.body)
                if not has_target:
                    issues.append(Issue("error", section.line, "shapecast2d-missing-target-position", f"ShapeCast2D node {name!r} must declare target_position so generated sensing scenes have a deterministic sweep."))
                if not has_shape:
                    issues.append(Issue("error", section.line, "shapecast2d-missing-shape", f"ShapeCast2D node {name!r} must declare shape so generated sensing scenes can report collisions."))
            if ntype == "MeshInstance3D":
                has_mesh = any(line.strip().startswith("mesh = ") for _, line in section.body)
                if not has_mesh:
                    issues.append(Issue("error", section.line, "meshinstance3d-missing-mesh", f"MeshInstance3D node {name!r} must declare mesh so generated 3D scenes do not silently render empty."))
            if ntype == "Camera3D":
                has_current = any(line.strip() == "current = true" for _, line in section.body)
                if not has_current:
                    issues.append(Issue("error", section.line, "camera3d-not-current", f"Camera3D node {name!r} must declare current = true so generated rendered validation captures the intended view."))
            if ntype in {"DirectionalLight3D", "OmniLight3D", "SpotLight3D"}:
                has_energy = any(line.strip().startswith("light_energy = ") for _, line in section.body)
                if not has_energy:
                    issues.append(Issue("error", section.line, "light3d-missing-energy", f"{ntype} node {name!r} must declare light_energy so generated lighting scenes have explicit illumination."))
            if ntype == "WorldEnvironment":
                has_environment = any(line.strip().startswith("environment = ") for _, line in section.body)
                if not has_environment:
                    issues.append(Issue("error", section.line, "worldenvironment-missing-environment", f"WorldEnvironment node {name!r} must declare environment so generated 3D scenes have explicit background and ambient settings."))

    if len(root_nodes) != 1:
        issues.append(Issue("error", 0, "root-node-count", f"Expected exactly one root node without parent, found {len(root_nodes)}."))

    for full_path, section in node_paths.items():
        if section.attrs.get("type") == "Area2D":
            shape_prefix = f"{full_path}/"
            has_collision_shape = any(
                candidate.attrs.get("parent") == full_path
                and candidate.attrs.get("type") in {"CollisionShape2D", "CollisionPolygon2D"}
                for candidate in node_paths.values()
            )
            if not has_collision_shape:
                issues.append(Issue("error", section.line, "area2d-missing-collision-shape", f"Area2D node {section.attrs.get('name')!r} must have a direct CollisionShape2D or CollisionPolygon2D child so generated trigger scenes have real overlap geometry."))

    for section in sections:
        ext_refs, sub_refs = resource_refs(section)
        for lineno, rid in ext_refs:
            if rid not in ext_ids:
                issues.append(Issue("error", lineno, "unknown-ext-resource-ref", f"ExtResource({rid!r}) is not declared."))
        for lineno, rid in sub_refs:
            if rid not in sub_ids:
                issues.append(Issue("error", lineno, "unknown-sub-resource-ref", f"SubResource({rid!r}) is not declared."))

    load_steps = first.attrs.get("load_steps") if first.kind == "gd_scene" else None
    if load_steps is not None:
        try:
            expected_min = len(ext_ids) + len(sub_ids) + 1
            actual = int(load_steps)
            if actual < expected_min:
                issues.append(Issue("warning", first.line, "low-load-steps", f"load_steps={actual} is lower than resources+scene minimum {expected_min}. Godot may rewrite it."))
        except ValueError:
            issues.append(Issue("warning", first.line, "bad-load-steps", f"load_steps is not an integer: {load_steps!r}"))

    return result(path, project_root, sections, issues)


def result(path: Path, project_root: Path, sections: list[Section], issues: list[Issue]) -> dict:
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


def iter_scene_files(paths: Iterable[Path]) -> Iterable[Path]:
    for path in paths:
        if path.is_dir():
            yield from sorted(path.rglob("*.tscn"))
        elif path.suffix.lower() == ".tscn":
            yield path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint Godot .tscn text scene files.")
    parser.add_argument("paths", nargs="+", type=Path, help="Scene files or directories to lint.")
    parser.add_argument("--project-root", type=Path, default=None, help="Optional Godot project root for res:// path checks.")
    parser.add_argument("--json", action="store_true", help="Print JSON results.")
    args = parser.parse_args(argv)

    files = list(iter_scene_files(args.paths))
    if not files:
        print("No .tscn files found.", file=sys.stderr)
        return 2

    results = [lint_tscn(path, args.project_root) for path in files]
    if args.json:
        print(json.dumps({"ok": all(item["ok"] for item in results), "results": results}, indent=2))
    else:
        for item in results:
            status = "OK" if item["ok"] else "FAIL"
            print(f"{status} {item['path']} ({item['errors']} errors, {item['warnings']} warnings)")
            for issue in item["issues"]:
                print(f"  {issue['severity'].upper()} line {issue['line']}: {issue['code']} - {issue['message']}")
    return 0 if all(item["ok"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
