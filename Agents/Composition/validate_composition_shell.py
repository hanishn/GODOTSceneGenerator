from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


SPEC_NAME = "composition_fantasy_camp_3d"


REQUIRED_FILES = [
    "project.godot",
    "scenes/main.tscn",
    "scripts/main.gd",
    "resources/banner_sway_library.tres",
    "scenes/props/campfire.tscn",
    "scenes/props/tent.tscn",
    "scenes/props/supply_crate.tscn",
    "scenes/props/standing_stone.tscn",
    "scenes/props/tree_proxy.tscn",
    "scenes/props/gear_bundle.tscn",
    "scenes/props/camp_banner.tscn",
    "scenes/props/food_cache.tscn",
    "scenes/props/tool_rack.tscn",
]


PROP_SCENES = {
    "campfire": {
        "path": "scenes/props/campfire.tscn",
        "root": '[node name="Campfire" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/campfire.tscn"',
        "main_instance": '[node name="Campfire_01" parent="World" instance=ExtResource("2_campfire")]',
        "main_instance_prefix": "Campfire_",
        "min_instances": 1,
        "max_instances": 1,
    },
    "tent": {
        "path": "scenes/props/tent.tscn",
        "root": '[node name="Tent" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/tent.tscn"',
        "main_instance": '[node name="Tent_01" parent="World" instance=ExtResource("3_tent")]',
        "main_instance_prefix": "Tent_",
        "min_instances": 2,
        "max_instances": 2,
    },
    "supply_crate": {
        "path": "scenes/props/supply_crate.tscn",
        "root": '[node name="SupplyCrate" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/supply_crate.tscn"',
        "main_instance": '[node name="SupplyCrate_01" parent="World" instance=ExtResource("4_supply")]',
        "main_instance_prefix": "SupplyCrate_",
        "min_instances": 5,
        "max_instances": 7,
    },
    "standing_stone": {
        "path": "scenes/props/standing_stone.tscn",
        "root": '[node name="StandingStone" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/standing_stone.tscn"',
        "main_instance": '[node name="StandingStone_01" parent="World" instance=ExtResource("5_stone")]',
        "main_instance_prefix": "StandingStone_",
        "min_instances": 4,
        "max_instances": 6,
    },
    "tree_proxy": {
        "path": "scenes/props/tree_proxy.tscn",
        "root": '[node name="TreeProxy" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/tree_proxy.tscn"',
        "main_instance": '[node name="TreeProxy_01" parent="World" instance=ExtResource("6_tree")]',
        "main_instance_prefix": "TreeProxy_",
        "min_instances": 6,
        "max_instances": 8,
    },
    "gear_bundle": {
        "path": "scenes/props/gear_bundle.tscn",
        "root": '[node name="GearBundle" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/gear_bundle.tscn"',
        "main_instance": '[node name="GearBundle_01" parent="World" instance=ExtResource("7_gear")]',
        "main_instance_prefix": "GearBundle_",
        "min_instances": 2,
        "max_instances": 2,
    },
    "camp_banner": {
        "path": "scenes/props/camp_banner.tscn",
        "root": '[node name="CampBanner" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/camp_banner.tscn"',
        "main_instance": '[node name="CampBanner_01" parent="World" instance=ExtResource("8_banner")]',
        "main_instance_prefix": "CampBanner_",
        "min_instances": 2,
        "max_instances": 2,
    },
    "food_cache": {
        "path": "scenes/props/food_cache.tscn",
        "root": '[node name="FoodCache" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/food_cache.tscn"',
        "main_instance": '[node name="FoodCache_01" parent="World" instance=ExtResource("9_food")]',
        "main_instance_prefix": "FoodCache_",
        "min_instances": 2,
        "max_instances": 2,
    },
    "tool_rack": {
        "path": "scenes/props/tool_rack.tscn",
        "root": '[node name="ToolRack" type="Node3D"]',
        "main_ext": '[ext_resource type="PackedScene" path="res://scenes/props/tool_rack.tscn"',
        "main_instance": '[node name="ToolRack_01" parent="World" instance=ExtResource("10_tool")]',
        "main_instance_prefix": "ToolRack_",
        "min_instances": 2,
        "max_instances": 2,
    },
}


REQUIRED_SCENE_TOKENS = [
    '[node name="Main" type="Node3D"]',
    '[ext_resource type="AnimationLibrary" path="res://resources/banner_sway_library.tres" id="11_banner_anim"]',
    'libraries/ = ExtResource("11_banner_anim")',
    '[node name="World" type="Node3D" parent="."]',
    '[node name="BannerAnimationPlayer" type="AnimationPlayer" parent="World"]',
    '[node name="Ground" type="MeshInstance3D" parent="World"]',
    '[node name="CampShellMarker" type="MeshInstance3D" parent="World"]',
    '[node name="TerrainPath_01" type="MeshInstance3D" parent="World"]',
    '[node name="TerrainPath_02" type="MeshInstance3D" parent="World"]',
    '[node name="TerrainPath_03" type="MeshInstance3D" parent="World"]',
    '[node name="ForegroundStone_01" type="MeshInstance3D" parent="World"]',
    '[node name="ForegroundStone_02" type="MeshInstance3D" parent="World"]',
    '[node name="ForegroundStone_03" type="MeshInstance3D" parent="World"]',
    '[node name="ForegroundStone_04" type="MeshInstance3D" parent="World"]',
    '[ext_resource type="PackedScene" path="res://scenes/props/gear_bundle.tscn" id="7_gear"]',
    '[node name="GearBundle_01" parent="World" instance=ExtResource("7_gear")]',
    '[node name="GearBundle_02" parent="World" instance=ExtResource("7_gear")]',
    '[ext_resource type="PackedScene" path="res://scenes/props/camp_banner.tscn" id="8_banner"]',
    '[node name="CampBanner_01" parent="World" instance=ExtResource("8_banner")]',
    '[node name="CampBanner_02" parent="World" instance=ExtResource("8_banner")]',
    '[ext_resource type="PackedScene" path="res://scenes/props/food_cache.tscn" id="9_food"]',
    '[node name="FoodCache_01" parent="World" instance=ExtResource("9_food")]',
    '[node name="FoodCache_02" parent="World" instance=ExtResource("9_food")]',
    '[ext_resource type="PackedScene" path="res://scenes/props/tool_rack.tscn" id="10_tool"]',
    '[node name="ToolRack_01" parent="World" instance=ExtResource("10_tool")]',
    '[node name="ToolRack_02" parent="World" instance=ExtResource("10_tool")]',
    '[node name="Campfire_01" parent="World" instance=ExtResource("2_campfire")]',
    '[node name="Tent_01" parent="World" instance=ExtResource("3_tent")]',
    '[node name="Tent_02" parent="World" instance=ExtResource("3_tent")]',
    '[node name="SupplyCrate_01" parent="World" instance=ExtResource("4_supply")]',
    '[node name="StandingStone_01" parent="World" instance=ExtResource("5_stone")]',
    '[node name="TreeProxy_01" parent="World" instance=ExtResource("6_tree")]',
    '[node name="Camera3D" type="Camera3D" parent="CameraRig"]',
    "current = true",
    '[node name="KeyMoon" type="DirectionalLight3D" parent="Lights"]',
    '[node name="RimMoon" type="DirectionalLight3D" parent="Lights"]',
    '[node name="FirePlaceholder" type="OmniLight3D" parent="Lights"]',
    '[node name="WorldEnvironment" type="WorldEnvironment" parent="."]',
    '[node name="Labels" type="Node3D" parent="."]',
    '[node name="LabelCampfire" type="Label3D" parent="Labels"]',
    '[node name="LabelTents" type="Label3D" parent="Labels"]',
    '[node name="LabelSupplies" type="Label3D" parent="Labels"]',
    '[node name="LabelStones" type="Label3D" parent="Labels"]',
    '[node name="LabelTreeLine" type="Label3D" parent="Labels"]',
    '[node name="Overlay" type="CanvasLayer" parent="."]',
    '[node name="LegendBacking" type="ColorRect" parent="Overlay"]',
    '[node name="LegendTitle" type="Label" parent="Overlay"]',
    '[node name="LegendCount" type="Label" parent="Overlay"]',
    '[node name="LegendFocus" type="Label" parent="Overlay"]',
    '[node name="LegendStatus" type="Label" parent="Overlay"]',
]


REQUIRED_SCRIPT_TOKENS = [
    'const CAPTURE_PATH := "res://captures/composition_fantasy_camp_3d.png"',
    'const CAPTURE_FIRE_LOW_PATH := "res://captures/composition_fantasy_camp_3d_fire_low.png"',
    'const CAPTURE_FIRE_HIGH_PATH := "res://captures/composition_fantasy_camp_3d_fire_high.png"',
    'const CAPTURE_BANNER_LOW_PATH := "res://captures/composition_fantasy_camp_3d_banner_low.png"',
    'const CAPTURE_BANNER_HIGH_PATH := "res://captures/composition_fantasy_camp_3d_banner_high.png"',
    'const CAPTURE_BANNER_TRANSFORMS_PATH := "res://captures/composition_fantasy_camp_3d_banner_transforms.json"',
    'assert(has_node("World"))',
    '"Campfire_01"',
    '"TreeProxy_08"',
    '"GearBundle_01"',
    'assert(foreground_gear_count >= 2)',
    '"CampBanner_01"',
    'assert(camp_banner_count >= 2)',
    '"FoodCache_01"',
    'assert(food_cache_count >= 2)',
    '"ToolRack_01"',
    'assert(tool_rack_count >= 2)',
    'assert(prop_count >= 18 and prop_count <= 25)',
    'assert(prop_counts["SupplyCrate"] >= 5 and prop_counts["SupplyCrate"] <= 7)',
    'assert(has_node("Labels"))',
    'assert(terrain_path_count >= 3)',
    'assert(foreground_stone_count >= 4)',
    'assert(label_count >= 5)',
    'assert(has_node("Overlay"))',
    'assert(has_node("Overlay/LegendBacking"))',
    'assert(overlay_label_count >= 4)',
    'assert(has_node("CameraRig/Camera3D"))',
    'assert(camera.current)',
    "light_count >= 3",
    "func _set_fire_pulse(energy: float, range: float) -> void:",
    "func _update_fire_pulse() -> void:",
    "lerp(1.35, 3.45, pulse)",
    "lerp(3.8, 5.1, pulse)",
    "func _validate_serialized_banner_animation() -> void:",
    'var animation := player.get_animation("banner_sway")',
    'player.has_animation("banner_sway")',
    'animation.track_get_path(0) == NodePath("CampBanner_01/BannerCloth:position")',
    'animation.track_get_path(1) == NodePath("CampBanner_02/BannerCloth:position")',
    "assert(_banner_animation_track_count == 6)",
    "assert(_banner_animation_key_count == 18)",
    "func _seek_banner_sway(time: float) -> void:",
    "player.seek(time, true)",
    "func _snapshot_banner_transform(label: String, time: float) -> void:",
    "func _write_banner_transform_snapshots() -> Error:",
    "capture_banner_transforms",
    '_snapshot_banner_transform("low", 0.0)',
    '_snapshot_banner_transform("high", 0.5)',
    '_snapshot_banner_transform("final", 0.5)',
    'NodePath("CampBanner_01/BannerCloth:position")',
    'NodePath("CampBanner_02/BannerCloth:position")',
    'NodePath("CampBanner_01/BannerCloth:rotation_degrees")',
    'NodePath("CampBanner_02/BannerCloth:rotation_degrees")',
    '_capture_png(CAPTURE_BANNER_LOW_PATH, "banner_low")',
    '_capture_png(CAPTURE_BANNER_HIGH_PATH, "banner_high")',
    '_capture_png(CAPTURE_FIRE_LOW_PATH, "fire_low")',
    '_capture_png(CAPTURE_FIRE_HIGH_PATH, "fire_high")',
    '_capture_png(CAPTURE_PATH, "final")',
    "GENERATED_SCENE: PASS composition_fantasy_camp_3d",
    "image.save_png(path)",
]


def issue(severity: str, code: str, message: str, path: Path | None = None) -> dict:
    return {
        "severity": severity,
        "code": code,
        "message": message,
        "path": str(path) if path else None,
    }


def validate_project(project: Path) -> dict:
    issues: list[dict] = []
    project = project.resolve()

    if project.name != SPEC_NAME:
        issues.append(issue("error", "composition-shell-unexpected-project-name", f"Expected project directory named {SPEC_NAME}.", project))

    for rel in REQUIRED_FILES:
        path = project / rel
        if not path.exists():
            issues.append(issue("error", "composition-shell-missing-required-file", f"Missing required file {rel}.", path))

    scene_path = project / "scenes" / "main.tscn"
    script_path = project / "scripts" / "main.gd"
    project_path = project / "project.godot"

    scene_text = scene_path.read_text(encoding="utf-8") if scene_path.exists() else ""
    script_text = script_path.read_text(encoding="utf-8") if script_path.exists() else ""
    project_text = project_path.read_text(encoding="utf-8") if project_path.exists() else ""
    animation_library_path = project / "resources" / "banner_sway_library.tres"
    animation_library_text = animation_library_path.read_text(encoding="utf-8") if animation_library_path.exists() else ""

    if 'run/main_scene="res://scenes/main.tscn"' not in project_text:
        issues.append(issue("error", "composition-shell-main-scene-not-configured", "project.godot must run res://scenes/main.tscn.", project_path))

    for token in REQUIRED_SCENE_TOKENS:
        if token not in scene_text:
            issues.append(issue("error", "composition-shell-missing-scene-token", f"main.tscn missing required token: {token}", scene_path))
    for forbidden_token in ['[sub_resource type="Animation" id="Animation_banner_sway"]', '[sub_resource type="AnimationLibrary" id="AnimationLibrary_banner"]', 'libraries/ = SubResource("AnimationLibrary_banner")']:
        if forbidden_token in scene_text:
            issues.append(issue("error", "composition-shell-embedded-animation-resource-regression", f"main.tscn should bind the external banner_sway_library.tres resource, not embedded animation resources: {forbidden_token}", scene_path))

    for token in ['[gd_resource type="AnimationLibrary"', '[sub_resource type="Animation" id="Animation_banner_sway"]', '&"banner_sway": SubResource("Animation_banner_sway")']:
        if token not in animation_library_text:
            issues.append(issue("error", "composition-shell-missing-animation-library-token", f"banner_sway_library.tres missing required token: {token}", animation_library_path))

    for token in REQUIRED_SCRIPT_TOKENS:
        if token not in script_text:
            issues.append(issue("error", "composition-shell-missing-script-token", f"main.gd missing required token: {token}", script_path))
    for forbidden_token in ["Animation.new()", "AnimationLibrary.new()", "add_animation_library"]:
        if forbidden_token in script_text:
            issues.append(issue("error", "composition-shell-runtime-animation-construction-regression", f"main.gd should validate serialized animation resources, not construct them at runtime: {forbidden_token}", script_path))

    light_token_count = scene_text.count("Light3D")
    if light_token_count < 3:
        issues.append(issue("error", "composition-shell-insufficient-lights", f"Expected at least 3 Light3D nodes, found {light_token_count}.", scene_path))

    instanced_prop_nodes = re.findall(r'^\[node name="([^"]+)" parent="World" instance=ExtResource\("([0-9]+_[^"]+)"\)\]', scene_text, re.MULTILINE)
    total_prop_instances = 0
    for prop_name, contract in PROP_SCENES.items():
        prop_path = project / contract["path"]
        prop_text = prop_path.read_text(encoding="utf-8") if prop_path.exists() else ""
        if contract["main_ext"] not in scene_text:
            issues.append(issue("error", "composition-prop-missing-main-ext-resource", f"main.tscn does not reference prop scene {prop_name}.", scene_path))
        if contract["main_instance"] not in scene_text:
            issues.append(issue("error", "composition-prop-missing-preview-instance", f"main.tscn does not preview-instance prop scene {prop_name}.", scene_path))
        if prop_text and contract["root"] not in prop_text:
            issues.append(issue("error", "composition-prop-invalid-root", f"{contract['path']} missing expected Node3D root token: {contract['root']}", prop_path))
        if prop_text and "ExtResource(" in prop_text:
            issues.append(issue("error", "composition-prop-unexpected-ext-resource", f"{contract['path']} should be self-contained for Sprint 1B and not depend on ExtResource.", prop_path))
        if prop_text and "MeshInstance3D" not in prop_text:
            issues.append(issue("error", "composition-prop-has-no-visible-mesh", f"{contract['path']} must contain at least one MeshInstance3D for visible proxy proof.", prop_path))
        prefix = contract["main_instance_prefix"]
        instance_count = sum(1 for node_name, _resource_id in instanced_prop_nodes if node_name.startswith(prefix))
        total_prop_instances += instance_count
        if instance_count < contract["min_instances"] or instance_count > contract["max_instances"]:
            issues.append(issue(
                "error",
                "composition-prop-instance-count-out-of-range",
                f"{prop_name} expected {contract['min_instances']}-{contract['max_instances']} instances, found {instance_count}.",
                scene_path,
            ))

    if total_prop_instances < 22 or total_prop_instances > 31:
        issues.append(issue("error", "composition-total-instance-count-out-of-range", f"Expected 22-31 prop instances, found {total_prop_instances}.", scene_path))

    terrain_path_nodes = re.findall(r'^\[node name="(TerrainPath_[^"]+)" type="MeshInstance3D" parent="World"\]', scene_text, re.MULTILINE)
    if len(terrain_path_nodes) < 3:
        issues.append(issue("error", "composition-terrain-path-insufficient-count", f"Expected at least 3 TerrainPath MeshInstance3D nodes, found {len(terrain_path_nodes)}.", scene_path))
    if 'mesh = SubResource("BoxMesh_terrain_path")' not in scene_text:
        issues.append(issue("error", "composition-terrain-path-missing-mesh", "Terrain path nodes must use BoxMesh_terrain_path.", scene_path))
    if 'surface_material_override/0 = SubResource("StandardMaterial3D_terrain_path")' not in scene_text:
        issues.append(issue("error", "composition-terrain-path-missing-material", "Terrain path nodes must use StandardMaterial3D_terrain_path.", scene_path))

    foreground_stone_nodes = re.findall(r'^\[node name="(ForegroundStone_[^"]+)" type="MeshInstance3D" parent="World"\]', scene_text, re.MULTILINE)
    if len(foreground_stone_nodes) < 4:
        issues.append(issue("error", "composition-foreground-stone-insufficient-count", f"Expected at least 4 ForegroundStone MeshInstance3D nodes, found {len(foreground_stone_nodes)}.", scene_path))
    foreground_mesh_ids = {
        mesh_id
        for mesh_id in re.findall(r'mesh = SubResource\("(BoxMesh_foreground_stone[^"]*)"\)', scene_text)
    }
    foreground_material_ids = {
        material_id
        for material_id in re.findall(r'surface_material_override/0 = SubResource\("(StandardMaterial3D_foreground_stone[^"]*)"\)', scene_text)
    }
    if "BoxMesh_foreground_stone" not in foreground_mesh_ids:
        issues.append(issue("error", "composition-foreground-stone-missing-base-mesh", "Foreground stones must include BoxMesh_foreground_stone.", scene_path))
    if len(foreground_mesh_ids) < 3:
        issues.append(issue("error", "composition-foreground-stone-insufficient-mesh-variation", f"Expected at least 3 foreground stone mesh variants, found {len(foreground_mesh_ids)}.", scene_path))
    if "StandardMaterial3D_foreground_stone" not in foreground_material_ids:
        issues.append(issue("error", "composition-foreground-stone-missing-base-material", "Foreground stones must include StandardMaterial3D_foreground_stone.", scene_path))
    if len(foreground_material_ids) < 3:
        issues.append(issue("error", "composition-foreground-stone-insufficient-material-variation", f"Expected at least 3 foreground stone material variants, found {len(foreground_material_ids)}.", scene_path))

    gear_bundle_nodes = re.findall(r'^\[node name="(GearBundle_[^"]+)" parent="World" instance=ExtResource\("7_gear"\)\]', scene_text, re.MULTILINE)
    if len(gear_bundle_nodes) < 2:
        issues.append(issue("error", "composition-foreground-gear-insufficient-count", f"Expected at least 2 GearBundle instances, found {len(gear_bundle_nodes)}.", scene_path))
    gear_path = project / "scenes" / "props" / "gear_bundle.tscn"
    gear_text = gear_path.read_text(encoding="utf-8") if gear_path.exists() else ""
    for token in ['[node name="Pack" type="MeshInstance3D" parent="."]', '[node name="Bedroll" type="MeshInstance3D" parent="."]', '[node name="RopeTie" type="MeshInstance3D" parent="."]']:
        if gear_text and token not in gear_text:
            issues.append(issue("error", "composition-foreground-gear-missing-visible-part", f"gear_bundle.tscn missing required visible part: {token}", gear_path))

    camp_banner_nodes = re.findall(r'^\[node name="(CampBanner_[^"]+)" parent="World" instance=ExtResource\("8_banner"\)\]', scene_text, re.MULTILINE)
    if len(camp_banner_nodes) < 2:
        issues.append(issue("error", "composition-camp-banner-insufficient-count", f"Expected at least 2 CampBanner instances, found {len(camp_banner_nodes)}.", scene_path))
    banner_path = project / "scenes" / "props" / "camp_banner.tscn"
    banner_text = banner_path.read_text(encoding="utf-8") if banner_path.exists() else ""
    for token in ['[node name="Pole" type="MeshInstance3D" parent="."]', '[node name="Crossbar" type="MeshInstance3D" parent="."]', '[node name="BannerCloth" type="MeshInstance3D" parent="."]']:
        if banner_text and token not in banner_text:
            issues.append(issue("error", "composition-camp-banner-missing-visible-part", f"camp_banner.tscn missing required visible part: {token}", banner_path))

    food_cache_nodes = re.findall(r'^\[node name="(FoodCache_[^"]+)" parent="World" instance=ExtResource\("9_food"\)\]', scene_text, re.MULTILINE)
    if len(food_cache_nodes) < 2:
        issues.append(issue("error", "composition-food-cache-insufficient-count", f"Expected at least 2 FoodCache instances, found {len(food_cache_nodes)}.", scene_path))
    food_path = project / "scenes" / "props" / "food_cache.tscn"
    food_text = food_path.read_text(encoding="utf-8") if food_path.exists() else ""
    for token in ['[node name="CrateBase" type="MeshInstance3D" parent="."]', '[node name="GrainSack" type="MeshInstance3D" parent="."]', '[node name="SmallBarrel" type="MeshInstance3D" parent="."]']:
        if food_text and token not in food_text:
            issues.append(issue("error", "composition-food-cache-missing-visible-part", f"food_cache.tscn missing required visible part: {token}", food_path))

    tool_rack_nodes = re.findall(r'^\[node name="(ToolRack_[^"]+)" parent="World" instance=ExtResource\("10_tool"\)\]', scene_text, re.MULTILINE)
    if len(tool_rack_nodes) < 2:
        issues.append(issue("error", "composition-tool-rack-insufficient-count", f"Expected at least 2 ToolRack instances, found {len(tool_rack_nodes)}.", scene_path))
    tool_path = project / "scenes" / "props" / "tool_rack.tscn"
    tool_text = tool_path.read_text(encoding="utf-8") if tool_path.exists() else ""
    for token in ['[node name="LeftPost" type="MeshInstance3D" parent="."]', '[node name="RightPost" type="MeshInstance3D" parent="."]', '[node name="TopRail" type="MeshInstance3D" parent="."]', '[node name="HangingToolA" type="MeshInstance3D" parent="."]', '[node name="HangingToolB" type="MeshInstance3D" parent="."]', '[node name="ToolHead" type="MeshInstance3D" parent="."]']:
        if tool_text and token not in tool_text:
            issues.append(issue("error", "composition-tool-rack-missing-visible-part", f"tool_rack.tscn missing required visible part: {token}", tool_path))

    label_nodes = re.findall(r'^\[node name="([^"]+)" type="Label3D" parent="Labels"\]', scene_text, re.MULTILINE)
    expected_label_names = {"LabelCampfire", "LabelTents", "LabelSupplies", "LabelStones", "LabelTreeLine"}
    missing_label_names = sorted(expected_label_names - set(label_nodes))
    if missing_label_names:
        issues.append(issue("error", "composition-labels-missing-required-labels", f"Missing required labels: {', '.join(missing_label_names)}.", scene_path))
    if len(label_nodes) < 5:
        issues.append(issue("error", "composition-labels-insufficient-count", f"Expected at least 5 Label3D nodes, found {len(label_nodes)}.", scene_path))
    for label_text in ["Campfire", "Tents", "Supplies", "Standing Stones", "Tree Line"]:
        if f'text = "{label_text}"' not in scene_text:
            issues.append(issue("error", "composition-labels-missing-text", f"Missing visible label text: {label_text}.", scene_path))

    overlay_labels = re.findall(r'^\[node name="([^"]+)" type="Label" parent="Overlay"\]', scene_text, re.MULTILINE)
    expected_overlay_names = {"LegendTitle", "LegendCount", "LegendFocus", "LegendStatus"}
    missing_overlay_names = sorted(expected_overlay_names - set(overlay_labels))
    if missing_overlay_names:
        issues.append(issue("error", "composition-overlay-missing-required-labels", f"Missing required overlay labels: {', '.join(missing_overlay_names)}.", scene_path))
    if len(overlay_labels) < 4:
        issues.append(issue("error", "composition-overlay-insufficient-label-count", f"Expected at least 4 overlay Label nodes, found {len(overlay_labels)}.", scene_path))
    for overlay_text in ["Fantasy Camp", "30 props | tools + food + gear | 5 labels", "Focus: readable encounter layout", "Runtime capture: verified"]:
        if f'text = "{overlay_text}"' not in scene_text:
            issues.append(issue("error", "composition-overlay-missing-text", f"Missing overlay text: {overlay_text}.", scene_path))
    if '[node name="LegendBacking" type="ColorRect" parent="Overlay"]' in scene_text and "color = Color(" not in scene_text:
        issues.append(issue("error", "composition-overlay-backing-missing-color", "LegendBacking must define a ColorRect color.", scene_path))

    return {
        "project": str(project),
        "feature_capability": "Medium-scale composition with enforced 22-31 reusable prop instances, required foreground terrain path markers, required foreground stone details, required foreground gear bundles, required camp banners, required food caches, required tool racks, required 3D labels, overlay legend, ambient fire-pulse capture contract, banner-sway capture contract, and generated AnimationPlayer banner track contract",
        "prop_instance_count": total_prop_instances,
        "terrain_path_count": len(terrain_path_nodes),
        "foreground_stone_count": len(foreground_stone_nodes),
        "foreground_stone_mesh_variant_count": len(foreground_mesh_ids),
        "foreground_stone_material_variant_count": len(foreground_material_ids),
        "foreground_gear_count": len(gear_bundle_nodes),
        "camp_banner_count": len(camp_banner_nodes),
        "food_cache_count": len(food_cache_nodes),
        "tool_rack_count": len(tool_rack_nodes),
        "label_count": len(label_nodes),
        "overlay_label_count": len(overlay_labels),
        "ok": not issues,
        "error_count": sum(1 for item in issues if item["severity"] == "error"),
        "warning_count": sum(1 for item in issues if item["severity"] == "warning"),
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate focused Godot composition shell capability.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = validate_project(args.project)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "error_count": report["error_count"], "project": report["project"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
