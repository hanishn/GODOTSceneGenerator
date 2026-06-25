from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


SPEC_NAME = "composition_fantasy_camp_3d"
FEATURE_CAPABILITY = "serialized_banner_animation_resource"
ANIMATION_ID = "Animation_banner_sway"
LIBRARY_ID = "AnimationLibrary_banner"
ANIMATION_NAME = "banner_sway"
PLAYER_NODE = '[node name="BannerAnimationPlayer" type="AnimationPlayer" parent="World"]'
EXTERNAL_LIBRARY_PATH = Path("resources/banner_sway_library.tres")
EXTERNAL_LIBRARY_RESOURCE_ID = "11_banner_anim"
REQUIRED_TRACK_PATHS = [
    "CampBanner_01/BannerCloth:position",
    "CampBanner_02/BannerCloth:position",
    "CampBanner_01/BannerCloth:rotation_degrees",
    "CampBanner_02/BannerCloth:rotation_degrees",
    "CampBanner_01/BannerCloth:scale",
    "CampBanner_02/BannerCloth:scale",
]
REQUIRED_SCRIPT_TOKENS = [
    'func _validate_serialized_banner_animation() -> void:',
    'var animation := player.get_animation("banner_sway")',
    'player.has_animation("banner_sway")',
    'player.seek(time, true)',
    "serialized_banner_animation_tracks",
]
FORBIDDEN_SCRIPT_TOKENS = [
    "Animation.new()",
    "AnimationLibrary.new()",
    "add_animation_library",
]


def issue(severity: str, code: str, message: str, path: Path | None = None) -> dict:
    return {
        "severity": severity,
        "code": code,
        "message": message,
        "path": str(path) if path else None,
    }


def find_projects(path: Path) -> list[Path]:
    path = path.resolve()
    if (path / "project.godot").exists():
        return [path]
    return sorted(p.parent for p in path.rglob("project.godot") if p.parent.name == SPEC_NAME)


def extract_section(text: str, header_pattern: str) -> str:
    match = re.search(header_pattern, text, re.MULTILINE)
    if not match:
        return ""
    start = match.start()
    next_header = re.search(r"^\[", text[match.end() :], re.MULTILINE)
    if not next_header:
        return text[start:]
    return text[start : match.end() + next_header.start()]


def vector3_count(values_block: str) -> int:
    return len(re.findall(r"Vector3\(", values_block))


def validate_project(project: Path) -> dict:
    project = project.resolve()
    scene_path = project / "scenes" / "main.tscn"
    script_path = project / "scripts" / "main.gd"
    animation_library_path = project / EXTERNAL_LIBRARY_PATH
    issues: list[dict] = []

    if project.name != SPEC_NAME:
        issues.append(issue("error", "serialized-animation-unexpected-project-name", f"Expected project directory named {SPEC_NAME}.", project))
    if not scene_path.exists():
        issues.append(issue("error", "serialized-animation-missing-main-scene", "Missing scenes/main.tscn.", scene_path))
    if not script_path.exists():
        issues.append(issue("error", "serialized-animation-missing-main-script", "Missing scripts/main.gd.", script_path))
    if not animation_library_path.exists():
        issues.append(issue("error", "serialized-animation-missing-external-library", f"Missing {EXTERNAL_LIBRARY_PATH}.", animation_library_path))

    scene_text = scene_path.read_text(encoding="utf-8") if scene_path.exists() else ""
    script_text = script_path.read_text(encoding="utf-8") if script_path.exists() else ""
    animation_library_text = animation_library_path.read_text(encoding="utf-8") if animation_library_path.exists() else ""

    animation_header = rf'^\[sub_resource type="Animation" id="{re.escape(ANIMATION_ID)}"\]'
    animation_section = extract_section(animation_library_text, animation_header)
    library_section = extract_section(animation_library_text, r'^\[resource\]')
    player_section = extract_section(scene_text, rf'^{re.escape(PLAYER_NODE)}')

    if not animation_section:
        issues.append(issue("error", "serialized-animation-missing-animation-subresource", f"Missing Animation sub_resource {ANIMATION_ID}.", animation_library_path))
    if not library_section:
        issues.append(issue("error", "serialized-animation-missing-library-resource", "Missing [resource] section in external AnimationLibrary.", animation_library_path))
    if not player_section:
        issues.append(issue("error", "serialized-animation-missing-player-node", "Missing BannerAnimationPlayer node under World.", scene_path))

    expected_ext_resource = f'[ext_resource type="AnimationLibrary" path="res://{EXTERNAL_LIBRARY_PATH.as_posix()}" id="{EXTERNAL_LIBRARY_RESOURCE_ID}"]'
    if expected_ext_resource not in scene_text:
        issues.append(issue("error", "serialized-animation-missing-external-library-ext-resource", f"main.tscn must reference external animation library: {expected_ext_resource}", scene_path))
    if f'&"{ANIMATION_NAME}": SubResource("{ANIMATION_ID}")' not in library_section:
        issues.append(issue("error", "serialized-animation-library-missing-binding", f"AnimationLibrary must bind {ANIMATION_NAME} to {ANIMATION_ID}.", animation_library_path))
    if f'libraries/ = ExtResource("{EXTERNAL_LIBRARY_RESOURCE_ID}")' not in player_section:
        issues.append(issue("error", "serialized-animation-player-missing-library", f"BannerAnimationPlayer must bind external resource {EXTERNAL_LIBRARY_RESOURCE_ID}.", scene_path))
    for forbidden_token in ['[sub_resource type="Animation" id="Animation_banner_sway"]', f'[sub_resource type="AnimationLibrary" id="{LIBRARY_ID}"]', f'libraries/ = SubResource("{LIBRARY_ID}")']:
        if forbidden_token in scene_text:
            issues.append(issue("error", "serialized-animation-embedded-resource-regression", f"main.tscn should not embed the banner animation resource: {forbidden_token}", scene_path))

    track_matches = re.findall(r'tracks/(\d+)/type = "([^"]+)"', animation_section)
    track_indices = sorted({int(index) for index, _track_type in track_matches})
    track_paths = {
        int(index): path
        for index, path in re.findall(r'tracks/(\d+)/path = NodePath\("([^"]+)"\)', animation_section)
    }
    track_key_blocks = {
        int(index): block
        for index, block in re.findall(r'tracks/(\d+)/keys = \{\n(.*?)\n\}', animation_section, re.DOTALL)
    }

    if len(track_matches) != len(REQUIRED_TRACK_PATHS):
        issues.append(issue("error", "serialized-animation-wrong-track-count", f"Expected {len(REQUIRED_TRACK_PATHS)} value tracks, found {len(track_matches)}.", animation_library_path))
    if track_indices != list(range(len(REQUIRED_TRACK_PATHS))):
        issues.append(issue("error", "serialized-animation-noncontiguous-tracks", f"Expected contiguous track indices 0-{len(REQUIRED_TRACK_PATHS) - 1}, found {track_indices}.", animation_library_path))

    total_key_count = 0
    per_track_key_counts: dict[str, int] = {}
    for index, expected_path in enumerate(REQUIRED_TRACK_PATHS):
        actual_path = track_paths.get(index)
        if actual_path != expected_path:
            issues.append(issue("error", "serialized-animation-wrong-track-path", f"Track {index} expected {expected_path}, found {actual_path}.", animation_library_path))
        key_block = track_key_blocks.get(index, "")
        if '"times": PackedFloat32Array(0, 0.5, 1)' not in key_block:
            issues.append(issue("error", "serialized-animation-wrong-key-times", f"Track {index} must key times 0, 0.5, 1.", animation_library_path))
        key_count = vector3_count(key_block)
        per_track_key_counts[str(index)] = key_count
        total_key_count += key_count
        if key_count != 3:
            issues.append(issue("error", "serialized-animation-wrong-key-count", f"Track {index} expected 3 Vector3 values, found {key_count}.", animation_library_path))

    if total_key_count != 18:
        issues.append(issue("error", "serialized-animation-wrong-total-key-count", f"Expected 18 Vector3 values, found {total_key_count}.", animation_library_path))

    for token in REQUIRED_SCRIPT_TOKENS:
        if token not in script_text:
            issues.append(issue("error", "serialized-animation-missing-script-token", f"main.gd missing required serialized animation token: {token}", script_path))
    for token in FORBIDDEN_SCRIPT_TOKENS:
        if token in script_text:
            issues.append(issue("error", "serialized-animation-runtime-construction-regression", f"main.gd must not construct animation resources at runtime: {token}", script_path))

    return {
        "ok": not any(item["severity"] == "error" for item in issues),
        "project": str(project),
        "feature_capability": FEATURE_CAPABILITY,
        "scene_path": str(scene_path),
        "script_path": str(script_path),
        "animation_library_path": str(animation_library_path),
        "external_library_expected_path": f"res://{EXTERNAL_LIBRARY_PATH.as_posix()}",
        "animation_subresource_found": bool(animation_section),
        "animation_library_found": animation_library_path.exists(),
        "animation_library_resource_section_found": bool(library_section),
        "animation_player_found": bool(player_section),
        "external_library_ext_resource_found": expected_ext_resource in scene_text,
        "animation_library_binding_found": f'&"{ANIMATION_NAME}": SubResource("{ANIMATION_ID}")' in library_section,
        "player_library_binding_found": f'libraries/ = ExtResource("{EXTERNAL_LIBRARY_RESOURCE_ID}")' in player_section,
        "track_count": len(track_matches),
        "expected_track_count": len(REQUIRED_TRACK_PATHS),
        "track_paths": [track_paths.get(index) for index in range(len(REQUIRED_TRACK_PATHS))],
        "expected_track_paths": REQUIRED_TRACK_PATHS,
        "per_track_key_counts": per_track_key_counts,
        "total_key_count": total_key_count,
        "expected_total_key_count": 18,
        "forbidden_runtime_animation_tokens": FORBIDDEN_SCRIPT_TOKENS,
        "issues": issues,
    }


def validate_path(path: Path) -> dict:
    projects = find_projects(path)
    results = [validate_project(project) for project in projects]
    all_issues = [item for result in results for item in result["issues"]]
    return {
        "ok": bool(projects) and not any(item["severity"] == "error" for item in all_issues),
        "root": str(path.resolve()),
        "feature_capability": FEATURE_CAPABILITY,
        "target_spec": SPEC_NAME,
        "project_count": len(projects),
        "validated_project_count": len(results),
        "projects": results,
        "issues": all_issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate serialized Animation resources in generated Godot composition scenes.")
    parser.add_argument("path", type=Path, help="Generated composition project directory or a root containing generated projects.")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    report = validate_path(args.path)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
