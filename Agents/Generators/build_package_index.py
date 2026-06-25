from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def add_group(groups: dict[str, list[str]], family: str, spec_name: str) -> None:
    clean = family.strip()
    if clean:
        groups[clean].append(spec_name)


def build_index(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    projects = manifest.get("projects", [])
    object_groups: dict[str, list[str]] = defaultdict(list)
    resource_groups: dict[str, list[str]] = defaultdict(list)
    runtime_groups: dict[str, list[str]] = defaultdict(list)
    complexity_ladder = []

    for project in projects:
        name = project.get("name", "")
        complexity_ladder.append({
            "name": name,
            "complexity": project.get("complexity"),
            "description": project.get("description", ""),
            "path": project.get("path", ""),
            "main_scene": project.get("main_scene", ""),
            "main_script": project.get("main_script", ""),
            "expected_capture": project.get("expected_capture", ""),
            "composition_counts": project.get("composition_counts", {}),
        })
        for family in project.get("object_families", []):
            add_group(object_groups, family, name)
        for family in project.get("resource_families", []):
            add_group(resource_groups, family, name)
        for assertion in project.get("runtime_assertions", []):
            add_group(runtime_groups, assertion, name)

    complexity_ladder.sort(key=lambda item: (item.get("complexity") is None, item.get("complexity"), item.get("name")))
    return {
        "ok": True,
        "manifest": str(manifest_path.resolve()),
        "generated_root": manifest.get("generated_root", ""),
        "project_count": len(projects),
        "complexity_ladder": complexity_ladder,
        "object_family_count": len(object_groups),
        "resource_family_count": len(resource_groups),
        "runtime_assertion_family_count": len(runtime_groups),
        "object_families": dict(sorted((key, sorted(values)) for key, values in object_groups.items())),
        "resource_families": dict(sorted((key, sorted(values)) for key, values in resource_groups.items())),
        "runtime_assertions": dict(sorted((key, sorted(values)) for key, values in runtime_groups.items())),
    }


def markdown_list(groups: dict[str, list[str]]) -> str:
    lines = []
    for family, specs in groups.items():
        lines.append(f"- `{family}`: {', '.join(f'`{spec}`' for spec in specs)}")
    return "\n".join(lines) if lines else "- none"


def write_markdown(index: dict, path: Path) -> None:
    lines = [
        "# Godot Generated Scene Package Index",
        "",
        f"Manifest: `{index['manifest']}`",
        f"Generated root: `{index['generated_root']}`",
        f"Project count: `{index['project_count']}`",
        "",
        "## Complexity Ladder",
        "",
    ]
    for item in index["complexity_ladder"]:
        lines.extend([
            f"### {item['complexity']}. `{item['name']}`",
            "",
            item["description"],
            "",
            f"- Project: `{item['path']}`",
            f"- Main scene: `{item['main_scene']}`",
            f"- Main script: `{item['main_script']}`",
            f"- Expected capture: `{item['expected_capture']}`",
            "",
        ])
    lines.extend([
        "## Object Families",
        "",
        markdown_list(index["object_families"]),
        "",
        "## Resource Families",
        "",
        markdown_list(index["resource_families"]),
        "",
        "## Runtime Assertions",
        "",
        markdown_list(index["runtime_assertions"]),
        "",
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build grouped package indexes from a generated Godot scene manifest.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--markdown-out", type=Path, default=None)
    args = parser.parse_args()

    index = build_index(args.manifest)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(index, indent=2), encoding="utf-8")
    if args.markdown_out:
        write_markdown(index, args.markdown_out)
    print(json.dumps({
        "ok": index["ok"],
        "project_count": index["project_count"],
        "object_family_count": index["object_family_count"],
        "resource_family_count": index["resource_family_count"],
        "runtime_assertion_family_count": index["runtime_assertion_family_count"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
