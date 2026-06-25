from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


REQUIRED_FIELDS = {
    "name",
    "path",
    "description",
    "complexity",
    "object_families",
    "resource_families",
    "runtime_assertions",
    "main_scene",
    "main_script",
    "expected_capture",
}


def read_text_if_exists(path: Path) -> str:
    if path.exists() and path.is_file():
        return path.read_text(encoding="utf-8", errors="replace")
    return ""


def read_project_texts(project: Path) -> tuple[str, str]:
    scene_texts = []
    script_texts = []
    if project.exists():
        for path in sorted(project.rglob("*.tscn")):
            scene_texts.append(read_text_if_exists(path))
        for path in sorted(project.rglob("*.gd")):
            script_texts.append(read_text_if_exists(path))
    return "\n".join(scene_texts), "\n".join(script_texts)


def validate_entry(entry: dict) -> dict:
    issues = []
    missing_fields = sorted(REQUIRED_FIELDS - set(entry))
    for field in missing_fields:
        issues.append(f"missing field: {field}")

    project = Path(entry.get("path", ""))
    main_scene = Path(entry.get("main_scene", ""))
    main_script = Path(entry.get("main_script", ""))
    expected_capture = Path(entry.get("expected_capture", ""))

    if not project.exists():
        issues.append(f"project path does not exist: {project}")
    if not (project / "project.godot").exists():
        issues.append(f"project.godot missing under: {project}")
    if not main_scene.exists():
        issues.append(f"main_scene missing: {main_scene}")
    if not main_script.exists():
        issues.append(f"main_script missing: {main_script}")
    if expected_capture.name != f"{entry.get('name')}.png":
        issues.append(f"expected_capture filename does not match spec name: {expected_capture}")

    if not entry.get("object_families"):
        issues.append("object_families is empty")
    if not entry.get("resource_families"):
        issues.append("resource_families is empty")
    if not entry.get("runtime_assertions"):
        issues.append("runtime_assertions is empty")

    scene_text, script_text = read_project_texts(project)
    if not scene_text:
        scene_text = read_text_if_exists(main_scene)
    if not script_text:
        script_text = read_text_if_exists(main_script)
    combined = scene_text + "\n" + script_text

    if "PNG capture" in entry.get("runtime_assertions", []) and "save_png" not in script_text:
        issues.append("runtime assertion says PNG capture but main script does not call save_png")
    if "PackedScene" in " ".join(entry.get("resource_families", [])) and "PackedScene" not in combined:
        issues.append("resource families mention PackedScene but generated files do not declare or use PackedScene")
    if "AnimationPlayer" in " ".join(entry.get("object_families", [])) and "AnimationPlayer" not in combined:
        issues.append("object families mention AnimationPlayer but files do not")
    if "Camera2D" in " ".join(entry.get("object_families", [])) and "Camera2D" not in combined:
        issues.append("object families mention Camera2D but files do not")
    if "TileMapLayer" in " ".join(entry.get("object_families", [])) and "TileMapLayer" not in combined:
        issues.append("object families mention TileMapLayer but files do not")
    if "CanvasModulate" in " ".join(entry.get("object_families", [])) and "CanvasModulate" not in combined:
        issues.append("object families mention CanvasModulate but files do not")
    if "PointLight2D" in " ".join(entry.get("object_families", [])) and "PointLight2D" not in combined:
        issues.append("object families mention PointLight2D but files do not")
    if "LightOccluder2D" in " ".join(entry.get("object_families", [])) and "LightOccluder2D" not in combined:
        issues.append("object families mention LightOccluder2D but files do not")
    if "Polygon2D" in " ".join(entry.get("object_families", [])) and "Polygon2D" not in combined:
        issues.append("object families mention Polygon2D but files do not")
    if "Path2D" in " ".join(entry.get("object_families", [])) and "Path2D" not in combined:
        issues.append("object families mention Path2D but files do not")
    if "PathFollow2D" in " ".join(entry.get("object_families", [])) and "PathFollow2D" not in combined:
        issues.append("object families mention PathFollow2D but files do not")
    if "Line2D" in " ".join(entry.get("object_families", [])) and "Line2D" not in combined:
        issues.append("object families mention Line2D but files do not")
    if "Marker2D" in " ".join(entry.get("object_families", [])) and "Marker2D" not in combined:
        issues.append("object families mention Marker2D but files do not")
    if "RayCast2D" in " ".join(entry.get("object_families", [])) and "RayCast2D" not in combined:
        issues.append("object families mention RayCast2D but files do not")
    if "ShapeCast2D" in " ".join(entry.get("object_families", [])) and "ShapeCast2D" not in combined:
        issues.append("object families mention ShapeCast2D but files do not")
    if "StaticBody2D" in " ".join(entry.get("object_families", [])) and "StaticBody2D" not in combined:
        issues.append("object families mention StaticBody2D but files do not")
    if "CollisionShape2D" in " ".join(entry.get("object_families", [])) and "CollisionShape2D" not in combined:
        issues.append("object families mention CollisionShape2D but files do not")
    if "Area2D" in " ".join(entry.get("object_families", [])) and "Area2D" not in combined:
        issues.append("object families mention Area2D but files do not")
    if "WorldEnvironment" in " ".join(entry.get("object_families", [])) and "WorldEnvironment" not in combined:
        issues.append("object families mention WorldEnvironment but files do not")
    if "OmniLight3D" in " ".join(entry.get("object_families", [])) and "OmniLight3D" not in combined:
        issues.append("object families mention OmniLight3D but files do not")
    if "SpotLight3D" in " ".join(entry.get("object_families", [])) and "SpotLight3D" not in combined:
        issues.append("object families mention SpotLight3D but files do not")
    if "Label3D" in " ".join(entry.get("object_families", [])) and "Label3D" not in combined:
        issues.append("object families mention Label3D but files do not")
    if "ImageTexture" in " ".join(entry.get("resource_families", [])) and "ImageTexture" not in script_text:
        issues.append("resource families mention ImageTexture but script does not")
    if "OccluderPolygon2D" in " ".join(entry.get("resource_families", [])) and "OccluderPolygon2D" not in combined:
        issues.append("resource families mention OccluderPolygon2D but files do not")
    if "Curve2D" in " ".join(entry.get("resource_families", [])) and "Curve2D" not in combined:
        issues.append("resource families mention Curve2D but files do not")
    if "CircleShape2D" in " ".join(entry.get("resource_families", [])) and "CircleShape2D" not in combined:
        issues.append("resource families mention CircleShape2D but files do not")
    if "RectangleShape2D" in " ".join(entry.get("resource_families", [])) and "RectangleShape2D" not in combined:
        issues.append("resource families mention RectangleShape2D but files do not")
    if "TileSet" in " ".join(entry.get("resource_families", [])) and "TileSet" not in combined:
        issues.append("resource families mention TileSet but files do not")
    if "external .tres resource" in " ".join(entry.get("resource_families", [])) and ".tres" not in scene_text:
        issues.append("resource families mention external .tres resource but main scene does not reference one")
    if "GradientTexture2D" in " ".join(entry.get("resource_families", [])) and "GradientTexture2D" not in combined:
        issues.append("resource families mention GradientTexture2D but files do not")
    if "Gradient SubResource" in " ".join(entry.get("resource_families", [])) and "Gradient" not in combined:
        issues.append("resource families mention Gradient SubResource but files do not")
    if "TileSetScenesCollectionSource" in " ".join(entry.get("resource_families", [])) and "TileSetScenesCollectionSource" not in script_text:
        issues.append("resource families mention TileSetScenesCollectionSource but script does not")
    if "Environment" in " ".join(entry.get("resource_families", [])) and "Environment" not in combined:
        issues.append("resource families mention Environment but files do not")
    if "CylinderMesh" in " ".join(entry.get("resource_families", [])) and "CylinderMesh" not in combined:
        issues.append("resource families mention CylinderMesh but files do not")
    if "SphereMesh" in " ".join(entry.get("resource_families", [])) and "SphereMesh" not in combined:
        issues.append("resource families mention SphereMesh but files do not")

    if entry.get("name") == "composition_fantasy_camp_3d":
        expected_counts = entry.get("composition_counts", {})
        if not expected_counts:
            issues.append("composition_fantasy_camp_3d missing composition_counts metadata")
        else:
            scene_text_only = read_text_if_exists(main_scene)
            actual_counts = {
                "core_prop_instances": len(re.findall(r'^\[node name="(?:Campfire|Tent|SupplyCrate|StandingStone|TreeProxy)_[^"]+" parent="World" instance=ExtResource\("[2-6]_[^"]+"\)\]', scene_text_only, re.MULTILINE)),
                "foreground_gear_bundles": len(re.findall(r'^\[node name="GearBundle_[^"]+" parent="World" instance=ExtResource\("7_gear"\)\]', scene_text_only, re.MULTILINE)),
                "camp_banners": len(re.findall(r'^\[node name="CampBanner_[^"]+" parent="World" instance=ExtResource\("8_banner"\)\]', scene_text_only, re.MULTILINE)),
                "food_caches": len(re.findall(r'^\[node name="FoodCache_[^"]+" parent="World" instance=ExtResource\("9_food"\)\]', scene_text_only, re.MULTILINE)),
                "tool_racks": len(re.findall(r'^\[node name="ToolRack_[^"]+" parent="World" instance=ExtResource\("10_tool"\)\]', scene_text_only, re.MULTILINE)),
                "terrain_path_markers": len(re.findall(r'^\[node name="TerrainPath_[^"]+" type="MeshInstance3D" parent="World"\]', scene_text_only, re.MULTILINE)),
                "foreground_stones": len(re.findall(r'^\[node name="ForegroundStone_[^"]+" type="MeshInstance3D" parent="World"\]', scene_text_only, re.MULTILINE)),
                "world_labels": len(re.findall(r'^\[node name="[^"]+" type="Label3D" parent="Labels"\]', scene_text_only, re.MULTILINE)),
                "overlay_labels": len(re.findall(r'^\[node name="[^"]+" type="Label" parent="Overlay"\]', scene_text_only, re.MULTILINE)),
                "lights": len(re.findall(r'^\[node name="[^"]+" type="(?:DirectionalLight3D|OmniLight3D|SpotLight3D)" parent="Lights"\]', scene_text_only, re.MULTILINE)),
            }
            actual_counts["total_reusable_prop_instances"] = actual_counts["core_prop_instances"] + actual_counts["foreground_gear_bundles"] + actual_counts["camp_banners"] + actual_counts["food_caches"] + actual_counts["tool_racks"]
            for key, expected in expected_counts.items():
                actual = actual_counts.get(key)
                if actual != expected:
                    issues.append(f"composition_counts.{key} expected {expected} but generated scene has {actual}")

    return {
        "name": entry.get("name"),
        "ok": not issues,
        "issues": issues,
        "composition_counts": entry.get("composition_counts", {}) if entry.get("name") == "composition_fantasy_camp_3d" else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated Godot scene manifest entries against generated files.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--expect-fail", action="store_true", help="Treat validation failure as the expected result.")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    projects = manifest.get("projects", [])
    results = [validate_entry(entry) for entry in projects]
    report = {
        "ok": all(item["ok"] for item in results) and manifest.get("project_count") == len(projects),
        "manifest": str(args.manifest.resolve()),
        "declared_project_count": manifest.get("project_count"),
        "actual_project_count": len(projects),
        "results": results,
    }
    if args.expect_fail:
        report["expected_failure"] = True
        report["expectation_met"] = not report["ok"]
    else:
        report["expected_failure"] = False
        report["expectation_met"] = report["ok"]

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "declared_project_count": report["declared_project_count"],
        "actual_project_count": report["actual_project_count"],
        "expectation_met": report["expectation_met"],
    }, indent=2))
    return 0 if report["expectation_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
