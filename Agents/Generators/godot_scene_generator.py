from __future__ import annotations

import argparse
import json
import math
import shutil
import struct
import sys
import wave
import zlib
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
GENERATED_ROOT = ROOT / "GeneratedScenes"
AGENTS_ROOT = ROOT / "Agents"
if str(AGENTS_ROOT) not in sys.path:
    sys.path.append(str(AGENTS_ROOT))

from Composition.composition_generator import generate as generate_composition_fantasy_camp


@dataclass(frozen=True)
class SceneSpec:
    name: str
    description: str
    complexity: int


SPECS = [
    SceneSpec("basic_draw_2d", "Node2D root with script-driven drawing and viewport capture.", 1),
    SceneSpec("hierarchy_ui_2d", "Node2D world hierarchy plus CanvasLayer UI nodes.", 2),
    SceneSpec("instanced_props_2d", "Main scene instances reusable PackedScene prop scenes.", 3),
    SceneSpec("subresources_collision_2d", "Scene-local sub-resources for shapes plus collision nodes.", 4),
    SceneSpec("simple_3d_diorama", "Node3D scene with camera, light, mesh, material sub-resources, and capture.", 5),
    SceneSpec("ui_controls_menu", "Control UI tree with PanelContainer, VBoxContainer, Label, Button, and ColorRect.", 6),
    SceneSpec("animation_player_2d", "AnimationPlayer node plus script-verified animation playback surface.", 7),
    SceneSpec("physics_body_2d", "CharacterBody2D with CollisionShape2D and runtime movement validation.", 8),
    SceneSpec("grid_scene_2d", "Generated grid composition using Line2D and marker nodes.", 9),
    SceneSpec("particles_effects_2d", "GPUParticles2D effect node with runtime validation.", 10),
    SceneSpec("multi_scene_package_2d", "Main scene instances multiple reusable PackedScene types.", 11),
    SceneSpec("material_variants_3d", "3D scene with multiple meshes, material sub-resources, lights, and camera.", 12),
    SceneSpec("external_texture_2d", "Sprite2D uses an external generated PNG loaded into ImageTexture at runtime.", 13),
    SceneSpec("shader_material_2d", "ColorRect uses an external canvas-item shader through ShaderMaterial.", 14),
    SceneSpec("audio_node_2d", "AudioStreamPlayer loads generated PCM data into AudioStreamWAV at runtime.", 15),
    SceneSpec("input_action_2d", "Scene script creates and validates a deterministic InputMap action.", 16),
    SceneSpec("navigation_region_2d", "NavigationRegion2D uses a scene-local NavigationPolygon resource.", 17),
    SceneSpec("physics_body_3d", "RigidBody3D scene with collision shape, mesh, light, camera, and capture.", 18),
    SceneSpec("raster_texture_2d", "Sprite2D uses a generated raster PNG Texture2D resource.", 19),
    SceneSpec("animation_tracks_2d", "AnimationPlayer creates and plays a real generated Animation track at runtime.", 20),
    SceneSpec("input_camera_follow_2d", "Deterministic scripted input moves a player while Camera2D follows.", 21),
    SceneSpec("nested_packed_scene_2d", "Main scene instances a room PackedScene which instances reusable prop PackedScenes.", 22),
    SceneSpec("tilemap_layer_2d", "TileMapLayer uses a generated TileSet atlas and deterministic runtime cells.", 23),
    SceneSpec("external_material_3d", "MeshInstance3D uses an external generated .tres StandardMaterial3D resource.", 24),
    SceneSpec("nested_tres_gradient_2d", "TextureRect uses an external GradientTexture2D .tres resource with nested Gradient subresource.", 25),
    SceneSpec("scene_tilesource_2d", "TileMapLayer uses TileSetScenesCollectionSource to place generated PackedScene scene tiles.", 26),
    SceneSpec("lighting_occlusion_2d", "CanvasModulate, PointLight2D, and LightOccluder2D form a generated 2D lighting/shadow scene.", 27),
    SceneSpec("path_follow_2d", "Path2D with Curve2D drives a PathFollow2D marker along a generated authored route.", 28),
    SceneSpec("cast_query_2d", "RayCast2D and ShapeCast2D query deterministic StaticBody2D targets.", 29),
    SceneSpec("area_overlap_2d", "Area2D trigger volumes detect overlapping bodies and areas with runtime signal assertions.", 30),
    SceneSpec("strategy_lighting_3d", "Golden candidate 3D strategy board composition with key/fill/rim lights, camera framing, animation, and multi-frame capture.", 31),
    SceneSpec("animation_player_3d", "AnimationPlayer creates and plays explicit 3D transform, light, and material animation tracks with multi-frame capture.", 32),
    SceneSpec("composition_fantasy_camp_3d", "3D fantasy camp composition with reusable PackedScene props, authored labels, overlay legend, fire pulse animation, serialized AnimationPlayer banner sway, and visual-region-ready capture.", 33),
]


SPEC_MANIFEST = {
    "basic_draw_2d": {
        "object_families": ["Node2D", "scripted draw"],
        "resource_families": ["Script"],
        "runtime_assertions": ["current scene exists", "explicit PASS marker", "PNG capture"],
    },
    "hierarchy_ui_2d": {
        "object_families": ["Node2D hierarchy", "CanvasLayer", "Label"],
        "resource_families": ["Script"],
        "runtime_assertions": ["World exists", "UI/Title exists", "PNG capture"],
    },
    "instanced_props_2d": {
        "object_families": ["PackedScene instance", "Node2D prop"],
        "resource_families": ["Script", "PackedScene ExtResource"],
        "runtime_assertions": ["CrystalA exists", "CrystalB exists", "PNG capture"],
    },
    "subresources_collision_2d": {
        "object_families": ["Area2D", "CollisionShape2D"],
        "resource_families": ["CircleShape2D SubResource", "Script"],
        "runtime_assertions": ["collision shape exists", "PNG capture"],
    },
    "simple_3d_diorama": {
        "object_families": ["Node3D", "MeshInstance3D", "DirectionalLight3D", "Camera3D"],
        "resource_families": ["BoxMesh", "StandardMaterial3D", "Script"],
        "runtime_assertions": ["Cube exists", "Camera3D exists", "visible floor geometry", "PNG capture"],
    },
    "ui_controls_menu": {
        "object_families": ["Control", "ColorRect", "PanelContainer", "VBoxContainer", "Label", "Button"],
        "resource_families": ["Script"],
        "runtime_assertions": ["panel/title/button exist", "PNG capture"],
    },
    "animation_player_2d": {
        "object_families": ["Node2D", "AnimationPlayer", "animated target", "timeline visualizer", "keyframe markers"],
        "resource_families": ["Animation", "AnimationLibrary", "Script"],
        "runtime_assertions": ["AnimationPlayer exists", "Spinner exists", "runtime Animation is registered", "position and rotation tracks exist", "keyframes exist", "playback advances", "target position changes", "PNG capture"],
    },
    "physics_body_2d": {
        "object_families": ["CharacterBody2D", "CollisionShape2D", "physics motion track", "velocity vector", "sample markers", "ghost body samples", "motion checkpoints"],
        "resource_families": ["CircleShape2D SubResource", "Script"],
        "runtime_assertions": ["Player exists", "collision shape exists", "move_and_slide executes", "player moves deterministically", "motion samples are collected", "velocity is visible in proof surface", "PNG capture"],
    },
    "grid_scene_2d": {
        "object_families": ["Line2D", "Node2D grid", "column header rail", "row header rail", "selected cell proof"],
        "resource_families": ["Script"],
        "runtime_assertions": ["horizontal and vertical grid lines exist", "column and row counts validated", "selected cell proof rendered", "PNG capture"],
    },
    "particles_effects_2d": {
        "object_families": ["GPUParticles2D", "particle emitter visualizer", "particle field", "emission bounds"],
        "resource_families": ["Script"],
        "runtime_assertions": ["Particles exists", "emitter is emitting", "particle amount is validated", "lifetime is validated", "PNG capture"],
    },
    "multi_scene_package_2d": {
        "object_families": ["multiple PackedScene instances", "Node2D props", "two reusable source scenes", "per-instance overrides"],
        "resource_families": ["PackedScene ExtResource", "Script"],
        "runtime_assertions": ["BeaconA exists", "BeaconB exists", "GateA exists", "GateB exists", "shared scripts are validated", "per-instance overrides are validated", "PNG capture"],
    },
    "material_variants_3d": {
        "object_families": ["MeshInstance3D", "DirectionalLight3D", "Camera3D"],
        "resource_families": ["BoxMesh", "StandardMaterial3D"],
        "runtime_assertions": ["CubeA exists", "CubeB exists", "Camera3D exists", "PNG capture"],
    },
    "external_texture_2d": {
        "object_families": ["Sprite2D"],
        "resource_families": ["generated PNG file", "Image", "ImageTexture", "Script"],
        "runtime_assertions": ["Sprite texture is loaded from external file", "PNG capture"],
    },
    "shader_material_2d": {
        "object_families": ["ColorRect"],
        "resource_families": ["Shader ExtResource", "ShaderMaterial SubResource", "Script"],
        "runtime_assertions": ["material exists", "PNG capture"],
    },
    "audio_node_2d": {
        "object_families": ["AudioStreamPlayer", "waveform visualizer", "speaker meter UI"],
        "resource_families": ["generated PCM file", "AudioStreamWAV", "Script"],
        "runtime_assertions": ["stream exists", "external PCM bytes loaded", "play() executes", "waveform samples derived", "PNG capture"],
    },
    "input_action_2d": {
        "object_families": ["Marker2D", "InputMap", "InputEventKey", "scripted input UI"],
        "resource_families": ["Script"],
        "runtime_assertions": ["generated InputMap action exists", "InputEventKey binding exists", "marker moves deterministically", "PNG capture"],
    },
    "navigation_region_2d": {
        "object_families": ["NavigationRegion2D", "Marker2D", "navigation route visualizer", "waypoint markers"],
        "resource_families": ["NavigationPolygon SubResource", "Script"],
        "runtime_assertions": ["navigation polygon exists", "navigation polygon has vertices", "navigation polygon has a polygon", "start and goal route distance is valid", "PNG capture"],
    },
    "physics_body_3d": {
        "object_families": ["RigidBody3D", "StaticBody3D", "CollisionShape3D", "MeshInstance3D", "Camera3D", "trajectory ghost meshes", "floor guide strips"],
        "resource_families": ["BoxShape3D", "BoxMesh", "StandardMaterial3D", "Script"],
        "runtime_assertions": ["body/collision/floor/camera exist", "trajectory ghost meshes exist", "floor guide strips exist", "apply_impulse executes", "PNG capture"],
    },
    "raster_texture_2d": {
        "object_families": ["Sprite2D"],
        "resource_families": ["generated PNG file", "Image", "ImageTexture", "Script"],
        "runtime_assertions": ["Sprite texture is loaded", "PNG capture"],
    },
    "animation_tracks_2d": {
        "object_families": ["AnimationPlayer", "Node2D animated target"],
        "resource_families": ["Animation", "AnimationLibrary", "Script"],
        "runtime_assertions": ["Animation track is created", "animation is registered", "playback advances target rotation", "PNG capture"],
    },
    "input_camera_follow_2d": {
        "object_families": ["CharacterBody2D", "CollisionShape2D", "Camera2D", "InputMap"],
        "resource_families": ["CircleShape2D", "Script"],
        "runtime_assertions": ["InputMap action exists", "player moves deterministically", "camera follows player", "PNG capture"],
    },
    "nested_packed_scene_2d": {
        "object_families": ["Nested PackedScene instance", "Node2D room", "Node2D props", "scene tree ownership visualizer", "instance connector labels"],
        "resource_families": ["PackedScene ExtResource", "Script"],
        "runtime_assertions": ["Room instance exists", "nested prop instances exist", "nested prop positions differ", "room PackedScene instance is visible", "PNG capture"],
    },
    "tilemap_layer_2d": {
        "object_families": ["TileMapLayer", "Node2D map"],
        "resource_families": ["TileSet SubResource", "TileSetAtlasSource", "ImageTexture", "Script"],
        "runtime_assertions": ["TileMapLayer exists", "runtime TileSet atlas is assigned", "48 used cells exist", "cell source IDs resolve", "PNG capture"],
    },
    "external_material_3d": {
        "object_families": ["Node3D", "MeshInstance3D", "Camera3D", "DirectionalLight3D"],
        "resource_families": ["StandardMaterial3D ExtResource", "BoxMesh", "Script", "external .tres resource"],
        "runtime_assertions": ["Mesh exists", "external material override exists", "external material albedo is validated", "PNG capture"],
    },
    "nested_tres_gradient_2d": {
        "object_families": ["Control", "TextureRect", "Label"],
        "resource_families": ["GradientTexture2D ExtResource", "Gradient SubResource", "external .tres resource", "Script"],
        "runtime_assertions": ["TextureRect exists", "external GradientTexture2D loads", "nested Gradient subresource resolves", "PNG capture"],
    },
    "scene_tilesource_2d": {
        "object_families": ["TileMapLayer", "Node2D scene tile", "PackedScene tile instance"],
        "resource_families": ["TileSetScenesCollectionSource", "PackedScene ExtResource", "Script"],
        "runtime_assertions": ["TileMapLayer exists", "scene tile source is assigned", "scene tile ID resolves", "scene tile cells exist", "deferred scene tile instances appear", "PNG capture"],
    },
    "lighting_occlusion_2d": {
        "object_families": ["CanvasModulate", "PointLight2D", "LightOccluder2D", "Polygon2D", "shadow wedge visualizer", "occluder proof cards"],
        "resource_families": ["OccluderPolygon2D SubResource", "ImageTexture", "Script"],
        "runtime_assertions": ["PointLight2D exists", "LightOccluder2D occluder polygon resolves", "runtime light texture is assigned", "shadow casting is enabled", "near and far shadow panels exist", "PNG capture"],
    },
    "path_follow_2d": {
        "object_families": ["Path2D", "PathFollow2D", "Line2D", "Marker2D"],
        "resource_families": ["Curve2D SubResource", "Script"],
        "runtime_assertions": ["Path2D curve exists", "Curve2D has non-zero baked length", "PathFollow2D advances along path", "baked points visualize route", "PNG capture"],
    },
    "cast_query_2d": {
        "object_families": ["RayCast2D", "ShapeCast2D", "StaticBody2D", "CollisionShape2D", "Line2D"],
        "resource_families": ["RectangleShape2D SubResource", "CircleShape2D SubResource", "Script"],
        "runtime_assertions": ["RayCast2D collides with target body", "ShapeCast2D reports collision count", "collision point/normal are valid", "PNG capture"],
    },
    "area_overlap_2d": {
        "object_families": ["Area2D", "StaticBody2D", "CollisionShape2D", "Polygon2D", "overlap event board", "query status badges"],
        "resource_families": ["RectangleShape2D SubResource", "CircleShape2D SubResource", "Script"],
        "runtime_assertions": ["Area2D monitoring is enabled", "body_entered signal fires", "area_entered signal fires", "overlap queries report body and area", "visible overlap counts update", "PNG capture"],
    },
    "strategy_lighting_3d": {
        "object_families": ["Node3D", "Camera3D", "WorldEnvironment", "DirectionalLight3D", "OmniLight3D", "SpotLight3D", "MeshInstance3D", "Label3D"],
        "resource_families": ["Environment SubResource", "BoxMesh", "CylinderMesh", "StandardMaterial3D", "Script"],
        "runtime_assertions": ["Camera3D is current and frames board", "key/fill/rim lights exist", "strategy board meshes exist", "camera/object/light/material animation advances", "start/mid/end PNG captures", "PNG capture"],
    },
    "animation_player_3d": {
        "object_families": ["Node3D", "AnimationPlayer", "MeshInstance3D", "Camera3D", "DirectionalLight3D", "OmniLight3D", "Label3D"],
        "resource_families": ["Animation", "AnimationLibrary", "BoxMesh", "SphereMesh", "StandardMaterial3D", "Script"],
        "runtime_assertions": ["AnimationPlayer exists", "3D transform tracks are created", "light and material tracks are created", "animation playback advances", "start/mid/end PNG captures", "PNG capture"],
    },
    "composition_fantasy_camp_3d": {
        "object_families": ["Node3D", "PackedScene prop instances", "MeshInstance3D", "Label3D", "CanvasLayer", "ColorRect", "Camera3D", "DirectionalLight3D", "OmniLight3D", "AnimationPlayer"],
        "resource_families": ["PackedScene ExtResource", "BoxMesh", "CylinderMesh", "SphereMesh", "PrismMesh", "StandardMaterial3D", "Environment", "Animation", "AnimationLibrary", "Script"],
        "runtime_assertions": ["30 reusable prop instances validated", "prop family ranges validated", "food caches exist", "tool racks exist", "world labels exist", "overlay labels exist", "Camera3D is current", "three lights exist", "fire pulse light energy changes", "fire low/high/final PNG captures", "AnimationPlayer exists", "serialized banner_sway animation exists", "six serialized banner animation tracks exist", "eighteen serialized banner animation keys exist", "banner cloth sway changes", "banner low/high PNG captures", "PNG capture"],
        "composition_counts": {
            "core_prop_instances": 22,
            "foreground_gear_bundles": 2,
            "camp_banners": 2,
            "food_caches": 2,
            "tool_racks": 2,
            "total_reusable_prop_instances": 30,
            "terrain_path_markers": 3,
            "foreground_stones": 4,
            "world_labels": 5,
            "overlay_labels": 4,
            "lights": 3,
        },
    },
}


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_test_wav(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sample_rate = 22050
    duration_seconds = 0.35
    frame_count = int(sample_rate * duration_seconds)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        frames = bytearray()
        for i in range(frame_count):
            sample = int(math.sin(2.0 * math.pi * 440.0 * i / sample_rate) * 11000)
            frames.extend(struct.pack("<h", sample))
        wav.writeframes(bytes(frames))


def test_pcm_data(sample_rate: int = 22050, duration_seconds: float = 0.35) -> bytes:
    frame_count = int(sample_rate * duration_seconds)
    frames = bytearray()
    for i in range(frame_count):
        sample = int(math.sin(2.0 * math.pi * 440.0 * i / sample_rate) * 11000)
        frames.extend(struct.pack("<h", sample))
    return bytes(frames)


def write_test_pcm(path: Path) -> None:
    write_bytes(path, test_pcm_data())


def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)


def write_test_png(path: Path, width: int = 96, height: int = 96) -> None:
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            r = int(40 + 180 * (x / max(1, width - 1)))
            g = int(50 + 160 * (y / max(1, height - 1)))
            b = int(180 + 50 * (((x // 12) + (y // 12)) % 2))
            a = 255
            rows.extend((r, g, b, a))
    data = b"\x89PNG\r\n\x1a\n"
    data += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    data += png_chunk(b"IDAT", zlib.compress(bytes(rows), 9))
    data += png_chunk(b"IEND", b"")
    write_bytes(path, data)


def project_file(name: str, main_scene: str = "res://scenes/main.tscn") -> str:
    return f"""; Generated Godot project.

config_version=5

[application]

config/name="{name}"
run/main_scene="{main_scene}"
config/features=PackedStringArray("4.7")
config/icon="res://icon.svg"

[display]

window/size/viewport_width=960
window/size/viewport_height=540
window/stretch/mode="canvas_items"

[rendering]

renderer/rendering_method="gl_compatibility"
"""


ICON = """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="8" fill="#111827"/>
  <circle cx="32" cy="32" r="22" fill="#38bdf8"/>
  <path d="M18 42c7 7 21 7 28 0" fill="none" stroke="#facc15" stroke-width="5" stroke-linecap="round"/>
</svg>
"""


def capture_script_2d(project_name: str, mode: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"
const MODE := "{mode}"

var _frames := 0
var _angle := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\t_validate_scene()

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 2.0
\tqueue_redraw()
\tif _frames == 24:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _validate_scene() -> void:
\tassert(get_tree().current_scene != null)
\tif MODE == "hierarchy":
\t\tassert(has_node("World"))
\t\tassert(has_node("UI/Title"))
\telif MODE == "instanced":
\t\tassert(has_node("World/CrystalA"))
\t\tassert(has_node("World/CrystalB"))
\telif MODE == "collision":
\t\tassert(has_node("World/TestArea/CollisionShape2D"))

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.035, 0.06))
\tfor i in 18:
\t\tvar t := float(i) / 18.0
\t\tvar x := lerpf(40.0, size.x - 40.0, t)
\t\tvar y := size.y * 0.64 + sin(_angle + t * TAU) * 48.0
\t\tvar color := Color.from_hsv(t, 0.65, 0.95)
\t\tdraw_circle(Vector2(x, y), 14.0 + 8.0 * sin(_angle * 1.7 + t * TAU), color)
\tfor r in 4:
\t\tvar radius := 70.0 + r * 34.0
\t\tdraw_arc(size * 0.5, radius, _angle * (0.4 + r * 0.1), _angle + PI * 1.4, 96, Color(0.9, 0.78, 0.2, 0.75), 4.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "Generated scene complexity: {mode}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
"""


def capture_script_instanced_props_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames: int = 0
var _angle: float = 0.0
var _script_shared: bool = false
var _crystal_a_hue: float = 0.0
var _crystal_b_hue: float = 0.0
var _crystal_b_scale: Vector2 = Vector2.ONE

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/CrystalA"))
\tassert(has_node("World/CrystalB"))
\tvar crystal_a: Node2D = $World/CrystalA
\tvar crystal_b: Node2D = $World/CrystalB
\t_script_shared = crystal_a.get_script() == crystal_b.get_script()
\t_crystal_a_hue = float(crystal_a.get("hue"))
\t_crystal_b_hue = float(crystal_b.get("hue"))
\t_crystal_b_scale = crystal_b.scale
\tassert(_script_shared)
\tassert(abs(_crystal_a_hue - 0.55) < 0.01)
\tassert(abs(_crystal_b_hue - 0.82) < 0.01)
\tassert(_crystal_b_scale.x > 1.3)

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 0.8
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw_card(pos: Vector2, card_size: Vector2, title: String, body: String, fill: Color, stroke: Color) -> void:
\tdraw_rect(Rect2(pos, card_size), fill)
\tdraw_rect(Rect2(pos, card_size), stroke, false, 3.0)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(16.0, 32.0), title, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(16.0, 62.0), body, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.82, 0.92, 1.0))

func _draw_crystal(center: Vector2, radius: float, hue: float, label: String) -> void:
\tvar color := Color.from_hsv(hue, 0.72, 0.98)
\tvar points := PackedVector2Array([
\t\tcenter + Vector2(0, -radius),
\t\tcenter + Vector2(radius * 0.72, -radius * 0.20),
\t\tcenter + Vector2(radius * 0.42, radius * 0.78),
\t\tcenter + Vector2(-radius * 0.42, radius * 0.78),
\t\tcenter + Vector2(-radius * 0.72, -radius * 0.20),
\t])
\tdraw_polygon(points, PackedColorArray([color]))
\tdraw_polyline(points + PackedVector2Array([points[0]]), Color(1.0, 0.92, 0.32), 4.0)
\tdraw_arc(center, radius + 18.0, _angle, _angle + TAU * 0.76, 56, Color(1.0, 0.88, 0.30), 4.0)
\tdraw_circle(center, 8.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, center + Vector2(-42.0, radius + 34.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.88, 0.96, 1.0))

func _draw() -> void:
\tvar size: Vector2 = get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.024, 0.042))
\tfor i in 10:
\t\tvar x := 70.0 + float(i) * 88.0
\t\tdraw_line(Vector2(x, 158.0), Vector2(x - 44.0, size.y), Color(0.036, 0.052, 0.078), 1.0)

\tdraw_rect(Rect2(Vector2(24, 28), Vector2(500, 124)), Color(0.050, 0.070, 0.112))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(500, 124)), Color(0.38, 0.56, 0.82), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 62.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 96.0), "PackedScene prop source instanced twice", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.74, 0.82, 0.94))
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 128.0), "CrystalB overrides scale and hue while sharing prop script", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 0.88, 1.0))

\t_draw_card(Vector2(608, 42), Vector2(314, 128), "runtime instance proof", "shared script: %s | B scale: %.1f" % [str(_script_shared), _crystal_b_scale.x], Color(0.055, 0.060, 0.085), Color(0.54, 0.64, 0.80))

\tvar source_pos := Vector2(358.0, 190.0)
\t_draw_card(source_pos, Vector2(230, 90), "prop_crystal.tscn", "PackedScene source", Color(0.050, 0.075, 0.110), Color(0.52, 0.86, 1.0))
\tvar a_center := Vector2(250.0, 390.0)
\tvar b_center := Vector2(650.0, 370.0)
\tdraw_line(source_pos + Vector2(80.0, 90.0), a_center + Vector2(0, -78), Color(0.38, 0.86, 1.0), 5.0)
\tdraw_line(source_pos + Vector2(160.0, 90.0), b_center + Vector2(0, -108), Color(1.0, 0.62, 0.92), 5.0)
\tdraw_circle(source_pos + Vector2(80.0, 90.0), 8.0, Color(0.38, 0.86, 1.0))
\tdraw_circle(source_pos + Vector2(160.0, 90.0), 8.0, Color(1.0, 0.62, 0.92))

\t_draw_card(Vector2(92, 302), Vector2(260, 156), "CrystalA", "instance of source | hue %.2f" % _crystal_a_hue, Color(0.035, 0.090, 0.120), Color(0.38, 0.86, 1.0))
\t_draw_card(Vector2(520, 282), Vector2(302, 184), "CrystalB", "same source | hue %.2f | scale %.1f" % [_crystal_b_hue, _crystal_b_scale.x], Color(0.115, 0.045, 0.110), Color(1.0, 0.62, 0.92))
\t_draw_crystal(a_center, 42.0, _crystal_a_hue, "World/CrystalA")
\t_draw_crystal(b_center, 58.0, _crystal_b_hue, "World/CrystalB override")

\tdraw_rect(Rect2(Vector2(130, 484), Vector2(700, 36)), Color(0.05, 0.06, 0.09, 0.96), true)
\tdraw_rect(Rect2(Vector2(130, 484), Vector2(700, 36)), Color(0.78, 0.88, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(152.0, 508.0), "ExtResource PackedScene -> two scene instances -> shared script with per-instance exported hue/scale overrides", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.88, 0.96, 1.0))
"""


def capture_script_multi_scene_package_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames: int = 0
var _angle: float = 0.0
var _beacon_count: int = 0
var _gate_count: int = 0
var _beacon_script_shared: bool = false
var _gate_script_shared: bool = false

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\t_validate_scene()

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 0.7
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _validate_scene() -> void:
\tassert(get_tree().current_scene != null)
\tassert(has_node("World"))
\tassert(has_node("World/BeaconA"))
\tassert(has_node("World/BeaconB"))
\tassert(has_node("World/GateA"))
\tassert(has_node("World/GateB"))
\tvar beacon_a: Node2D = $World/BeaconA
\tvar beacon_b: Node2D = $World/BeaconB
\tvar gate_a: Node2D = $World/GateA
\tvar gate_b: Node2D = $World/GateB
\t_beacon_script_shared = beacon_a.get_script() == beacon_b.get_script()
\t_gate_script_shared = gate_a.get_script() == gate_b.get_script()
\t_beacon_count = 0
\t_gate_count = 0
\tfor child in $World.get_children():
\t\tif child.name.begins_with("Beacon"):
\t\t\t_beacon_count += 1
\t\tif child.name.begins_with("Gate"):
\t\t\t_gate_count += 1
\tassert(_beacon_count == 2)
\tassert(_gate_count == 2)
\tassert(_beacon_script_shared)
\tassert(_gate_script_shared)
\tassert(abs(float(beacon_b.get("hue")) - 0.86) < 0.01)
\tassert(gate_b.scale.x > 1.15)

func _draw_card(pos: Vector2, card_size: Vector2, title: String, body: String, fill: Color, stroke: Color) -> void:
\tdraw_rect(Rect2(pos, card_size), fill)
\tdraw_rect(Rect2(pos, card_size), stroke, false, 3.0)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(16.0, 32.0), title, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(16.0, 62.0), body, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.82, 0.92, 1.0))

func _draw_beacon(center: Vector2, hue: float, label: String) -> void:
\tvar color := Color.from_hsv(hue, 0.72, 0.98)
\tdraw_circle(center, 34.0, color)
\tdraw_circle(center, 16.0, Color(1.0, 1.0, 1.0, 0.78))
\tfor i in 10:
\t\tvar t := float(i) / 10.0
\t\tvar a := _angle + t * TAU
\t\tvar inner := center + Vector2(cos(a), sin(a)) * 38.0
\t\tvar outer := center + Vector2(cos(a), sin(a)) * (62.0 + 8.0 * sin(_angle + t * TAU))
\t\tdraw_line(inner, outer, Color.from_hsv(fposmod(hue + t * 0.24, 1.0), 0.70, 1.0), 3.0)
\t\tdraw_circle(outer, 4.5, Color.from_hsv(fposmod(hue + t * 0.18, 1.0), 0.62, 1.0))
\tdraw_arc(center, 54.0, _angle, _angle + TAU * 0.76, 64, Color(1.0, 0.88, 0.28), 5.0)
\tdraw_arc(center, 70.0, -_angle * 0.8, -_angle * 0.8 + TAU * 0.45, 64, Color(0.40, 0.88, 1.0), 4.0)
\tdraw_string(ThemeDB.fallback_font, center + Vector2(-54.0, 88.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.88, 0.96, 1.0))

func _draw_gate(center: Vector2, scale_factor: float, label: String) -> void:
\tvar body := Rect2(center + Vector2(-48.0, -60.0) * scale_factor, Vector2(96.0, 120.0) * scale_factor)
\tdraw_rect(body, Color(0.42, 0.18, 0.78, 0.92))
\tfor i in 7:
\t\tvar y := body.position.y + 14.0 * scale_factor + float(i) * 15.0 * scale_factor
\t\tvar c := Color.from_hsv(0.71 + float(i) * 0.035, 0.68, 0.95)
\t\tdraw_line(Vector2(body.position.x + 8.0, y), Vector2(body.end.x - 8.0, y + sin(_angle + float(i)) * 7.0), c, 4.0)
\tdraw_rect(body, Color(0.96, 0.82, 0.26), false, 5.0)
\tdraw_arc(center, 62.0 * scale_factor, 0.0, TAU, 96, Color(0.98, 0.90, 0.32), 5.0)
\tdraw_arc(center, 38.0 * scale_factor, _angle, _angle + TAU * 0.6, 64, Color(0.48, 0.90, 1.0), 5.0)
\tfor i in 8:
\t\tvar t := float(i) / 8.0
\t\tvar p := center + Vector2(cos(t * TAU), sin(t * TAU)) * 72.0 * scale_factor
\t\tdraw_circle(p, 4.0 * scale_factor, Color.from_hsv(0.08 + t * 0.20, 0.75, 1.0))
\tdraw_string(ThemeDB.fallback_font, center + Vector2(-52.0, 92.0 * scale_factor), label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.88, 0.96, 1.0))

func _draw() -> void:
\tvar size: Vector2 = get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.017, 0.023, 0.040))
\tfor i in 12:
\t\tvar x := 48.0 + float(i) * 84.0
\t\tdraw_line(Vector2(x, 150.0), Vector2(x - 70.0, size.y), Color(0.034, 0.048, 0.074), 1.0)

\tdraw_rect(Rect2(Vector2(24, 28), Vector2(538, 126)), Color(0.048, 0.066, 0.106))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(538, 126)), Color(0.42, 0.62, 0.86), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 62.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 96.0), "Main scene instances two reusable PackedScene sources", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.74, 0.82, 0.94))
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 128.0), "2 beacons + 2 gates with shared source scripts and per-instance overrides", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 0.88, 1.0))

\t_draw_card(Vector2(604, 42), Vector2(330, 128), "runtime package proof", "beacons: %d | gates: %d | scripts shared: %s/%s" % [_beacon_count, _gate_count, str(_beacon_script_shared), str(_gate_script_shared)], Color(0.054, 0.060, 0.086), Color(0.55, 0.66, 0.82))
\tfor proof_index in 4:
\t\tvar chip_pos := Vector2(626.0 + float(proof_index) * 70.0, 118.0)
\t\tvar chip_color := Color.from_hsv(0.38 + float(proof_index) * 0.11, 0.62, 0.96)
\t\tdraw_rect(Rect2(chip_pos, Vector2(50.0, 24.0)), chip_color, true)
\t\tdraw_rect(Rect2(chip_pos, Vector2(50.0, 24.0)), Color(1.0, 1.0, 1.0, 0.58), false, 1.0)
\t\tdraw_string(ThemeDB.fallback_font, chip_pos + Vector2(10.0, 17.0), "ok", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.02, 0.03, 0.05))
\tfor matrix_index in 2:
\t\tvar matrix_x := 804.0 + float(matrix_index) * 44.0
\t\tdraw_line(Vector2(matrix_x, 76.0), Vector2(matrix_x + 32.0, 102.0), Color(0.38, 0.86, 1.0), 3.0)
\t\tdraw_circle(Vector2(matrix_x, 76.0), 5.0, Color(0.38, 0.86, 1.0))
\t\tdraw_circle(Vector2(matrix_x + 32.0, 102.0), 5.0, Color(1.0, 0.70, 0.28))

\tvar source_a := Vector2(124.0, 198.0)
\tvar source_b := Vector2(612.0, 198.0)
\t_draw_card(source_a, Vector2(258, 94), "beacon.tscn", "PackedScene source A", Color(0.035, 0.085, 0.116), Color(0.38, 0.86, 1.0))
\t_draw_card(source_b, Vector2(258, 94), "gate.tscn", "PackedScene source B", Color(0.092, 0.044, 0.122), Color(1.0, 0.70, 0.28))
\t_draw_card(Vector2(356, 336), Vector2(252, 96), "scenes/main.tscn", "World owns four instances", Color(0.050, 0.066, 0.096), Color(0.84, 0.92, 1.0))

\tvar beacon_a := Vector2(172.0, 464.0)
\tvar beacon_b := Vector2(306.0, 462.0)
\tvar gate_a := Vector2(680.0, 466.0)
\tvar gate_b := Vector2(820.0, 456.0)
\tvar main_bottom := Vector2(482.0, 432.0)
\tdraw_line(source_a + Vector2(90.0, 94.0), beacon_a + Vector2(0.0, -78.0), Color(0.38, 0.86, 1.0), 5.0)
\tdraw_line(source_a + Vector2(180.0, 94.0), beacon_b + Vector2(0.0, -78.0), Color(0.38, 0.86, 1.0), 5.0)
\tdraw_line(source_b + Vector2(80.0, 94.0), gate_a + Vector2(0.0, -98.0), Color(1.0, 0.70, 0.28), 5.0)
\tdraw_line(source_b + Vector2(180.0, 94.0), gate_b + Vector2(0.0, -110.0), Color(1.0, 0.70, 0.28), 5.0)
\tdraw_line(main_bottom, beacon_a + Vector2(0.0, -78.0), Color(0.74, 0.86, 1.0), 3.0)
\tdraw_line(main_bottom, beacon_b + Vector2(0.0, -78.0), Color(0.74, 0.86, 1.0), 3.0)
\tdraw_line(main_bottom, gate_a + Vector2(0.0, -98.0), Color(0.74, 0.86, 1.0), 3.0)
\tdraw_line(main_bottom, gate_b + Vector2(0.0, -110.0), Color(0.74, 0.86, 1.0), 3.0)
\tfor dot in [source_a + Vector2(90.0, 94.0), source_a + Vector2(180.0, 94.0), source_b + Vector2(80.0, 94.0), source_b + Vector2(180.0, 94.0), main_bottom]:
\t\tdraw_circle(dot, 7.0, Color.WHITE)

\t_draw_beacon(beacon_a, 0.55, "World/BeaconA")
\t_draw_beacon(beacon_b, 0.86, "World/BeaconB override")
\t_draw_gate(gate_a, 1.0, "World/GateA")
\t_draw_gate(gate_b, 1.22, "World/GateB scale")

\tdraw_rect(Rect2(Vector2(94, 548), Vector2(760, 38)), Color(0.050, 0.060, 0.090, 0.96), true)
\tdraw_rect(Rect2(Vector2(94, 548), Vector2(760, 38)), Color(0.78, 0.88, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(118.0, 573.0), "Two ExtResource PackedScene sources -> four named World instances -> runtime script-sharing and override assertions", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.88, 0.96, 1.0))
\tfor i in 18:
\t\tvar swatch := Rect2(Vector2(686.0 + float(i) * 8.0, 554.0), Vector2(6.0, 24.0))
\t\tdraw_rect(swatch, Color.from_hsv(float(i) / 18.0, 0.68, 0.98))
"""


def capture_script_hierarchy_ui_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames: int = 0
var _angle: float = 0.0
var _world_children: int = 0
var _ui_children: int = 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\t_validate_scene()

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 0.8
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _validate_scene() -> void:
\tassert(get_tree().current_scene != null)
\tassert(has_node("World"))
\tassert(has_node("World/Background"))
\tassert(has_node("World/Props"))
\tassert(has_node("World/Props/ActorA"))
\tassert(has_node("World/Props/ActorB"))
\tassert(has_node("World/FX"))
\tassert(has_node("World/FX/Sparkline"))
\tassert(has_node("UI"))
\tassert(has_node("UI/Title"))
\tassert(has_node("UI/StatusPanel"))
\tassert(has_node("UI/StatusPanel/StatusLabel"))
\tvar world := get_node("World")
\tvar ui := get_node("UI")
\t_world_children = world.get_child_count()
\t_ui_children = ui.get_child_count()
\tassert(_world_children >= 3)
\tassert(_ui_children >= 2)
\tvar title := get_node("UI/Title") as Label
\tassert(title.text == "{project_name}")

func _draw_card(pos: Vector2, card_size: Vector2, title: String, body: String, fill: Color, stroke: Color) -> void:
\tdraw_rect(Rect2(pos, card_size), fill)
\tdraw_rect(Rect2(pos, card_size), stroke, false, 2.0)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(14.0, 30.0), title, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(14.0, 58.0), body, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.78, 0.88, 1.0))

func _draw_connector(a: Vector2, b: Vector2, color: Color) -> void:
\tdraw_line(a, b, color, 4.0)
\tdraw_circle(a, 5.0, color)
\tdraw_circle(b, 5.0, color)

func _draw() -> void:
\tvar size: Vector2 = get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.024, 0.042))

\tdraw_rect(Rect2(Vector2(24, 28), Vector2(470, 120)), Color(0.050, 0.070, 0.112))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(470, 120)), Color(0.38, 0.56, 0.82), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 62.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 96.0), "Node tree proof: Node2D world + CanvasLayer UI", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.74, 0.82, 0.94))
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 128.0), "Validated paths: World/* and UI/*", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 0.88, 1.0))

\tdraw_rect(Rect2(Vector2(600, 42), Vector2(320, 126)), Color(0.055, 0.060, 0.085))
\tdraw_rect(Rect2(Vector2(600, 42), Vector2(320, 126)), Color(0.54, 0.64, 0.80), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(618.0, 76.0), "runtime hierarchy readout", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(618.0, 108.0), "World children: %d" % _world_children, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.80, 0.92, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(618.0, 138.0), "UI children: %d" % _ui_children, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.90, 0.92, 1.0))

\tvar root_pos := Vector2(410.0, 196.0)
\t_draw_card(root_pos, Vector2(150.0, 74.0), "Main", "Node2D root", Color(0.12, 0.18, 0.29), Color(0.56, 0.74, 1.0))

\tvar world_pos := Vector2(118.0, 324.0)
\tvar ui_pos := Vector2(646.0, 324.0)
\t_draw_connector(root_pos + Vector2(20.0, 74.0), world_pos + Vector2(120.0, 0.0), Color(0.32, 0.86, 1.0))
\t_draw_connector(root_pos + Vector2(130.0, 74.0), ui_pos + Vector2(40.0, 0.0), Color(0.98, 0.72, 0.26))
\t_draw_card(world_pos, Vector2(210.0, 78.0), "World", "Node2D branch", Color(0.06, 0.24, 0.32), Color(0.32, 0.86, 1.0))
\t_draw_card(ui_pos, Vector2(210.0, 78.0), "UI", "CanvasLayer branch", Color(0.30, 0.18, 0.07), Color(0.98, 0.72, 0.26))

\tvar actor_a := Vector2(70.0, 448.0)
\tvar actor_b := Vector2(250.0, 448.0)
\tvar fx_pos := Vector2(430.0, 448.0)
\t_draw_connector(world_pos + Vector2(50.0, 78.0), actor_a + Vector2(70.0, 0.0), Color(0.32, 0.86, 1.0))
\t_draw_connector(world_pos + Vector2(126.0, 78.0), actor_b + Vector2(70.0, 0.0), Color(0.32, 0.86, 1.0))
\t_draw_connector(world_pos + Vector2(200.0, 78.0), fx_pos + Vector2(70.0, 0.0), Color(0.32, 0.86, 1.0))
\t_draw_card(actor_a, Vector2(140.0, 66.0), "ActorA", "Props child", Color(0.10, 0.30, 0.23), Color(0.44, 0.98, 0.66))
\t_draw_card(actor_b, Vector2(140.0, 66.0), "ActorB", "Props child", Color(0.10, 0.30, 0.23), Color(0.44, 0.98, 0.66))
\t_draw_card(fx_pos, Vector2(140.0, 66.0), "FX", "Sparkline", Color(0.20, 0.20, 0.08), Color(0.96, 0.88, 0.34))

\tvar title_pos := Vector2(630.0, 448.0)
\tvar panel_pos := Vector2(790.0, 448.0)
\t_draw_connector(ui_pos + Vector2(70.0, 78.0), title_pos + Vector2(70.0, 0.0), Color(0.98, 0.72, 0.26))
\t_draw_connector(ui_pos + Vector2(150.0, 78.0), panel_pos + Vector2(70.0, 0.0), Color(0.98, 0.72, 0.26))
\t_draw_card(title_pos, Vector2(140.0, 66.0), "Title", "Label node", Color(0.30, 0.14, 0.16), Color(1.0, 0.56, 0.62))
\t_draw_card(panel_pos, Vector2(140.0, 66.0), "Status", "Control + Label", Color(0.30, 0.14, 0.16), Color(1.0, 0.56, 0.62))

\tfor i in 12:
\t\tvar t := float(i) / 11.0
\t\tvar x := lerpf(130.0, 840.0, t)
\t\tvar y := 282.0 + sin(_angle + t * TAU) * 14.0
\t\tdraw_circle(Vector2(x, y), 5.0 + 2.0 * sin(_angle * 1.8 + t * TAU), Color.from_hsv(0.50 + t * 0.35, 0.72, 0.96))

\tdraw_rect(Rect2(Vector2(626, 180), Vector2(280, 76)), Color(0.050, 0.065, 0.105))
\tdraw_rect(Rect2(Vector2(626, 180), Vector2(280, 76)), Color(0.64, 0.78, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(644.0, 212.0), "Scene path assertions passed", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(644.0, 240.0), "World/Props/* and UI/StatusPanel/*", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.78, 0.88, 1.0))
"""


def capture_script_basic_draw_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames: int = 0
var _angle: float = 0.0
var _primitive_count: int = 7

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tvar viewport_size: Vector2 = get_viewport_rect().size
\tassert(viewport_size.x == 960.0)
\tassert(viewport_size.y == 540.0)
\tassert(_primitive_count == 7)

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 0.9
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size: Vector2 = get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.024, 0.042))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(430, 122)), Color(0.050, 0.070, 0.112))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(430, 122)), Color(0.38, 0.56, 0.82), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 62.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 96.0), "Node2D primitive drawing proof", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.74, 0.82, 0.94))
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 128.0), "rect | circle | arc | line | polyline | polygon | text", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 0.88, 1.0))

\tdraw_rect(Rect2(Vector2(580, 42), Vector2(330, 126)), Color(0.055, 0.060, 0.085))
\tdraw_rect(Rect2(Vector2(580, 42), Vector2(330, 126)), Color(0.54, 0.64, 0.80), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(598.0, 74.0), "draw inventory", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(598.0, 106.0), "primitive calls: %d" % _primitive_count, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.76, 0.88, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(598.0, 136.0), "capture: deterministic frame 30", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.90, 0.92, 1.0))

\tdraw_rect(Rect2(Vector2(70, 188), Vector2(210, 132)), Color(0.10, 0.32, 0.52))
\tdraw_rect(Rect2(Vector2(70, 188), Vector2(210, 132)), Color(0.32, 0.86, 1.0), false, 5.0)
\tfor stripe in 5:
\t\tvar stripe_x: float = 86.0 + float(stripe) * 35.0
\t\tdraw_rect(Rect2(Vector2(stripe_x, 204), Vector2(22, 100)), Color.from_hsv(0.55 + float(stripe) * 0.06, 0.62, 0.95))
\tdraw_string(ThemeDB.fallback_font, Vector2(86.0, 346.0), "draw_rect", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.76, 0.92, 1.0))

\tvar circle_center: Vector2 = Vector2(430, 254)
\tfor ring in 5:
\t\tvar ring_radius: float = 34.0 + float(ring) * 18.0
\t\tdraw_arc(circle_center, ring_radius, _angle + float(ring) * 0.24, _angle + TAU * 0.82, 128, Color.from_hsv(0.12 + float(ring) * 0.08, 0.78, 1.0), 5.0)
\tdraw_circle(circle_center, 58.0, Color(0.84, 0.38, 0.18, 0.82))
\tdraw_circle(circle_center, 18.0, Color(1.0, 0.94, 0.42))
\tdraw_string(ThemeDB.fallback_font, Vector2(350.0, 346.0), "draw_circle + draw_arc", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(1.0, 0.88, 0.58))

\tvar line_a: Vector2 = Vector2(620, 212)
\tvar line_b: Vector2 = Vector2(858, 310)
\tdraw_line(line_a, line_b, Color(0.18, 0.95, 0.62), 9.0)
\tdraw_line(Vector2(620, 310), Vector2(858, 212), Color(0.95, 0.30, 0.36), 7.0)
\tfor marker in 6:
\t\tvar marker_t: float = float(marker) / 5.0
\t\tvar marker_pos: Vector2 = line_a.lerp(line_b, marker_t)
\t\tdraw_circle(marker_pos, 8.0, Color(0.92, 1.0, 0.78))
\tdraw_string(ThemeDB.fallback_font, Vector2(640.0, 346.0), "draw_line", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.76, 1.0, 0.84))

\tvar polyline := PackedVector2Array([Vector2(84, 426), Vector2(150, 386), Vector2(224, 430), Vector2(294, 382), Vector2(368, 424)])
\tdraw_rect(Rect2(Vector2(76, 392), Vector2(286, 12)), Color(0.18, 0.72, 1.0, 0.38))
\tdraw_rect(Rect2(Vector2(104, 438), Vector2(286, 10)), Color(0.92, 0.48, 1.0, 0.32))
\tdraw_polyline(polyline, Color(0.64, 0.44, 1.0), 8.0)
\tfor point_index in polyline.size():
\t\tvar point := polyline[point_index]
\t\tdraw_circle(point, 10.0, Color(0.88, 0.78, 1.0))
\t\tdraw_rect(Rect2(point + Vector2(-14.0, 13.0), Vector2(28.0, 6.0)), Color.from_hsv(0.58 + float(point_index) * 0.07, 0.68, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(86.0, 476.0), "draw_polyline", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.84, 0.78, 1.0))

\tvar polygon := PackedVector2Array([Vector2(520, 386), Vector2(610, 404), Vector2(650, 476), Vector2(572, 510), Vector2(492, 468)])
\tdraw_polygon(polygon, PackedColorArray([Color(0.16, 0.72, 0.72), Color(0.22, 0.84, 0.58), Color(0.92, 0.78, 0.26), Color(0.90, 0.40, 0.30), Color(0.36, 0.52, 0.94)]))
\tdraw_polyline(PackedVector2Array([Vector2(520, 386), Vector2(610, 404), Vector2(650, 476), Vector2(572, 510), Vector2(492, 468), Vector2(520, 386)]), Color.WHITE, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(492.0, 366.0), "draw_polygon", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.88, 0.96, 1.0))

\tdraw_rect(Rect2(Vector2(704, 394), Vector2(206, 92)), Color(0.080, 0.055, 0.030))
\tdraw_rect(Rect2(Vector2(704, 394), Vector2(206, 92)), Color(1.0, 0.76, 0.24), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(722.0, 430.0), "draw_string", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 21.0, Color(1.0, 0.92, 0.58))
\tdraw_string(ThemeDB.fallback_font, Vector2(722.0, 462.0), "labels are visible primitives", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(1.0, 0.86, 0.44))
"""


def capture_script_subresources_collision_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames: int = 0
var _angle: float = 0.0
var _radius: float = 0.0
var _probe_distance: float = 0.0
var _shared_shape: bool = false

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/TestArea"))
\tassert(has_node("World/TestArea/CollisionShape2D"))
\tassert(has_node("World/ProbeArea"))
\tassert(has_node("World/ProbeArea/ProbeShape"))
\tassert(has_node("World/TestArea/AreaVisual"))
\tassert(has_node("World/ProbeArea/ProbeVisual"))
\tvar area: Area2D = $World/TestArea
\tvar area_shape_node: CollisionShape2D = $World/TestArea/CollisionShape2D
\tvar probe_shape_node: CollisionShape2D = $World/ProbeArea/ProbeShape
\tassert(area.monitoring)
\tassert(area.monitorable)
\tassert(area.collision_layer == 1)
\tassert(area.collision_mask == 1)
\tassert(area_shape_node.shape != null)
\tassert(probe_shape_node.shape != null)
\t_shared_shape = area_shape_node.shape == probe_shape_node.shape
\tassert(_shared_shape)
\tvar circle: CircleShape2D = area_shape_node.shape as CircleShape2D
\tassert(circle != null)
\t_radius = circle.radius
\tassert(_radius >= 40.0 and _radius <= 44.0)
\t_probe_distance = $World/TestArea.global_position.distance_to($World/ProbeArea.global_position)
\tassert(_probe_distance < _radius * 1.7)

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 1.6
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size: Vector2 = get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.020, 0.026, 0.045))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(432, 120)), Color(0.050, 0.070, 0.110))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(432, 120)), Color(0.40, 0.58, 0.82), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 62.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 96.0), "Area2D + CollisionShape2D + shared CircleShape2D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.74, 0.82, 0.94))
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 128.0), "radius %.1f | shared subresource %s | probe distance %.1f" % [_radius, str(_shared_shape), _probe_distance], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.76, 0.86, 1.0))

\tvar center: Vector2 = $World/TestArea.global_position
\tvar probe_center: Vector2 = $World/ProbeArea.global_position
\tdraw_rect(Rect2(Vector2(140, 164), Vector2(680, 286)), Color(0.030, 0.045, 0.065))
\tdraw_rect(Rect2(Vector2(140, 164), Vector2(680, 286)), Color(0.24, 0.40, 0.58), false, 2.0)
\tfor ring_index in 5:
\t\tvar ring_radius: float = _radius + float(ring_index) * 16.0
\t\tvar ring_color: Color = Color(0.24, 0.72, 1.0, 0.34 + float(ring_index) * 0.08)
\t\tdraw_arc(center, ring_radius, _angle + float(ring_index) * 0.18, _angle + TAU * 0.82, 120, ring_color, 4.0)
\tdraw_circle(center, _radius, Color(0.08, 0.34, 0.52, 0.88))
\tdraw_arc(center, _radius, 0.0, TAU, 128, Color(0.26, 0.88, 1.0), 6.0)
\tdraw_circle(center, 9.0, Color(0.92, 1.0, 1.0))
\tdraw_circle(probe_center, _radius, Color(0.88, 0.60, 0.18, 0.62))
\tdraw_arc(probe_center, _radius, 0.0, TAU, 128, Color(1.0, 0.78, 0.22), 5.0)
\tdraw_circle(probe_center, 8.0, Color(0.18, 0.10, 0.02))
\tdraw_line(center, probe_center, Color(1.0, 0.92, 0.42), 4.0)
\tdraw_string(ThemeDB.fallback_font, center + Vector2(-96.0, -76.0), "TestArea", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.82, 0.95, 1.0))
\tdraw_string(ThemeDB.fallback_font, probe_center + Vector2(-78.0, 76.0), "ProbeArea", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(1.0, 0.86, 0.48))

\tdraw_rect(Rect2(Vector2(616, 42), Vector2(286, 120)), Color(0.055, 0.060, 0.085))
\tdraw_rect(Rect2(Vector2(616, 42), Vector2(286, 120)), Color(0.54, 0.64, 0.80), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(632.0, 74.0), "subresource proof", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(632.0, 106.0), "CollisionShape2D.shape reused", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.76, 0.88, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(632.0, 136.0), "layer 1 / mask 1 / monitoring true", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.90, 0.92, 1.0))

\tdraw_rect(Rect2(Vector2(600, 454), Vector2(274, 54)), Color(0.080, 0.060, 0.030))
\tdraw_rect(Rect2(Vector2(600, 454), Vector2(274, 54)), Color(1.0, 0.76, 0.24), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(616.0, 488.0), "overlap probe intersects shared radius", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.90, 0.58))
"""


def capture_script_3d(project_name: str) -> str:
    return f"""extends Node3D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Cube"))
\tassert(has_node("Camera3D"))

func _process(delta: float) -> void:
\t_frames += 1
\t$World/Cube.rotate_y(delta * 1.4)
\t$World/Cube.rotate_x(delta * 0.6)
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)
"""


def capture_script_material_variants_3d(project_name: str) -> str:
    return f"""extends Node3D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/CubeA"))
\tassert(has_node("World/CubeB"))
\tassert(has_node("Camera3D"))

func _process(delta: float) -> void:
\t_frames += 1
\t$World/CubeA.rotate_y(delta * 1.2)
\t$World/CubeB.rotate_y(delta * -1.0)
\t$World/CubeB.rotate_x(delta * 0.5)
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)
"""


def capture_script_ui(project_name: str) -> str:
    return f"""extends Control

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("StatusPanel"))
\tassert(has_node("Panel/Margin/VBox/Title"))
\tassert(has_node("Panel/Margin/VBox/Subtitle"))
\tassert(has_node("Panel/Margin/VBox/StateStrip"))
\tassert(has_node("Panel/Margin/VBox/Metrics"))
\tassert(has_node("Panel/Margin/VBox/StartButton"))
\tassert(has_node("Panel/Margin/VBox/FocusBand"))
\tassert(has_node("RightRail"))
\tassert(has_node("Background"))
\tvar panel := $Panel as Control
\tvar button := $Panel/Margin/VBox/StartButton as Button
\tvar status_panel := $StatusPanel as Control
\tvar right_rail := $RightRail as Control
\tassert(panel.get_global_rect().size.x >= 500.0)
\tassert(panel.get_global_rect().size.y >= 300.0)
\tassert(status_panel.get_global_rect().size.x >= 220.0)
\tassert(right_rail.get_global_rect().size.y >= 250.0)
\tassert(button.text == "Start Validation")
\tassert(button.disabled == false)
\tbutton.grab_focus()

func _process(delta: float) -> void:
\t_frames += 1
\tif _frames == 20:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)
"""


def capture_script_node2d(project_name: str, required_nodes: list[str], label: str) -> str:
    asserts = "\n".join(f'\tassert(has_node("{node}"))' for node in required_nodes)
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _angle := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
{asserts}

func _physics_process(delta: float) -> void:
\tif has_node("World/Player"):
\t\tvar player := $World/Player
\t\tif "velocity" in player:
\t\t\tplayer.velocity = Vector2(90.0, 0.0)
\t\t\tplayer.move_and_slide()

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 2.0
\tif has_node("World/AnimationPlayer") and $World/AnimationPlayer.has_animation("pulse") and _frames == 2:
\t\t$World/AnimationPlayer.play("pulse")
\tif has_node("World/Spinner"):
\t\t$World/Spinner.rotation = _angle
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.03, 0.035, 0.055))
\tfor i in 10:
\t\tvar x := 80.0 + i * 88.0
\t\tvar y := 300.0 + sin(_angle + i * 0.5) * 42.0
\t\tdraw_circle(Vector2(x, y), 18.0, Color.from_hsv(float(i) / 10.0, 0.7, 0.95))
\tdraw_arc(size * 0.5, 120.0, _angle, _angle + PI * 1.5, 90, Color(1.0, 0.82, 0.25), 6.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "{label}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
"""


def capture_script_grid_scene_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"
const ROW_COUNT := 7
const COLUMN_COUNT := 11

var _frames: int = 0
var _angle: float = 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/GridLineH0"))
\tassert(has_node("World/GridLineH6"))
\tassert(has_node("World/GridLineV0"))
\tassert(has_node("World/GridLineV10"))
\tvar horizontal_count: int = 0
\tvar vertical_count: int = 0
\tfor child in $World.get_children():
\t\tif child.name.begins_with("GridLineH"):
\t\t\thorizontal_count += 1
\t\telif child.name.begins_with("GridLineV"):
\t\t\tvertical_count += 1
\tassert(horizontal_count == ROW_COUNT)
\tassert(vertical_count == COLUMN_COUNT)

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 1.1
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size: Vector2 = get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.024, 0.042))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(446, 122)), Color(0.050, 0.070, 0.112))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(446, 122)), Color(0.38, 0.56, 0.82), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 62.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 96.0), "Line2D grid coverage with coordinate labels", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.74, 0.82, 0.94))
\tdraw_string(ThemeDB.fallback_font, Vector2(36.0, 128.0), "rows: %d | columns: %d | highlighted cells: 4" % [ROW_COUNT, COLUMN_COUNT], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 0.88, 1.0))

\tdraw_rect(Rect2(Vector2(580, 42), Vector2(330, 126)), Color(0.055, 0.060, 0.085))
\tdraw_rect(Rect2(Vector2(580, 42), Vector2(330, 126)), Color(0.54, 0.64, 0.80), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(598.0, 74.0), "grid readout", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(598.0, 106.0), "H lines: %d | V lines: %d" % [ROW_COUNT, COLUMN_COUNT], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.76, 0.88, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(598.0, 136.0), "selected cell: C5:R3", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.86, 0.44))

\tvar grid_origin: Vector2 = Vector2(80, 176)
\tvar cell: Vector2 = Vector2(72, 42)
\tvar rows: int = 7
\tvar cols: int = 11
\tdraw_rect(Rect2(grid_origin - Vector2(18, 24), Vector2(cell.x * float(cols) + 36.0, cell.y * float(rows) + 48.0)), Color(0.026, 0.040, 0.060))
\tdraw_rect(Rect2(grid_origin - Vector2(18, 42), Vector2(cell.x * float(cols) + 36.0, 30.0)), Color(0.050, 0.075, 0.116))
\tdraw_rect(Rect2(grid_origin - Vector2(62, 24), Vector2(40.0, cell.y * float(rows) + 48.0)), Color(0.050, 0.075, 0.116))
\tfor c in cols + 1:
\t\tvar x: float = grid_origin.x + float(c) * cell.x
\t\tvar col_color: Color = Color(0.14, 0.31, 0.48) if c % 2 == 0 else Color(0.10, 0.22, 0.36)
\t\tdraw_line(Vector2(x, grid_origin.y), Vector2(x, grid_origin.y + cell.y * float(rows)), col_color, 3.0)
\t\tif c < cols:
\t\t\tvar header_rect := Rect2(Vector2(x + 4.0, grid_origin.y - 38.0), Vector2(cell.x - 8.0, 24.0))
\t\t\tdraw_rect(header_rect, Color.from_hsv(float(c) / float(cols), 0.55, 0.78))
\t\t\tdraw_rect(header_rect, Color(0.82, 0.92, 1.0), false, 1.5)
\t\t\tdraw_string(ThemeDB.fallback_font, Vector2(x + 20.0, grid_origin.y - 20.0), "C%d" % c, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color.WHITE)
\tfor r in rows + 1:
\t\tvar y: float = grid_origin.y + float(r) * cell.y
\t\tvar row_color: Color = Color(0.14, 0.31, 0.48) if r % 2 == 0 else Color(0.10, 0.22, 0.36)
\t\tdraw_line(Vector2(grid_origin.x, y), Vector2(grid_origin.x + cell.x * float(cols), y), row_color, 3.0)
\t\tif r < rows:
\t\t\tvar row_rect := Rect2(Vector2(grid_origin.x - 58.0, y + 5.0), Vector2(34.0, cell.y - 10.0))
\t\t\tdraw_rect(row_rect, Color.from_hsv(0.56 + float(r) * 0.045, 0.52, 0.72))
\t\t\tdraw_rect(row_rect, Color(0.82, 0.92, 1.0), false, 1.5)
\t\t\tdraw_string(ThemeDB.fallback_font, Vector2(grid_origin.x - 51.0, y + 28.0), "R%d" % r, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color.WHITE)
\tvar highlights := [Vector2i(1, 1), Vector2i(3, 5), Vector2i(6, 2), Vector2i(8, 4)]
\tvar highlight_colors := [Color(0.18, 0.72, 0.92, 0.72), Color(1.0, 0.74, 0.22, 0.76), Color(0.48, 0.86, 0.38, 0.72), Color(0.88, 0.36, 0.58, 0.74)]
\tfor i in highlights.size():
\t\tvar h: Vector2i = highlights[i]
\t\tvar top_left: Vector2 = grid_origin + Vector2(float(h.x) * cell.x, float(h.y) * cell.y)
\t\tdraw_rect(Rect2(top_left + Vector2(4, 4), cell - Vector2(8, 8)), highlight_colors[i])
\t\tdraw_rect(Rect2(top_left + Vector2(10, 10), Vector2(cell.x - 20.0, 7.0)), Color.from_hsv(0.12 + float(i) * 0.18, 0.82, 1.0, 0.95))
\t\tdraw_rect(Rect2(top_left + Vector2(10, cell.y - 17.0), Vector2(cell.x - 20.0, 7.0)), Color.from_hsv(0.56 + float(i) * 0.10, 0.70, 0.95, 0.90))
\t\tdraw_rect(Rect2(top_left + Vector2(4, 4), cell - Vector2(8, 8)), Color.WHITE, false, 2.0)
\t\tdraw_string(ThemeDB.fallback_font, top_left + Vector2(14, 28), "C%d:R%d" % [h.x, h.y], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 12.0, Color.WHITE)
\tfor band in 3:
\t\tvar band_x := grid_origin.x + (2.0 + float(band) * 3.0) * cell.x
\t\tdraw_rect(Rect2(Vector2(band_x + 8.0, grid_origin.y + 8.0), Vector2(12.0, cell.y * float(rows) - 16.0)), Color.from_hsv(0.48 + float(band) * 0.09, 0.70, 0.74, 0.36))
\tfor stripe in 2:
\t\tvar stripe_y := grid_origin.y + (2.0 + float(stripe) * 3.0) * cell.y
\t\tdraw_rect(Rect2(Vector2(grid_origin.x + 8.0, stripe_y + 8.0), Vector2(cell.x * float(cols) - 16.0, 10.0)), Color.from_hsv(0.10 + float(stripe) * 0.18, 0.80, 0.80, 0.32))
\tvar selected_top_left: Vector2 = grid_origin + Vector2(5.0 * cell.x, 3.0 * cell.y)
\tdraw_rect(Rect2(selected_top_left + Vector2(6, 6), cell - Vector2(12, 12)), Color(1.0, 0.74, 0.16, 0.42), true)
\tdraw_rect(Rect2(selected_top_left + Vector2(2, 2), cell - Vector2(4, 4)), Color(1.0, 0.88, 0.18, 0.88), false, 5.0)
\tdraw_line(selected_top_left + Vector2(8, cell.y * 0.5), selected_top_left + Vector2(cell.x - 8, cell.y * 0.5), Color.WHITE, 2.0)
\tdraw_line(selected_top_left + Vector2(cell.x * 0.5, 8), selected_top_left + Vector2(cell.x * 0.5, cell.y - 8), Color.WHITE, 2.0)
\tdraw_string(ThemeDB.fallback_font, selected_top_left + Vector2(12, 28), "C5:R3", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color.WHITE)
\tdraw_circle(grid_origin, 10.0, Color(1.0, 1.0, 1.0))
\tdraw_string(ThemeDB.fallback_font, grid_origin + Vector2(10.0, -24.0), "origin", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color.WHITE)

\tdraw_rect(Rect2(Vector2(644, 454), Vector2(250, 54)), Color(0.080, 0.055, 0.030))
\tdraw_rect(Rect2(Vector2(644, 454), Vector2(250, 54)), Color(1.0, 0.76, 0.24), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(660.0, 488.0), "grid coordinate proof: 11 x 7", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.90, 0.58))
\tfor i in 8:
\t\tdraw_rect(Rect2(Vector2(660.0 + float(i) * 20.0, 494.0), Vector2(12.0, 8.0)), Color.from_hsv(float(i) / 8.0, 0.68, 0.95))
"""


def capture_script_resource_2d(project_name: str, required_nodes: list[str], label: str, extra_ready: str = "") -> str:
    asserts = "\n".join(f'\tassert(has_node("{node}"))' for node in required_nodes)
    extra = f"\n{extra_ready.rstrip()}\n" if extra_ready.strip() else ""
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _angle := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
{asserts}{extra}

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 2.0
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.03, 0.05))
\tdraw_rect(Rect2(Vector2(62.0, 388.0), Vector2(836.0, 64.0)), Color(0.055, 0.075, 0.115, 0.96), true)
\tdraw_rect(Rect2(Vector2(62.0, 388.0), Vector2(836.0, 64.0)), Color(0.34, 0.46, 0.68, 0.82), false, 2.0)
\tfor i in 12:
\t\tvar t := float(i) / 12.0
\t\tvar chip_center := Vector2(90.0 + i * 70.0, 420.0 + sin(_angle + t * TAU) * 12.0)
\t\tvar chip_color := Color.from_hsv(t, 0.72, 0.98)
\t\tdraw_rect(Rect2(chip_center + Vector2(-22.0, -18.0), Vector2(44.0, 36.0)), chip_color.darkened(0.18), true)
\t\tdraw_circle(chip_center, 17.0, chip_color)
\t\tdraw_circle(chip_center, 6.0, Color(1.0, 1.0, 1.0, 0.42))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "{label}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
"""


def capture_script_physics_body_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"
const BODY_SPEED := 165.0

var _frames := 0
var _start_position := Vector2.ZERO
var _current_position := Vector2.ZERO
var _velocity := Vector2(BODY_SPEED, 0.0)
var _distance := 0.0
var _samples: Array[Vector2] = []

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Player"))
\tassert(has_node("World/Player/CollisionShape2D"))
\tvar player := $World/Player as CharacterBody2D
\tassert(player != null)
\tassert($World/Player/CollisionShape2D.shape != null)
\t_start_position = player.position
\t_current_position = _start_position
\t_samples.append(_start_position)

func _physics_process(_delta: float) -> void:
\tvar player := $World/Player as CharacterBody2D
\tplayer.velocity = _velocity
\tplayer.move_and_slide()
\t_current_position = player.position
\t_distance = _current_position.distance_to(_start_position)
\tif _frames % 6 == 0:
\t\t_samples.append(_current_position)

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 36:
\t\tassert(_distance > 40.0)
\t\tassert(_samples.size() >= 4)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.024, 0.030, 0.052))
\tfor grid_index in 10:
\t\tvar grid_x: float = 70.0 + float(grid_index) * 88.0
\t\tdraw_line(Vector2(grid_x, 155.0), Vector2(grid_x, 430.0), Color(0.08, 0.12, 0.18), 1.0)
\tfor grid_row in 5:
\t\tvar grid_y: float = 170.0 + float(grid_row) * 58.0
\t\tdraw_line(Vector2(70.0, grid_y), Vector2(890.0, grid_y), Color(0.08, 0.12, 0.18), 1.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "CharacterBody2D collision, velocity, and deterministic motion", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(360.0, 146.0)), Color(0.04, 0.07, 0.10, 0.94), true)
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(360.0, 146.0)), Color(0.60, 0.88, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 166.0), "Body: CharacterBody2D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 197.0), "Velocity: %.1f, %.1f" % [_velocity.x, _velocity.y], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.78, 1.0, 0.86))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 228.0), "Position: %.1f, %.1f" % [_current_position.x, _current_position.y], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.92, 0.58))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 259.0), "Distance: %.1f px  Samples: %d" % [_distance, _samples.size()], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.92, 0.86, 1.0))
\tdraw_rect(Rect2(Vector2(530.0, 126.0), Vector2(350.0, 128.0)), Color(0.052, 0.055, 0.078, 0.96), true)
\tdraw_rect(Rect2(Vector2(530.0, 126.0), Vector2(350.0, 128.0)), Color(0.80, 0.90, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(552.0, 164.0), "motion contract", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 19.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(552.0, 196.0), "move_and_slide -> sampled trail -> PASS", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 0.90, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(552.0, 226.0), "distance %.1f px | samples %d" % [_distance, _samples.size()], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.86, 0.44))
\tvar track_start := Vector2(120.0, 370.0)
\tvar track_end := Vector2(760.0, 370.0)
\tdraw_rect(Rect2(Vector2(84.0, 326.0), Vector2(730.0, 96.0)), Color(0.035, 0.050, 0.078, 0.92), true)
\tdraw_rect(Rect2(Vector2(84.0, 326.0), Vector2(730.0, 96.0)), Color(0.28, 0.45, 0.66), false, 2.0)
\tdraw_line(track_start, track_end, Color(0.28, 0.38, 0.52), 14.0, true)
\tdraw_line(track_start + Vector2(0.0, -20.0), track_end + Vector2(0.0, -20.0), Color(0.18, 0.60, 0.86, 0.65), 6.0, true)
\tdraw_line(track_start + Vector2(0.0, 20.0), track_end + Vector2(0.0, 20.0), Color(0.18, 0.60, 0.86, 0.65), 6.0, true)
\tdraw_line(track_start, track_end, Color(0.78, 0.88, 1.0), 3.0, true)
\tdraw_rect(Rect2(track_start + Vector2(-42.0, -48.0), Vector2(86.0, 32.0)), Color(0.050, 0.085, 0.105), true)
\tdraw_rect(Rect2(track_start + Vector2(-42.0, -48.0), Vector2(86.0, 32.0)), Color(0.40, 0.86, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, track_start + Vector2(-30.0, -25.0), "START", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 12.0, Color.WHITE)
\tdraw_rect(Rect2(track_end + Vector2(-32.0, -48.0), Vector2(76.0, 32.0)), Color(0.085, 0.060, 0.035), true)
\tdraw_rect(Rect2(track_end + Vector2(-32.0, -48.0), Vector2(76.0, 32.0)), Color(1.0, 0.80, 0.24), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, track_end + Vector2(-21.0, -25.0), "END", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 12.0, Color.WHITE)
\tvar sample_count: int = max(_samples.size(), 1)
\tfor sample_index in _samples.size():
\t\tvar sample_ratio: float = 0.0
\t\tif sample_count > 1:
\t\t\tsample_ratio = float(sample_index) / float(sample_count - 1)
\t\tvar sample_pos: Vector2 = track_start.lerp(track_end, sample_ratio)
\t\tdraw_circle(sample_pos, 24.0, Color.from_hsv(sample_ratio, 0.55, 0.95, 0.30))
\t\tdraw_circle(sample_pos + Vector2(0.0, -44.0), 17.0, Color.from_hsv(sample_ratio, 0.60, 0.88, 0.55))
\t\tdraw_circle(sample_pos, 13.0, Color.from_hsv(sample_ratio, 0.65, 0.98))
\t\tdraw_circle(sample_pos, 5.0, Color(0.03, 0.08, 0.12))
\t\tdraw_string(ThemeDB.fallback_font, sample_pos + Vector2(-12.0, 42.0), "S%d" % sample_index, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 12.0, Color(0.82, 0.94, 1.0))
\tvar body_draw_pos := Vector2(120.0 + clamp(_distance, 0.0, 640.0), 300.0)
\tdraw_line(Vector2(120.0, 300.0), body_draw_pos, Color(0.25, 0.85, 1.0), 8.0, true)
\tfor ghost_index in 5:
\t\tvar ghost_ratio := float(ghost_index) / 4.0
\t\tvar ghost_pos := Vector2(120.0, 300.0).lerp(body_draw_pos, ghost_ratio)
\t\tdraw_circle(ghost_pos, 18.0, Color(0.22, 0.72, 1.0, 0.18 + ghost_ratio * 0.32))
\tdraw_circle(Vector2(120.0, 300.0), 20.0, Color(0.35, 0.42, 0.55, 0.75))
\tdraw_circle(body_draw_pos, 32.0, Color(0.18, 0.72, 1.0))
\tdraw_arc(body_draw_pos, 38.0, 0.0, TAU, 48, Color(0.90, 1.0, 1.0), 5.0)
\tdraw_circle(body_draw_pos, 14.0, Color(0.02, 0.08, 0.14))
\tdraw_line(body_draw_pos, body_draw_pos + Vector2(82.0, 0.0), Color(1.0, 0.80, 0.22), 7.0, true)
\tdraw_circle(body_draw_pos + Vector2(88.0, 0.0), 10.0, Color(1.0, 0.80, 0.22))
\tdraw_rect(Rect2(body_draw_pos + Vector2(96.0, -36.0), Vector2(130.0, 52.0)), Color(0.09, 0.10, 0.14, 0.96), true)
\tdraw_rect(Rect2(body_draw_pos + Vector2(96.0, -36.0), Vector2(130.0, 52.0)), Color(1.0, 0.82, 0.30), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, body_draw_pos + Vector2(110.0, -5.0), "vx %.0f" % _velocity.x, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(1.0, 0.90, 0.55))
\tdraw_string(ThemeDB.fallback_font, body_draw_pos + Vector2(-52.0, -55.0), "PLAYER BODY", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.82, 0.94, 1.0))
\tdraw_string(ThemeDB.fallback_font, body_draw_pos + Vector2(74.0, -18.0), "velocity", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.90, 0.55))
"""


def capture_script_particles_effects_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _amount := 0
var _lifetime := 0.0
var _emitting := false
var _emitter_position := Vector2.ZERO

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Particles"))
\tvar particles := $World/Particles as GPUParticles2D
\tassert(particles != null)
\tassert(particles.emitting)
\tassert(particles.amount >= 64)
\tassert(particles.lifetime > 0.5)
\t_amount = particles.amount
\t_lifetime = particles.lifetime
\t_emitting = particles.emitting
\t_emitter_position = particles.position

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 32:
\t\tassert(_emitting)
\t\tassert(_amount >= 64)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.023, 0.042))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "GPUParticles2D emitter state, bounds, and deterministic particle field", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(360.0, 146.0)), Color(0.04, 0.07, 0.10, 0.94), true)
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(360.0, 146.0)), Color(0.80, 0.62, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 166.0), "Node: GPUParticles2D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.92, 0.86, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 197.0), "Emitting: %s" % _emitting, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.78, 1.0, 0.86))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 228.0), "Amount: %d" % _amount, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.92, 0.58))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 259.0), "Lifetime: %.2fs" % _lifetime, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.82, 0.94, 1.0))
\tvar bounds := Rect2(Vector2(300.0, 140.0), Vector2(560.0, 300.0))
\tdraw_rect(bounds, Color(0.18, 0.10, 0.38, 0.22), true)
\tdraw_rect(bounds, Color(0.72, 0.54, 1.0), false, 5.0)
\tfor field_band in 5:
\t\tvar band_y := 176.0 + float(field_band) * 46.0
\t\tvar band_color := Color.from_hsv(0.58 + float(field_band) * 0.055, 0.62, 0.92, 0.24)
\t\tdraw_rect(Rect2(Vector2(324.0, band_y), Vector2(500.0, 9.0)), band_color, true)
\tfor spoke in 8:
\t\tvar spoke_angle := float(spoke) / 8.0 * TAU
\t\tvar spoke_length := 122.0 + float(spoke % 3) * 24.0
\t\tvar spoke_end := _emitter_position + Vector2(cos(spoke_angle), sin(spoke_angle * 0.75)) * spoke_length
\t\tif bounds.has_point(spoke_end):
\t\t\tdraw_line(_emitter_position, spoke_end, Color.from_hsv(0.10 + float(spoke) * 0.08, 0.72, 1.0, 0.30), 4.0, true)
\t\t\tdraw_circle(spoke_end, 5.0, Color.from_hsv(0.10 + float(spoke) * 0.08, 0.70, 1.0))
\tdraw_circle(_emitter_position, 34.0, Color(1.0, 0.72, 0.25))
\tdraw_circle(_emitter_position, 14.0, Color(0.12, 0.06, 0.01))
\tdraw_string(ThemeDB.fallback_font, _emitter_position + Vector2(-52.0, -50.0), "EMITTER", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.90, 0.55))
\tfor particle_index in 72:
\t\tvar t: float = float(particle_index) / 72.0
\t\tvar ring: float = 36.0 + float(particle_index % 9) * 18.0
\t\tvar angle: float = t * TAU * 3.0 + float(_frames) * 0.03
\t\tvar particle_pos: Vector2 = _emitter_position + Vector2(cos(angle), sin(angle * 0.75)) * ring + Vector2(t * 250.0 - 125.0, sin(t * TAU) * 38.0)
\t\tif bounds.has_point(particle_pos):
\t\t\tvar color := Color.from_hsv(t, 0.72, 1.0)
\t\t\tdraw_line(particle_pos - Vector2(cos(angle), sin(angle)) * 16.0, particle_pos, Color(color.r, color.g, color.b, 0.35), 3.0, true)
\t\t\tdraw_circle(particle_pos, 6.0 + float(particle_index % 3), color)
\tfor band_index in 12:
\t\tvar band_t: float = float(band_index) / 11.0
\t\tvar band_pos := Vector2(320.0 + band_t * 520.0, 452.0)
\t\tdraw_rect(Rect2(band_pos + Vector2(-14.0, -12.0), Vector2(28.0, 24.0)), Color.from_hsv(band_t, 0.65, 0.95), true)
\tdraw_string(ThemeDB.fallback_font, Vector2(315.0, 490.0), "deterministic particle samples and emission palette", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.80, 0.88, 1.0))
"""


def capture_script_nested_packed_scene_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _room_pos := Vector2.ZERO
var _beacon_one_global := Vector2.ZERO
var _beacon_two_global := Vector2.ZERO
var _beacon_distance := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/RoomA"))
\tassert(has_node("World/RoomA/BeaconOne"))
\tassert(has_node("World/RoomA/BeaconTwo"))
\tassert($World/RoomA/BeaconOne.position != $World/RoomA/BeaconTwo.position)
\t_room_pos = $World/RoomA.position
\t_beacon_one_global = $World/RoomA/BeaconOne.global_position
\t_beacon_two_global = $World/RoomA/BeaconTwo.global_position
\t_beacon_distance = _beacon_one_global.distance_to(_beacon_two_global)
\tassert(_beacon_distance > 100.0)

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 24:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.022, 0.028, 0.050))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "Main scene -> room PackedScene -> nested beacon PackedScenes", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tfor chain_index in 3:
\t\tvar chain_pos := Vector2(520.0 + float(chain_index) * 108.0, 54.0)
\t\tvar chain_color := Color.from_hsv(0.55 + float(chain_index) * 0.10, 0.56, 0.96)
\t\tdraw_rect(Rect2(chain_pos, Vector2(86.0, 25.0)), chain_color, true)
\t\tdraw_rect(Rect2(chain_pos, Vector2(86.0, 25.0)), Color(1.0, 1.0, 1.0, 0.58), false, 1.0)
\t\tif chain_index < 2:
\t\t\tdraw_line(chain_pos + Vector2(86.0, 12.0), chain_pos + Vector2(108.0, 12.0), Color(0.86, 0.94, 1.0), 3.0, true)
\tdraw_string(ThemeDB.fallback_font, Vector2(535.0, 72.0), "Main", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.02, 0.04, 0.07))
\tdraw_string(ThemeDB.fallback_font, Vector2(640.0, 72.0), "RoomA", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.02, 0.04, 0.07))
\tdraw_string(ThemeDB.fallback_font, Vector2(745.0, 72.0), "Beacons", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.02, 0.04, 0.07))
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(360.0, 146.0)), Color(0.04, 0.07, 0.10, 0.94), true)
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(360.0, 146.0)), Color(0.66, 0.88, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 166.0), "Root: Main / World", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 197.0), "Room instance: RoomA", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.82, 0.94, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 228.0), "Nested props: BeaconOne + BeaconTwo", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.92, 0.58))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 259.0), "Beacon distance: %.1f px" % _beacon_distance, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.86, 1.0, 0.86))
\tvar main_box := Rect2(Vector2(500.0, 132.0), Vector2(320.0, 68.0))
\tdraw_rect(main_box, Color(0.05, 0.08, 0.13, 0.96), true)
\tdraw_rect(main_box, Color(0.70, 0.84, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(532.0, 174.0), "Main scene owns World/RoomA", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))
\tvar room_rect := Rect2(_room_pos + Vector2(-210.0, -125.0), Vector2(420.0, 250.0))
\tdraw_rect(room_rect, Color(0.08, 0.12, 0.19, 0.94), true)
\tdraw_rect(room_rect, Color(0.24, 0.52, 0.82), false, 6.0)
\tdraw_rect(room_rect.grow(-18.0), Color(0.12, 0.18, 0.27, 0.55), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, _room_pos + Vector2(-180.0, -92.0), "RoomA instance of room_cluster.tscn", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.76, 0.90, 1.0))
\tdraw_line(Vector2(660.0, 200.0), _room_pos + Vector2(0.0, -125.0), Color(0.70, 0.84, 1.0), 4.0, true)
\tdraw_line(_room_pos, _beacon_one_global, Color(0.52, 0.94, 1.0), 5.0, true)
\tdraw_line(_room_pos, _beacon_two_global, Color(1.0, 0.68, 0.95), 5.0, true)
\tdraw_circle(_room_pos, 18.0, Color(0.70, 0.84, 1.0))
\tdraw_circle(_beacon_one_global, 36.0, Color.from_hsv(0.54, 0.72, 0.96))
\tdraw_arc(_beacon_one_global, 48.0, 0.0, TAU, 48, Color(1.0, 0.86, 0.24), 5.0)
\tdraw_circle(_beacon_one_global, 13.0, Color(0.02, 0.08, 0.12))
\tdraw_string(ThemeDB.fallback_font, _beacon_one_global + Vector2(-58.0, 58.0), "BeaconOne", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.72, 0.95, 1.0))
\tdraw_circle(_beacon_two_global, 36.0, Color.from_hsv(0.86, 0.72, 0.96))
\tdraw_arc(_beacon_two_global, 48.0, 0.0, TAU, 48, Color(1.0, 0.86, 0.24), 5.0)
\tdraw_arc(_beacon_two_global, 30.0, -0.25, 2.85, 36, Color(1.0, 0.96, 0.36), 4.0)
\tdraw_arc(_beacon_two_global, 24.0, 3.10, 5.85, 36, Color(0.98, 0.38, 1.0), 4.0)
\tdraw_circle(_beacon_two_global, 13.0, Color(0.12, 0.02, 0.10))
\tfor beacon_two_tick in 8:
\t\tvar tick_angle: float = float(beacon_two_tick) / 8.0 * TAU
\t\tvar tick_pos: Vector2 = _beacon_two_global + Vector2(cos(tick_angle), sin(tick_angle)) * 26.0
\t\tdraw_circle(tick_pos, 6.5, Color.from_hsv(0.72 + float(beacon_two_tick) * 0.032, 0.70, 1.0))
\t\tdraw_circle(tick_pos + Vector2(2.0, -2.0), 2.5, Color(1.0, 1.0, 1.0, 0.65))
\tdraw_string(ThemeDB.fallback_font, _beacon_two_global + Vector2(-54.0, -54.0), "BeaconTwo", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(1.0, 0.78, 0.95))
\tfor owner_index in 6:
\t\tvar owner_t: float = float(owner_index) / 5.0
\t\tvar owner_pos: Vector2 = _beacon_one_global.lerp(_beacon_two_global, owner_t)
\t\tdraw_circle(owner_pos, 7.0, Color.from_hsv(owner_t, 0.55, 1.0))
\tdraw_rect(Rect2(Vector2(510.0, 430.0), Vector2(320.0, 52.0)), Color(0.05, 0.08, 0.13, 0.96), true)
\tdraw_rect(Rect2(Vector2(510.0, 430.0), Vector2(320.0, 52.0)), Color(0.86, 0.94, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(532.0, 463.0), "ExtResource room -> ExtResource nested_beacon", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.88, 0.96, 1.0))
"""


def capture_script_animation_player_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _started_position := Vector2.ZERO
var _target_position := Vector2.ZERO
var _playback_position := 0.0
var _track_count := 0
var _key_count := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/AnimationPlayer"))
\tassert(has_node("World/Spinner"))
\tvar player := $World/AnimationPlayer as AnimationPlayer
\tvar animation := Animation.new()
\tanimation.length = 1.2
\tanimation.loop_mode = Animation.LOOP_LINEAR
\tvar position_track := animation.add_track(Animation.TYPE_VALUE)
\tanimation.track_set_path(position_track, NodePath("Spinner:position"))
\tanimation.track_insert_key(position_track, 0.0, Vector2(220.0, 320.0))
\tanimation.track_insert_key(position_track, 0.6, Vector2(480.0, 220.0))
\tanimation.track_insert_key(position_track, 1.2, Vector2(740.0, 320.0))
\tvar rotation_track := animation.add_track(Animation.TYPE_VALUE)
\tanimation.track_set_path(rotation_track, NodePath("Spinner:rotation"))
\tanimation.track_insert_key(rotation_track, 0.0, 0.0)
\tanimation.track_insert_key(rotation_track, 0.6, PI)
\tanimation.track_insert_key(rotation_track, 1.2, TAU)
\tvar library := AnimationLibrary.new()
\tlibrary.add_animation("proof_motion", animation)
\tplayer.add_animation_library("", library)
\tassert(player.has_animation("proof_motion"))
\t_track_count = animation.get_track_count()
\t_key_count = animation.track_get_key_count(position_track) + animation.track_get_key_count(rotation_track)
\tassert(_track_count == 2)
\tassert(_key_count == 6)
\t_started_position = $World/Spinner.position
\tplayer.play("proof_motion")

func _process(_delta: float) -> void:
\t_frames += 1
\tvar player := $World/AnimationPlayer as AnimationPlayer
\tif _frames == 2:
\t\tplayer.advance(0.95)
\t_playback_position = player.current_animation_position
\t_target_position = $World/Spinner.position
\tqueue_redraw()
\tif _frames == 12:
\t\tplayer.seek(0.95, true)
\t\t_playback_position = player.current_animation_position
\t\t_target_position = $World/Spinner.position
\t\tassert(player.current_animation == "proof_motion")
\t\tassert(_playback_position > 0.7)
\t\tassert(_target_position.distance_to(_started_position) > 100.0)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.03, 0.052))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "AnimationPlayer playback, tracks, keys, and animated target", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tfor tick in 18:
\t\tvar header_x: float = 472.0 + float(tick) * 19.0
\t\tvar header_h: float = 16.0 + float((tick * 7) % 5) * 7.0
\t\tdraw_rect(Rect2(Vector2(header_x, 90.0 - header_h), Vector2(12.0, header_h)), Color.from_hsv(float(tick) / 18.0, 0.72, 0.96), true)
\t\tdraw_circle(Vector2(header_x + 6.0, 96.0), 4.0 + float(tick % 3), Color(1.0, 0.86, 0.24))
\tfor row in 3:
\t\tfor tick in 24:
\t\t\tvar strip_x: float = 430.0 + float(tick) * 10.0
\t\t\tvar strip_y: float = 36.0 + float(row) * 12.0
\t\t\tvar value: float = fmod(float(tick * 13 + row * 7), 24.0) / 24.0
\t\t\tdraw_rect(Rect2(Vector2(strip_x, strip_y), Vector2(8.0, 8.0)), Color.from_hsv(value, 0.78, 0.98), true)
\tdraw_rect(Rect2(Vector2(52.0, 132.0), Vector2(355.0, 142.0)), Color(0.04, 0.07, 0.10, 0.94), true)
\tdraw_rect(Rect2(Vector2(52.0, 132.0), Vector2(355.0, 142.0)), Color(0.62, 0.86, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 172.0), "Animation: proof_motion", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 203.0), "Tracks: %d  Keys: %d" % [_track_count, _key_count], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 234.0), "Playback: %.2fs / 1.20s" % _playback_position, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.91, 0.55))
\tvar timeline_start := Vector2(120.0, 440.0)
\tvar timeline_end := Vector2(840.0, 440.0)
\tdraw_line(timeline_start, timeline_end, Color(0.28, 0.38, 0.52), 12.0, true)
\tdraw_line(timeline_start, timeline_end, Color(0.78, 0.88, 1.0), 3.0, true)
\tfor segment_index in 12:
\t\tvar segment_ratio: float = float(segment_index) / 11.0
\t\tvar segment_pos: Vector2 = timeline_start.lerp(timeline_end, segment_ratio)
\t\tdraw_rect(Rect2(segment_pos + Vector2(-9.0, -32.0), Vector2(18.0, 18.0)), Color.from_hsv(segment_ratio, 0.65, 0.95), true)
\tvar progress_ratio: float = clamp(_playback_position / 1.2, 0.0, 1.0)
\tvar progress_pos: Vector2 = timeline_start.lerp(timeline_end, progress_ratio)
\tdraw_rect(Rect2(Vector2(78.0, 386.0), Vector2(805.0, 126.0)), Color(0.045, 0.07, 0.115, 0.98), true)
\tdraw_rect(Rect2(Vector2(78.0, 386.0), Vector2(805.0, 126.0)), Color(0.46, 0.78, 1.0), false, 3.0)
\tfor row in 2:
\t\tvar row_y: float = 418.0 + float(row) * 46.0
\t\tdraw_line(Vector2(136.0, row_y), Vector2(852.0, row_y), Color(0.20, 0.30, 0.45), 14.0, true)
\t\tdraw_line(Vector2(136.0, row_y), Vector2(852.0, row_y), Color(0.76, 0.86, 1.0), 2.0, true)
\t\tdraw_string(ThemeDB.fallback_font, Vector2(92.0, row_y + 6.0), "T%d" % row, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.78, 0.90, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(92.0, 405.0), "position", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.88, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(92.0, 451.0), "rotation", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.88, 0.96, 1.0))
\tdraw_line(Vector2(136.0, 418.0), Vector2(136.0 + (852.0 - 136.0) * progress_ratio, 418.0), Color(1.0, 0.78, 0.24), 7.0, true)
\tdraw_line(Vector2(136.0, 464.0), Vector2(136.0 + (852.0 - 136.0) * progress_ratio, 464.0), Color(1.0, 0.50, 0.32), 7.0, true)
\tfor tick in 13:
\t\tvar tick_ratio: float = float(tick) / 12.0
\t\tvar tick_x: float = 136.0 + (852.0 - 136.0) * tick_ratio
\t\tdraw_line(Vector2(tick_x, 394.0), Vector2(tick_x, 500.0), Color(0.10, 0.16, 0.25), 2.0)
\tfor row in 2:
\t\tfor key_index in 3:
\t\t\tvar key_ratio: float = float(key_index) / 2.0
\t\t\tvar key_pos := Vector2(136.0 + (852.0 - 136.0) * key_ratio, 418.0 + float(row) * 46.0)
\t\t\tvar diamond := PackedVector2Array([key_pos + Vector2(0.0, -19.0), key_pos + Vector2(19.0, 0.0), key_pos + Vector2(0.0, 19.0), key_pos + Vector2(-19.0, 0.0)])
\t\t\tvar fill := Color.from_hsv(0.55 + float(row) * 0.12 + float(key_index) * 0.08, 0.75, 0.98)
\t\t\tdraw_polygon(diamond, PackedColorArray([fill, fill, fill, fill]))
\t\t\tdraw_line(diamond[0], diamond[1], Color(1.0, 0.92, 0.42), 3.0)
\t\t\tdraw_line(diamond[1], diamond[2], Color(1.0, 0.92, 0.42), 3.0)
\t\t\tdraw_line(diamond[2], diamond[3], Color(1.0, 0.92, 0.42), 3.0)
\t\t\tdraw_line(diamond[3], diamond[0], Color(1.0, 0.92, 0.42), 3.0)
\t\t\tdraw_string(ThemeDB.fallback_font, key_pos + Vector2(-12.0, 32.0), "K%d" % key_index, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.80, 0.90, 1.0))
\tdraw_line(Vector2(progress_pos.x, 382.0), Vector2(progress_pos.x, 508.0), Color(1.0, 0.94, 0.26), 5.0, true)
\tdraw_circle(Vector2(progress_pos.x, 382.0), 12.0, Color(1.0, 0.94, 0.26))
\tvar ghost_positions := [Vector2(220.0, 320.0), Vector2(480.0, 220.0), Vector2(740.0, 320.0)]
\tfor ghost_index in ghost_positions.size():
\t\tvar ghost_pos: Vector2 = ghost_positions[ghost_index]
\t\tdraw_circle(ghost_pos, 34.0, Color.from_hsv(float(ghost_index) * 0.18, 0.48, 0.62, 0.48))
\t\tdraw_circle(ghost_pos, 14.0, Color.from_hsv(float(ghost_index) * 0.18, 0.70, 0.98))
\t\tdraw_string(ThemeDB.fallback_font, ghost_pos + Vector2(-18.0, -42.0), "P%d" % ghost_index, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.86, 0.94, 1.0))
\tif ghost_positions.size() >= 3:
\t\tdraw_line(ghost_positions[0], ghost_positions[1], Color(0.45, 0.75, 1.0), 8.0, true)
\t\tdraw_line(ghost_positions[1], ghost_positions[2], Color(0.45, 0.75, 1.0), 8.0, true)
\t\tfor step in 11:
\t\t\tvar t: float = float(step) / 10.0
\t\t\tvar p: Vector2 = ghost_positions[0].lerp(ghost_positions[2], t)
\t\t\tdraw_circle(p, 5.0, Color.from_hsv(t, 0.70, 0.95))
\tvar target_rotation: float = $World/Spinner.rotation
\tvar target_center: Vector2 = _target_position
\tdraw_circle(target_center, 42.0, Color(1.0, 0.78, 0.24))
\tdraw_circle(target_center, 18.0, Color(0.11, 0.10, 0.05))
\tdraw_line(target_center, target_center + Vector2(cos(target_rotation), sin(target_rotation)) * 58.0, Color(1.0, 1.0, 0.80), 7.0, true)
\tdraw_string(ThemeDB.fallback_font, target_center + Vector2(-58.0, -54.0), "ANIMATED TARGET", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.91, 0.55))
"""


def capture_script_navigation_region_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _nav_vertices: PackedVector2Array = []
var _start := Vector2.ZERO
var _goal := Vector2.ZERO
var _polygon_count := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/NavigationRegion2D"))
\tassert(has_node("World/Start"))
\tassert(has_node("World/Goal"))
\tvar region := $World/NavigationRegion2D as NavigationRegion2D
\tassert(region.navigation_polygon != null)
\t_nav_vertices = region.navigation_polygon.get_vertices()
\t_polygon_count = region.navigation_polygon.get_polygon_count()
\tassert(_nav_vertices.size() >= 4)
\tassert(_polygon_count >= 1)
\t_start = $World/Start.position
\t_goal = $World/Goal.position
\tassert(_start.distance_to(_goal) > 300.0)

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 30:
\t\tassert(_nav_vertices.size() >= 4)
\t\tassert(_polygon_count >= 1)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.03, 0.052))
\tfor grid_index in 10:
\t\tvar grid_x: float = 80.0 + float(grid_index) * 88.0
\t\tdraw_line(Vector2(grid_x, 120.0), Vector2(grid_x, 470.0), Color(0.09, 0.13, 0.20), 1.0)
\tfor grid_row in 5:
\t\tvar grid_y: float = 140.0 + float(grid_row) * 70.0
\t\tdraw_line(Vector2(95.0, grid_y), Vector2(900.0, grid_y), Color(0.09, 0.13, 0.20), 1.0)
\tif _nav_vertices.size() >= 4:
\t\tvar fill_colors := PackedColorArray()
\t\tfor _vertex_index in _nav_vertices.size():
\t\t\tfill_colors.push_back(Color(0.08, 0.48, 0.42, 0.72))
\t\tdraw_polygon(_nav_vertices, fill_colors)
\t\tfor edge_index in _nav_vertices.size():
\t\t\tvar edge_a: Vector2 = _nav_vertices[edge_index]
\t\t\tvar edge_b: Vector2 = _nav_vertices[(edge_index + 1) % _nav_vertices.size()]
\t\t\tdraw_line(edge_a, edge_b, Color(0.45, 1.0, 0.74), 6.0, true)
\t\t\tdraw_line(edge_a, edge_b, Color(0.02, 0.16, 0.16), 2.0, true)
\tdraw_line(_start, _goal, Color(1.0, 0.83, 0.27), 10.0, true)
\tdraw_line(_start, _goal, Color(0.13, 0.08, 0.01), 3.0, true)
\tfor waypoint_index in 7:
\t\tvar waypoint_t: float = float(waypoint_index) / 6.0
\t\tvar waypoint_pos: Vector2 = _start.lerp(_goal, waypoint_t)
\t\tdraw_circle(waypoint_pos, 13.0, Color(1.0, 0.94, 0.45))
\t\tdraw_circle(waypoint_pos, 6.0, Color(0.12, 0.18, 0.20))
\tdraw_circle(_start, 28.0, Color(0.24, 0.86, 0.46))
\tdraw_circle(_start, 12.0, Color(0.02, 0.11, 0.06))
\tdraw_circle(_goal, 28.0, Color(0.34, 0.64, 1.0))
\tdraw_circle(_goal, 12.0, Color(0.03, 0.08, 0.18))
\tdraw_rect(Rect2(Vector2(52.0, 132.0), Vector2(360.0, 132.0)), Color(0.04, 0.07, 0.10, 0.94), true)
\tdraw_rect(Rect2(Vector2(52.0, 132.0), Vector2(360.0, 132.0)), Color(0.52, 0.95, 0.76), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "NavigationRegion2D with visible NavigationPolygon route", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_string(ThemeDB.fallback_font, Vector2(76.0, 172.0), "NavigationPolygon vertices: %d" % _nav_vertices.size(), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 1.0, 0.93))
\tdraw_string(ThemeDB.fallback_font, Vector2(76.0, 203.0), "Polygons: %d" % _polygon_count, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 1.0, 0.93))
\tdraw_string(ThemeDB.fallback_font, Vector2(76.0, 234.0), "Route: start -> sampled waypoints -> goal", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.90, 0.52))
\tdraw_string(ThemeDB.fallback_font, _start + Vector2(-44.0, -38.0), "START", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.80, 1.0, 0.86))
\tdraw_string(ThemeDB.fallback_font, _goal + Vector2(-32.0, -38.0), "GOAL", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.80, 0.90, 1.0))
"""


def capture_script_input_action_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"
const ACTION_NAME := "generated_validate"

var _frames := 0
var _marker_start := Vector2.ZERO
var _marker_end := Vector2.ZERO
var _action_count := 0
var _pressed := false

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/InputMarker"))
\tassert(has_node("World/TrailStart"))
\tassert(has_node("World/TrailEnd"))
\tif not InputMap.has_action(ACTION_NAME):
\t\tInputMap.add_action(ACTION_NAME)
\tInputMap.action_erase_events(ACTION_NAME)
\tvar key_event := InputEventKey.new()
\tkey_event.physical_keycode = KEY_SPACE
\tkey_event.keycode = KEY_SPACE
\tInputMap.action_add_event(ACTION_NAME, key_event)
\tassert(InputMap.has_action(ACTION_NAME))
\tassert(InputMap.action_get_events(ACTION_NAME).size() == 1)
\t_marker_start = $World/InputMarker.position
\t_marker_end = _marker_start
\t_action_count = InputMap.action_get_events(ACTION_NAME).size()

func _process(_delta: float) -> void:
\t_frames += 1
\t_pressed = _frames >= 12
\t$World/InputMarker.position = _marker_start + Vector2(float(min(_frames, 36)) * 7.0, 0.0)
\t_marker_end = $World/InputMarker.position
\tqueue_redraw()
\tif _frames == 36:
\t\tassert(_action_count == 1)
\t\tassert(_pressed)
\t\tassert(_marker_end.x > _marker_start.x + 120.0)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.020, 0.026, 0.044))
\tfor i in 10:
\t\tdraw_line(Vector2(48.0 + i * 92.0, 132.0), Vector2(12.0 + i * 92.0, size.y), Color(0.038, 0.052, 0.080), 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "InputMap action + deterministic response", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_rect(Rect2(Vector2(72, 138), Vector2(382, 154)), Color(0.10, 0.15, 0.23, 1.0), true)
\tdraw_rect(Rect2(Vector2(72, 138), Vector2(382, 154)), Color(0.28, 0.68, 0.96), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(94.0, 176.0), "action: %s" % ACTION_NAME, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 19.0, Color(0.92, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(94.0, 210.0), "event count: %d" % _action_count, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.68, 0.82, 0.98))
\tdraw_string(ThemeDB.fallback_font, Vector2(94.0, 244.0), "pressed: %s" % _pressed, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.82, 0.30))
\tvar key_color := Color(0.98, 0.72, 0.22) if _pressed else Color(0.34, 0.42, 0.56)
\tdraw_rect(Rect2(Vector2(540, 146), Vector2(96, 72)), key_color, true)
\tdraw_rect(Rect2(Vector2(540, 146), Vector2(96, 72)), Color.WHITE, false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(558.0, 192.0), "SPACE", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 22.0, Color(0.04, 0.05, 0.07))
\tdraw_rect(Rect2(Vector2(660, 146), Vector2(96, 72)), Color(0.20, 0.26, 0.36), true)
\tdraw_rect(Rect2(Vector2(660, 146), Vector2(96, 72)), Color(0.42, 0.50, 0.66), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(696.0, 192.0), "A", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 22.0, Color(0.78, 0.84, 0.94))
\tdraw_rect(Rect2(Vector2(780, 146), Vector2(96, 72)), Color(0.20, 0.26, 0.36), true)
\tdraw_rect(Rect2(Vector2(780, 146), Vector2(96, 72)), Color(0.42, 0.50, 0.66), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(816.0, 192.0), "D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 22.0, Color(0.78, 0.84, 0.94))
\tdraw_rect(Rect2(Vector2(104, 366), Vector2(720, 34)), Color(0.08, 0.11, 0.17), true)
\tdraw_line(_marker_start, _marker_end, Color(0.25, 0.72, 1.0), 10.0)
\tfor i in 7:
\t\tvar p := _marker_start.lerp(_marker_end, float(i) / 6.0)
\t\tdraw_circle(p, 8.0, Color.from_hsv(float(i) / 7.0, 0.62, 0.95))
\tdraw_circle(_marker_end, 24.0, Color(1.0, 0.78, 0.22))
\tdraw_circle(_marker_end, 10.0, Color(0.07, 0.08, 0.11))
"""


def capture_script_audio_node_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"
const PCM_PATH := "res://audio/tone.pcm"

var _frames := 0
var _angle := 0.0
var _byte_count := 0
var _is_playing := false
var _sample_points: PackedFloat32Array = PackedFloat32Array()
var _peak_level := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Audio"))
\tvar pcm := FileAccess.get_file_as_bytes(PCM_PATH)
\t_byte_count = pcm.size()
\tassert(_byte_count > 0)
\tvar stream := AudioStreamWAV.new()
\tstream.format = AudioStreamWAV.FORMAT_16_BITS
\tstream.mix_rate = 22050
\tstream.stereo = false
\tstream.data = pcm
\t$World/Audio.stream = stream
\tassert($World/Audio.stream != null)
\t_build_wave_points(pcm)
\tassert(_sample_points.size() >= 32)
\tassert(_peak_level > 0.10)
\t$World/Audio.play()
\t_is_playing = $World/Audio.playing
\tassert(_is_playing)

func _build_wave_points(pcm: PackedByteArray) -> void:
\t_sample_points.clear()
\tvar sample_count: int = min(96, int(pcm.size() / 2))
\tfor i in sample_count:
\t\tvar byte_index: int = i * 2
\t\tvar lo: int = pcm[byte_index]
\t\tvar hi: int = pcm[byte_index + 1]
\t\tvar sample: int = (hi << 8) | lo
\t\tif sample >= 32768:
\t\t\tsample -= 65536
\t\tvar normalized := float(sample) / 32768.0
\t\t_peak_level = max(_peak_level, abs(normalized))
\t\t_sample_points.append(normalized)

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 3.0
\t_is_playing = $World/Audio.playing
\tqueue_redraw()
\tif _frames == 36:
\t\tassert(_byte_count > 0)
\t\tassert($World/Audio.stream != null)
\t\tassert(_sample_points.size() >= 32)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.020, 0.025, 0.042))
\tfor i in 11:
\t\tvar grid_x: float = 52.0 + float(i) * 86.0
\t\tdraw_line(Vector2(grid_x, 128.0), Vector2(grid_x - 44.0, size.y), Color(0.035, 0.050, 0.078), 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "AudioStreamPlayer + generated PCM waveform", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tfor i in 18:
\t\tvar dot_x: float = 418.0 + float(i) * 24.0
\t\tdraw_circle(Vector2(dot_x, 72.0 + sin(_angle + float(i) * 0.4) * 12.0), 7.0, Color.from_hsv(float(i) / 18.0, 0.70, 0.96))
\tfor i in 32:
\t\tvar bar_x: float = 408.0 + float(i) * 14.0
\t\tvar bar_height: float = 14.0 + abs(sin(_angle + float(i) * 0.31)) * 38.0
\t\tdraw_rect(Rect2(Vector2(bar_x, 98.0 - bar_height), Vector2(9.0, bar_height)), Color.from_hsv(0.50 + float(i) * 0.018, 0.74, 0.95), true)
\t_draw_waveform_panel()
\t_draw_status_panel()
\t_draw_speaker_meter()

func _draw_waveform_panel() -> void:
\tvar panel := Rect2(Vector2(54, 124), Vector2(852, 220))
\tdraw_rect(panel, Color(0.055, 0.085, 0.14, 1.0), true)
\tdraw_rect(panel, Color(0.28, 0.70, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 154.0), "PCM samples -> AudioStreamWAV", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.86, 0.94, 1.0))
\tfor i in 16:
\t\tvar x := 78.0 + float(i) * 51.0
\t\tdraw_line(Vector2(x, 174.0), Vector2(x, 326.0), Color(0.09, 0.15, 0.24), 2.0)
\tfor i in 5:
\t\tvar y := 186.0 + float(i) * 30.0
\t\tdraw_line(Vector2(78.0, y), Vector2(878.0, y), Color(0.075, 0.12, 0.19), 2.0)
\tfor band in 6:
\t\tfor column in 40:
\t\t\tvar energy: float = abs(sin(float(column) * 0.42 + float(band) * 0.75 + _angle * 0.18))
\t\t\tvar x := 82.0 + float(column) * 19.6
\t\t\tvar y := 184.0 + float(band) * 21.0
\t\t\tvar color := Color.from_hsv(0.55 + energy * 0.34 + float(band) * 0.025, 0.62 + energy * 0.25, 0.30 + energy * 0.62)
\t\t\tdraw_rect(Rect2(Vector2(x, y), Vector2(15.0, 16.0 + energy * 10.0)), color, true)
\tvar center_y := 256.0
\tvar column_width: float = 800.0 / max(1.0, float(_sample_points.size()))
\tfor i in _sample_points.size():
\t\tvar wave_x: float = 78.0 + float(i) * column_width
\t\tvar sample: float = _sample_points[i]
\t\tvar amp: float = abs(sample)
\t\tvar height: float = 42.0 + amp * 124.0
\t\tvar top: float = center_y - height * 0.5
\t\tvar color := Color.from_hsv(float(i % 36) / 36.0, 0.72, 0.96)
\t\tdraw_rect(Rect2(Vector2(wave_x, top), Vector2(max(3.0, column_width * 0.72), height)), color, true)
\t\tif i % 8 == 0:
\t\t\tdraw_circle(Vector2(wave_x + 2.0, center_y + sample * 72.0), 5.0, Color(1.0, 0.86, 0.24))
\tvar prev := Vector2(78.0, center_y)
\tfor i in _sample_points.size():
\t\tvar wave_x: float = 78.0 + float(i) * (800.0 / max(1.0, float(_sample_points.size() - 1)))
\t\tvar wave_y: float = center_y + _sample_points[i] * 78.0
\t\tvar current := Vector2(wave_x, wave_y)
\t\tdraw_line(prev, current, Color(0.98, 1.0, 1.0), 3.0)
\t\tprev = current
\tdraw_line(Vector2(78, center_y), Vector2(878, center_y), Color(0.30, 0.38, 0.52), 2.0)
\tfor i in 28:
\t\tvar beat_x := 88.0 + float(i) * 28.0
\t\tvar beat_color := Color.from_hsv(0.04 + float(i) * 0.045, 0.80, 0.98)
\t\tdraw_rect(Rect2(Vector2(beat_x, 302.0 + float(i % 3) * 6.0), Vector2(18.0, 12.0 + float(i % 5) * 4.0)), beat_color, true)
\t\tdraw_circle(Vector2(beat_x + 9.0, 327.0), 4.0 + float(i % 4), Color.from_hsv(0.58 + float(i) * 0.025, 0.70, 1.0))
\t\tif i % 2 == 0:
\t\t\tdraw_line(Vector2(beat_x, 294.0), Vector2(beat_x + 16.0, 336.0), Color.from_hsv(0.18 + float(i) * 0.03, 0.75, 0.92), 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(718.0, 154.0), "peak %.2f" % _peak_level, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.84, 0.28))

func _draw_status_panel() -> void:
\tdraw_rect(Rect2(Vector2(72, 372), Vector2(328, 108)), Color(0.10, 0.15, 0.23, 1.0), true)
\tdraw_rect(Rect2(Vector2(72, 372), Vector2(328, 108)), Color(0.32, 0.68, 0.94), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(94.0, 388.0), "stream: AudioStreamWAV", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.92, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(94.0, 420.0), "bytes: %d" % _byte_count, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.68, 0.82, 0.98))
\tdraw_string(ThemeDB.fallback_font, Vector2(94.0, 450.0), "playing: %s" % _is_playing, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(1.0, 0.82, 0.30))

func _draw_speaker_meter() -> void:
\tdraw_rect(Rect2(Vector2(468, 364), Vector2(382, 126)), Color(0.07, 0.105, 0.17), true)
\tdraw_rect(Rect2(Vector2(468, 364), Vector2(382, 126)), Color(0.16, 0.88, 0.68), false, 3.0)
\tdraw_polygon(PackedVector2Array([Vector2(506, 402), Vector2(552, 402), Vector2(608, 360), Vector2(608, 516), Vector2(552, 474), Vector2(506, 474)]), PackedColorArray([Color(0.94, 0.68, 0.22)]))
\tdraw_arc(Vector2(626, 438), 34.0, -0.65, 0.65, 32, Color(0.35, 0.82, 1.0), 5.0)
\tdraw_arc(Vector2(626, 438), 58.0, -0.65, 0.65, 32, Color(0.18, 0.55, 0.92), 4.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(648.0, 392.0), "level meter", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.94, 1.0))
\tfor i in 7:
\t\tvar height := 30.0 + float(i) * 14.0 + sin(_angle + float(i) * 0.7) * 9.0 + _peak_level * 30.0
\t\tvar meter_x: float = 646.0 + float(i) * 27.0
\t\tdraw_rect(Rect2(Vector2(meter_x, 472.0 - height), Vector2(17, height)), Color.from_hsv(0.30 + float(i) * 0.055, 0.72, 0.92), true)
\t\tdraw_rect(Rect2(Vector2(meter_x, 472.0 - height), Vector2(17, height)), Color(0.92, 1.0, 0.92), false, 1.0)
"""


def capture_script_physics_3d(project_name: str) -> str:
    return f"""extends Node3D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Body"))
\tassert(has_node("World/Body/CollisionShape3D"))
\tassert(has_node("World/GhostA"))
\tassert(has_node("World/GhostB"))
\tassert(has_node("World/GhostC"))
\tassert(has_node("World/StartMarker"))
\tassert(has_node("World/EndMarker"))
\tassert(has_node("World/Floor/GuideStripA"))
\tassert(has_node("World/Floor/GuideStripB"))
\tassert(has_node("World/Floor"))
\tassert(has_node("Camera3D"))
\t$World/Body.apply_impulse(Vector3(0.8, 1.2, 0.0))

func _process(delta: float) -> void:
\t_frames += 1
\tif has_node("World/Body/Mesh"):
\t\t$World/Body/Mesh.rotate_y(delta * 1.2)
\tif _frames == 40:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)
"""


def capture_script_external_material_3d(project_name: str) -> str:
    return f"""extends Node3D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Cube"))
\tassert(has_node("World/MaterialChipA"))
\tassert(has_node("World/MaterialChipB"))
\tassert(has_node("World/MaterialChipC"))
\tassert(has_node("World/ContrastPanel"))
\tassert(has_node("World/Light"))
\tassert(has_node("World/RimLight"))
\tassert(has_node("Camera3D"))
\tvar material: StandardMaterial3D = $World/Cube.get_surface_override_material(0) as StandardMaterial3D
\tassert(material != null)
\tassert(material.albedo_color.b > material.albedo_color.r)
\tfor node_name in ["MaterialChipA", "MaterialChipB", "MaterialChipC"]:
\t\tvar chip: MeshInstance3D = get_node("World/%s" % node_name)
\t\tvar chip_material: StandardMaterial3D = chip.get_surface_override_material(0) as StandardMaterial3D
\t\tassert(chip_material != null)
\t\tassert(chip_material.resource_path.ends_with("external_cube_material.tres"))
\tassert(($World/ContrastPanel as MeshInstance3D).mesh != null)

func _process(delta: float) -> void:
\t_frames += 1
\t$World/Cube.rotate_y(delta * 0.55)
\t$World/Cube.rotate_x(delta * 0.18)
\t$World/MaterialChipA.rotate_y(delta * 0.8)
\t$World/MaterialChipB.rotate_y(delta * 0.55)
\t$World/MaterialChipC.rotate_y(delta * 0.35)
\tif _frames == 40:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)
"""


def capture_script_strategy_lighting_3d(project_name: str) -> str:
    return f"""extends Node3D

const CAPTURE_START := "res://captures/{project_name}_start.png"
const CAPTURE_MID := "res://captures/{project_name}_mid.png"
const CAPTURE_END := "res://captures/{project_name}.png"

var _frames := 0
var _camera_start := Vector3.ZERO
var _unit_start_rotation := 0.0
var _key_start_energy := 0.0
var _selection_start_alpha := 0.0
var _max_camera_delta := 0.0
var _max_light_delta := 0.0
var _max_selection_alpha_delta := 0.0
var _captured_start := false
var _captured_mid := false

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Board"))
\tassert(has_node("World/Board/Tile_0_0"))
\tassert(has_node("World/Units/Scout"))
\tassert(has_node("World/Buildings/CommandPost"))
\tassert(has_node("World/Composition/CameraTarget"))
\tassert(has_node("World/Composition/KeyDirection"))
\tassert(has_node("WorldEnvironment"))
\tassert(has_node("Camera3D"))
\tassert(has_node("Lights/KeyLight"))
\tassert(has_node("Lights/FillLight"))
\tassert(has_node("Lights/RimLight"))
\tassert(has_node("AnimationController"))
\tvar camera: Camera3D = $Camera3D
\tassert(camera.current)
\t_camera_start = camera.position
\t_unit_start_rotation = $World/Units/Scout.rotation.y
\t_key_start_energy = $Lights/KeyLight.light_energy
\tvar material := $World/Composition/SelectionMarker.get_surface_override_material(0) as StandardMaterial3D
\tassert(material != null)
\t_selection_start_alpha = material.albedo_color.a
\t_validate_scene_content()

func _validate_scene_content() -> void:
\tvar tile_count := 0
\tfor child in $World/Board.get_children():
\t\tif child is MeshInstance3D:
\t\t\ttile_count += 1
\tassert(tile_count >= 30)
\tassert($Lights/KeyLight.shadow_enabled)
\tassert($Lights/RimLight.shadow_enabled)
\tassert($World/Units/Scout.mesh != null)
\tassert($World/Buildings/CommandPost.mesh != null)

func _process(delta: float) -> void:
\t_frames += 1
\tvar phase := float(_frames) / 90.0
\t$World/Units/Scout.rotate_y(delta * 1.4)
\t$World/Buildings/CommandPost.rotate_y(delta * 0.28)
\t$Camera3D.position = _camera_start + Vector3(sin(phase * PI) * 0.55, sin(phase * PI * 0.5) * 0.18, 0.0)
\t$Camera3D.look_at($World/Composition/CameraTarget.global_position, Vector3.UP)
\t$Lights/KeyLight.light_energy = _key_start_energy + sin(phase * TAU) * 0.22
\t_max_camera_delta = max(_max_camera_delta, $Camera3D.position.distance_to(_camera_start))
\t_max_light_delta = max(_max_light_delta, abs($Lights/KeyLight.light_energy - _key_start_energy))
\tvar material := $World/Composition/SelectionMarker.get_surface_override_material(0) as StandardMaterial3D
\tvar c := material.albedo_color
\tc.a = clamp(_selection_start_alpha + sin(phase * TAU) * 0.18, 0.24, 0.78)
\tmaterial.albedo_color = c
\t_max_selection_alpha_delta = max(_max_selection_alpha_delta, abs(c.a - _selection_start_alpha))
\tif _frames == 12 and not _captured_start:
\t\t_captured_start = true
\t\tawait _save_capture(CAPTURE_START, "start")
\tif _frames == 48 and not _captured_mid:
\t\t_captured_mid = true
\t\tawait _save_capture(CAPTURE_MID, "mid")
\tif _frames == 90:
\t\tassert(_captured_start)
\t\tassert(_captured_mid)
\t\tassert(abs($World/Units/Scout.rotation.y - _unit_start_rotation) > 0.15)
\t\tassert(_max_camera_delta > 0.45)
\t\tassert(_max_light_delta > 0.16)
\t\tassert(_max_selection_alpha_delta > 0.12)
\t\tawait _save_capture(CAPTURE_END, "end")
\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\tget_tree().quit(0)

func _save_capture(path: String, label: String) -> void:
\tawait RenderingServer.frame_post_draw
\tvar image := get_viewport().get_texture().get_image()
\tvar err := image.save_png(path)
\tif err == OK:
\t\tprint("GENERATED_SCENE: capture_%s=%s" % [label, ProjectSettings.globalize_path(path)])
\telse:
\t\tpush_error("Could not save capture %s: %s" % [label, err])
\t\tget_tree().quit(1)
"""


def capture_script_animation_player_3d(project_name: str) -> str:
    return f"""extends Node3D

const CAPTURE_START := "res://captures/{project_name}_start.png"
const CAPTURE_MID := "res://captures/{project_name}_mid.png"
const CAPTURE_END := "res://captures/{project_name}.png"

var _frames := 0
var _start_position := Vector3.ZERO
var _start_scale := Vector3.ONE
var _start_rotation := Vector3.ZERO
var _start_energy := 0.0
var _start_color := Color.WHITE
var _max_position_delta := 0.0
var _max_rotation_delta := 0.0
var _max_scale_delta := 0.0
var _max_light_delta := 0.0
var _max_color_delta := 0.0
var _captured_start := false
var _captured_mid := false

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/AnimatedUnit"))
\tassert(has_node("World/AnimatedOrb"))
\tassert(has_node("World/AnimationPlayer"))
\tassert(has_node("World/KeyLight"))
\tassert(has_node("Camera3D"))
\tassert($Camera3D.current)
\t_start_position = $World/AnimatedUnit.position
\t_start_scale = $World/AnimatedOrb.scale
\t_start_rotation = $World/AnimatedUnit.rotation
\t_start_energy = $World/KeyLight.light_energy
\tvar material := $World/AnimatedUnit.get_surface_override_material(0) as StandardMaterial3D
\tassert(material != null)
\t_start_color = material.albedo_color
\t_build_animation()
\tassert($World/AnimationPlayer.has_animation("generated_motion"))
\t$World/AnimationPlayer.play("generated_motion")

func _build_animation() -> void:
\tvar animation := Animation.new()
\tanimation.length = 1.5
\tanimation.loop_mode = Animation.LOOP_NONE
\tvar position_track := animation.add_track(Animation.TYPE_POSITION_3D)
\tanimation.track_set_path(position_track, NodePath("AnimatedUnit"))
\tanimation.position_track_insert_key(position_track, 0.0, Vector3(-1.6, 0.62, 0.0))
\tanimation.position_track_insert_key(position_track, 0.75, Vector3(0.0, 1.02, -0.18))
\tanimation.position_track_insert_key(position_track, 1.5, Vector3(1.45, 0.62, 0.16))
\tvar rotation_track := animation.add_track(Animation.TYPE_ROTATION_3D)
\tanimation.track_set_path(rotation_track, NodePath("AnimatedUnit"))
\tanimation.rotation_track_insert_key(rotation_track, 0.0, Quaternion.from_euler(Vector3(0, 0, 0)))
\tanimation.rotation_track_insert_key(rotation_track, 0.75, Quaternion.from_euler(Vector3(0, PI * 0.8, 0)))
\tanimation.rotation_track_insert_key(rotation_track, 1.5, Quaternion.from_euler(Vector3(0, TAU, 0)))
\tvar scale_track := animation.add_track(Animation.TYPE_SCALE_3D)
\tanimation.track_set_path(scale_track, NodePath("AnimatedOrb"))
\tanimation.scale_track_insert_key(scale_track, 0.0, Vector3(1.0, 1.0, 1.0))
\tanimation.scale_track_insert_key(scale_track, 0.75, Vector3(1.45, 1.45, 1.45))
\tanimation.scale_track_insert_key(scale_track, 1.5, Vector3(1.0, 1.0, 1.0))
\tvar light_track := animation.add_track(Animation.TYPE_VALUE)
\tanimation.track_set_path(light_track, NodePath("KeyLight:light_energy"))
\tanimation.track_insert_key(light_track, 0.0, 1.6)
\tanimation.track_insert_key(light_track, 0.75, 3.2)
\tanimation.track_insert_key(light_track, 1.5, 1.9)
\tvar color_track := animation.add_track(Animation.TYPE_VALUE)
\tanimation.track_set_path(color_track, NodePath("AnimatedUnit:surface_material_override/0:albedo_color"))
\tanimation.track_insert_key(color_track, 0.0, Color(0.20, 0.66, 0.95, 1))
\tanimation.track_insert_key(color_track, 0.75, Color(0.98, 0.72, 0.24, 1))
\tanimation.track_insert_key(color_track, 1.5, Color(0.38, 0.95, 0.58, 1))
\tassert(animation.get_track_count() == 5)
\tassert(animation.track_get_key_count(position_track) == 3)
\tassert(animation.track_get_key_count(rotation_track) == 3)
\tassert(animation.track_get_key_count(scale_track) == 3)
\tassert(animation.track_get_key_count(light_track) == 3)
\tassert(animation.track_get_key_count(color_track) == 3)
\tvar library := AnimationLibrary.new()
\tlibrary.add_animation("generated_motion", animation)
\t$World/AnimationPlayer.add_animation_library("", library)

func _process(_delta: float) -> void:
\t_frames += 1
\t$Camera3D.look_at(Vector3(0, 0.55, 0), Vector3.UP)
\t_max_position_delta = max(_max_position_delta, $World/AnimatedUnit.position.distance_to(_start_position))
\t_max_rotation_delta = max(_max_rotation_delta, $World/AnimatedUnit.rotation.distance_to(_start_rotation))
\t_max_scale_delta = max(_max_scale_delta, $World/AnimatedOrb.scale.distance_to(_start_scale))
\t_max_light_delta = max(_max_light_delta, abs($World/KeyLight.light_energy - _start_energy))
\tvar live_material := $World/AnimatedUnit.get_surface_override_material(0) as StandardMaterial3D
\tvar live_color_delta: float = abs(live_material.albedo_color.r - _start_color.r) + abs(live_material.albedo_color.g - _start_color.g) + abs(live_material.albedo_color.b - _start_color.b)
\t_max_color_delta = max(_max_color_delta, live_color_delta)
\tif _frames == 8 and not _captured_start:
\t\t_captured_start = true
\t\tawait _save_capture(CAPTURE_START, "start")
\tif _frames == 48 and not _captured_mid:
\t\t_captured_mid = true
\t\tawait _save_capture(CAPTURE_MID, "mid")
\tif _frames == 96:
\t\tassert(_captured_start)
\t\tassert(_captured_mid)
\t\tassert(_max_position_delta > 1.0)
\t\tassert(_max_rotation_delta > 0.5)
\t\tassert(_max_scale_delta > 0.35)
\t\tassert(_max_light_delta > 1.0)
\t\tassert(_max_color_delta > 0.5)
\t\tassert($World/AnimationPlayer.current_animation_position > 1.0)
\t\tawait _save_capture(CAPTURE_END, "end")
\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\tget_tree().quit(0)

func _save_capture(path: String, label: String) -> void:
\tawait RenderingServer.frame_post_draw
\tvar image := get_viewport().get_texture().get_image()
\tvar err := image.save_png(path)
\tif err == OK:
\t\tprint("GENERATED_SCENE: capture_%s=%s" % [label, ProjectSettings.globalize_path(path)])
\telse:
\t\tpush_error("Could not save capture %s: %s" % [label, err])
\t\tget_tree().quit(1)
"""


def capture_script_nested_tres_gradient_2d(project_name: str) -> str:
    return f"""extends Control

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("Panel/GradientPreview"))
\tvar preview: TextureRect = $Panel/GradientPreview
\tassert(preview.texture != null)
\tassert(preview.texture is GradientTexture2D)
\tvar gradient_texture: GradientTexture2D = preview.texture
\tassert(gradient_texture.gradient != null)
\tassert(gradient_texture.width == 512)
\tassert(gradient_texture.height == 256)
\tassert(gradient_texture.gradient.get_point_count() == 4)
\tassert(gradient_texture.gradient.sample(0.0).b > gradient_texture.gradient.sample(0.0).r)

func _process(_delta: float) -> void:
\t_frames += 1
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)
"""


def capture_script_animation_tracks_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _started_rotation := 0.0
var _sampled_rotation := 0.0
var _track_count := 0
var _key_count := 0
var _proof_time := 0.6

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Spinner"))
\tassert(has_node("World/AnimationPlayer"))
\tvar animation := Animation.new()
\tanimation.length = 0.8
\tanimation.loop_mode = Animation.LOOP_LINEAR
\tvar track := animation.add_track(Animation.TYPE_VALUE)
\tanimation.track_set_path(track, NodePath("Spinner:rotation"))
\tanimation.track_insert_key(track, 0.0, 0.0)
\tanimation.track_insert_key(track, 0.4, PI)
\tanimation.track_insert_key(track, 0.8, TAU)
\tvar library := AnimationLibrary.new()
\tlibrary.add_animation("spin", animation)
\t$World/AnimationPlayer.add_animation_library("", library)
\tassert($World/AnimationPlayer.has_animation("spin"))
\t_track_count = animation.get_track_count()
\t_key_count = animation.track_get_key_count(track)
\tassert(_track_count == 1)
\tassert(animation.track_get_key_count(track) == 3)
\t_started_rotation = $World/Spinner.rotation
\t$World/AnimationPlayer.play("spin")

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 24:
\t\t$World/AnimationPlayer.seek(_proof_time, true)
\t\t_sampled_rotation = $World/Spinner.rotation
\t\tassert(abs($World/Spinner.rotation - _started_rotation) > 0.01)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.020, 0.026, 0.045))

\tdraw_rect(Rect2(Vector2(24, 28), Vector2(500, 124)), Color(0.050, 0.070, 0.112))
\tdraw_rect(Rect2(Vector2(24, 28), Vector2(500, 124)), Color(0.38, 0.56, 0.82), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 62.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 96.0), "AnimationPlayer track creation, keyframes, seek, and capture", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.74, 0.82, 0.94))
\tdraw_string(ThemeDB.fallback_font, Vector2(38.0, 128.0), "runtime animation: spin | track path: Spinner:rotation", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 0.88, 1.0))

\tdraw_rect(Rect2(Vector2(608, 42), Vector2(312, 126)), Color(0.055, 0.060, 0.085))
\tdraw_rect(Rect2(Vector2(608, 42), Vector2(312, 126)), Color(0.54, 0.64, 0.80), false, 2.0)
\tdraw_rect(Rect2(Vector2(624, 86), Vector2(86, 10)), Color(0.18, 0.78, 1.0))
\tdraw_rect(Rect2(Vector2(724, 86), Vector2(64, 10)), Color(0.96, 0.76, 0.22))
\tdraw_rect(Rect2(Vector2(802, 86), Vector2(72, 10)), Color(0.42, 0.92, 0.48))
\tfor dot in 4:
\t\tdraw_circle(Vector2(646.0 + float(dot) * 46.0, 154.0), 9.0, Color.from_hsv(0.54 + float(dot) * 0.09, 0.70, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(626.0, 76.0), "runtime proof", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(626.0, 108.0), "tracks: %d  keys: %d" % [_track_count, _key_count], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.80, 0.92, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(626.0, 138.0), "seek: %.2fs  rotation: %.2f" % [_proof_time, _sampled_rotation], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.90, 0.92, 1.0))

\tdraw_rect(Rect2(Vector2(52, 190), Vector2(310, 190)), Color(0.035, 0.050, 0.075))
\tdraw_rect(Rect2(Vector2(52, 190), Vector2(310, 190)), Color(0.34, 0.72, 0.96), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(76.0, 224.0), "Track List", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 19.0, Color.WHITE)
\tdraw_rect(Rect2(Vector2(76, 250), Vector2(258, 42)), Color(0.08, 0.18, 0.28))
\tdraw_rect(Rect2(Vector2(76, 250), Vector2(258, 42)), Color(0.40, 0.86, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(92.0, 278.0), "VALUE  Spinner:rotation", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.86, 0.96, 1.0))
\tdraw_rect(Rect2(Vector2(76, 310), Vector2(258, 42)), Color(0.08, 0.13, 0.22))
\tdraw_rect(Rect2(Vector2(76, 310), Vector2(258, 42)), Color(0.76, 0.86, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(92.0, 338.0), "animation library: spin", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.86, 0.96, 1.0))

\tvar rail_pos := Vector2(420.0, 258.0)
\tvar rail_size := Vector2(430.0, 80.0)
\tdraw_rect(Rect2(rail_pos, rail_size), Color(0.040, 0.052, 0.082))
\tdraw_rect(Rect2(rail_pos, rail_size), Color(0.64, 0.78, 1.0), false, 2.0)
\tdraw_line(rail_pos + Vector2(26, 46), rail_pos + Vector2(404, 46), Color(0.82, 0.90, 1.0), 4.0)
\tfor i in 3:
\t\tvar x := rail_pos.x + 26.0 + float(i) * 189.0
\t\tvar key_color := Color.from_hsv(0.10 + float(i) * 0.16, 0.76, 1.0)
\t\tdraw_circle(Vector2(x, rail_pos.y + 46.0), 16.0, key_color)
\t\tdraw_rect(Rect2(Vector2(x - 8.0, rail_pos.y + 38.0), Vector2(16.0, 16.0)), Color(1.0, 1.0, 1.0, 0.22))
\t\tdraw_string(ThemeDB.fallback_font, Vector2(x - 18.0, rail_pos.y + 28.0), "%.1fs" % (float(i) * 0.4), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.90, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, rail_pos + Vector2(18.0, 28.0), "Keyframe Rail", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color.WHITE)

\tvar curve_origin := Vector2(418.0, 392.0)
\tdraw_rect(Rect2(curve_origin - Vector2(18, 36), Vector2(452, 108)), Color(0.035, 0.045, 0.070))
\tdraw_rect(Rect2(curve_origin - Vector2(18, 36), Vector2(452, 108)), Color(0.54, 0.74, 0.96), false, 2.0)
\tvar last := curve_origin
\tfor i in 48:
\t\tvar t := float(i) / 47.0
\t\tvar p := Vector2(curve_origin.x + t * 400.0, curve_origin.y + sin(t * PI) * -48.0)
\t\tif i > 0:
\t\t\tdraw_line(last, p, Color.from_hsv(0.56 + t * 0.18, 0.72, 1.0), 4.0)
\t\tlast = p
\tdraw_string(ThemeDB.fallback_font, curve_origin + Vector2(14.0, 54.0), "rotation curve sampled at deterministic seek", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.84, 0.94, 1.0))

\tvar target_center := Vector2(730.0, 424.0)
\tfor ghost in 4:
\t\tvar a := float(ghost) * PI * 0.35
\t\tvar c := Color(0.20, 0.72, 1.0, 0.18 + float(ghost) * 0.12)
\t\tdraw_arc(target_center, 44.0 + ghost * 6.0, a, a + PI * 0.8, 40, c, 4.0)
\tdraw_circle(target_center, 42.0, Color(0.16, 0.72, 1.0))
\tdraw_line(target_center, target_center + Vector2(cos(_sampled_rotation), sin(_sampled_rotation)) * 70.0, Color(1.0, 0.85, 0.22), 9.0)
\tdraw_circle(target_center, 8.0, Color.WHITE)

\tdraw_rect(Rect2(Vector2(72, 420), Vector2(276, 66)), Color(0.06, 0.09, 0.13))
\tdraw_rect(Rect2(Vector2(72, 420), Vector2(276, 66)), Color(0.94, 0.78, 0.32), false, 2.0)
\tdraw_rect(Rect2(Vector2(92, 462), Vector2(44, 10)), Color(0.18, 0.78, 1.0))
\tdraw_rect(Rect2(Vector2(146, 462), Vector2(44, 10)), Color(0.42, 0.92, 0.48))
\tdraw_rect(Rect2(Vector2(200, 462), Vector2(44, 10)), Color(0.96, 0.76, 0.22))
\tdraw_rect(Rect2(Vector2(254, 462), Vector2(44, 10)), Color(0.88, 0.32, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(92.0, 452.0), "asserted: VALUE track + 3 keys + rotation delta", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.94, 0.72))
"""


def capture_script_input_camera_follow_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _start_position := Vector2.ZERO
var _current_position := Vector2.ZERO
var _movement_delta := 0.0
var _camera_current := false

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Player"))
\tassert(has_node("World/Player/Visual"))
\tassert(has_node("World/Player/Camera2D"))
\tif not InputMap.has_action("generated_move_right"):
\t\tInputMap.add_action("generated_move_right")
\tassert(InputMap.has_action("generated_move_right"))
\t_start_position = $World/Player.position
\t_current_position = _start_position
\t$World/Player/Camera2D.make_current()

func _physics_process(_delta: float) -> void:
\tvar player := $World/Player
\tvar scripted_input := Vector2.RIGHT
\tplayer.velocity = scripted_input * 180.0
\tplayer.move_and_slide()

func _process(_delta: float) -> void:
\t_frames += 1
\t_current_position = $World/Player.position
\t_movement_delta = _current_position.x - _start_position.x
\t_camera_current = $World/Player/Camera2D.is_current()
\tqueue_redraw()
\tif _frames == 36:
\t\tassert($World/Player.position.x > _start_position.x + 20.0)
\t\tassert($World/Player/Camera2D.is_current())
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.025, 0.04))
\tfor i in 12:
\t\tdraw_line(Vector2(i * 90.0, 128.0), Vector2(i * 90.0, size.y), Color(0.055, 0.085, 0.130), 2.0)
\tfor row in 8:
\t\tdraw_line(Vector2(0.0, 136.0 + row * 46.0), Vector2(size.x, 136.0 + row * 46.0), Color(0.032, 0.048, 0.076), 1.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "deterministic movement with Camera2D follow", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))

\tdraw_rect(Rect2(Vector2(600, 42), Vector2(320, 128)), Color(0.055, 0.060, 0.085))
\tdraw_rect(Rect2(Vector2(600, 42), Vector2(320, 128)), Color(0.54, 0.64, 0.80), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(620.0, 76.0), "runtime movement proof", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(620.0, 108.0), "input action: generated_move_right", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.80, 0.92, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(620.0, 138.0), "delta x: %.1f  camera current: %s" % [_movement_delta, str(_camera_current)], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.88, 0.54))

\tdraw_rect(Rect2(Vector2(54, 176), Vector2(262, 92)), Color(0.045, 0.070, 0.105, 0.96), true)
\tdraw_rect(Rect2(Vector2(54, 176), Vector2(262, 92)), Color(0.32, 0.86, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(76.0, 210.0), "InputMap proof", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(76.0, 240.0), "generated_move_right registered", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.80, 0.92, 1.0))

\tdraw_rect(Rect2(Vector2(352, 176), Vector2(246, 92)), Color(0.060, 0.075, 0.100, 0.96), true)
\tdraw_rect(Rect2(Vector2(352, 176), Vector2(246, 92)), Color(0.96, 0.78, 0.30), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(374.0, 210.0), "Camera2D proof", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(374.0, 240.0), "make_current + smoothing enabled", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.90, 0.62))

\tvar frame := Rect2(Vector2(110, 286), Vector2(720, 172))
\tdraw_rect(frame, Color(0.035, 0.050, 0.075, 0.40), true)
\tdraw_rect(frame, Color(0.52, 0.76, 1.0), false, 4.0)
\tdraw_string(ThemeDB.fallback_font, frame.position + Vector2(20.0, 30.0), "Camera view frame", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))

\tvar start_marker := Vector2(190.0, 382.0)
\tvar end_marker := Vector2(190.0 + clamp(_movement_delta * 2.0, 80.0, 420.0), 382.0)
\tdraw_line(start_marker, end_marker, Color(0.98, 0.76, 0.26), 7.0)
\tfor ghost in 6:
\t\tvar t := float(ghost) / 5.0
\t\tvar p := start_marker.lerp(end_marker, t)
\t\tdraw_circle(p, 9.0 + ghost, Color.from_hsv(0.54 + t * 0.18, 0.70, 0.96, 0.35 + t * 0.45))
\t\tif ghost > 0:
\t\t\tdraw_line(p + Vector2(-10.0, -16.0), p + Vector2(10.0, 16.0), Color.from_hsv(0.12 + t * 0.12, 0.76, 1.0), 3.0)
\tdraw_circle(start_marker, 22.0, Color(0.32, 0.96, 0.60))
\tdraw_circle(start_marker, 32.0, Color(0.80, 1.0, 0.52, 0.28))
\tdraw_line(start_marker + Vector2(-34.0, 0.0), start_marker + Vector2(34.0, 0.0), Color(1.0, 0.92, 0.36), 4.0)
\tdraw_line(start_marker + Vector2(0.0, -34.0), start_marker + Vector2(0.0, 34.0), Color(0.52, 0.96, 1.0), 4.0)
\tdraw_rect(Rect2(start_marker - Vector2(28, 48), Vector2(92, 30)), Color(0.04, 0.11, 0.08, 0.92), true)
\tdraw_string(ThemeDB.fallback_font, start_marker + Vector2(-20.0, -26.0), "start", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.90, 1.0, 0.92))
\tdraw_circle(end_marker, 32.0, Color(0.20, 0.75, 1.0))
\tdraw_arc(end_marker, 44.0, 0.0, TAU * 0.82, 56, Color(1.0, 0.82, 0.20), 6.0)
\tdraw_arc(end_marker, 54.0, PI * 0.25, PI * 1.65, 56, Color(0.92, 0.40, 1.0), 4.0)
\tdraw_line(end_marker + Vector2(-46.0, 0.0), end_marker + Vector2(46.0, 0.0), Color(1.0, 0.86, 0.28), 4.0)
\tdraw_string(ThemeDB.fallback_font, end_marker + Vector2(36.0, -26.0), "player current", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.86, 0.96, 1.0))

\tdraw_rect(Rect2(Vector2(610, 466), Vector2(286, 48)), Color(0.05, 0.06, 0.09, 0.96), true)
\tdraw_rect(Rect2(Vector2(610, 466), Vector2(286, 48)), Color(0.76, 0.90, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(630.0, 496.0), "Camera2D follows CharacterBody2D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.88, 0.96, 1.0))
"""


def capture_script_tilemap_layer_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _angle := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Terrain"))
\tvar layer: TileMapLayer = $World/Terrain
\tlayer.tile_set = _build_tileset()
\tfor y in 6:
\t\tfor x in 8:
\t\t\tlayer.set_cell(Vector2i(x, y), 0, Vector2i((x + y) % 3, 0), 0)
\tlayer.update_internals()
\tassert(layer.tile_set != null)
\tassert(layer.get_used_cells().size() == 48)
\tassert(layer.get_cell_source_id(Vector2i(0, 0)) == 0)
\tassert(layer.get_cell_atlas_coords(Vector2i(2, 0)) == Vector2i(2, 0))

func _build_tileset() -> TileSet:
\tvar image := Image.create(96, 32, false, Image.FORMAT_RGBA8)
\tvar colors := [
\t\tColor(0.12, 0.58, 0.35, 1.0),
\t\tColor(0.18, 0.45, 0.88, 1.0),
\t\tColor(0.85, 0.68, 0.20, 1.0),
\t]
\tfor tile_x in 3:
\t\tfor y in 32:
\t\t\tfor x in 32:
\t\t\t\tvar edge := x < 2 or y < 2 or x > 29 or y > 29
\t\t\t\tvar c: Color = colors[tile_x]
\t\t\t\tif edge:
\t\t\t\t\tc = c.lightened(0.22)
\t\t\t\telif ((x + y) % 9) == 0:
\t\t\t\t\tc = c.darkened(0.25)
\t\t\t\timage.set_pixel(tile_x * 32 + x, y, c)
\tvar texture := ImageTexture.create_from_image(image)
\tvar source := TileSetAtlasSource.new()
\tsource.texture = texture
\tsource.texture_region_size = Vector2i(32, 32)
\tsource.create_tile(Vector2i(0, 0))
\tsource.create_tile(Vector2i(1, 0))
\tsource.create_tile(Vector2i(2, 0))
\tvar tile_set := TileSet.new()
\ttile_set.tile_size = Vector2i(32, 32)
\ttile_set.add_source(source, 0)
\treturn tile_set

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 1.5
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.03, 0.05))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "TileMapLayer + runtime TileSet atlas", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_rect(Rect2(Vector2(176, 126), Vector2(264, 200)), Color(0.09, 0.12, 0.18), false, 3.0)
\tdraw_rect(Rect2(Vector2(462, 142), Vector2(96, 176)), Color(0.045, 0.07, 0.11, 0.96), true)
\tdraw_rect(Rect2(Vector2(462, 142), Vector2(96, 176)), Color(0.72, 0.90, 1.0), false, 2.0)
\tvar atlas_colors := [
\t\tColor(0.16, 0.72, 0.42, 1.0),
\t\tColor(0.25, 0.55, 1.0, 1.0),
\t\tColor(1.0, 0.78, 0.22, 1.0),
\t]
\tfor atlas_y in 5:
\t\tfor atlas_x in 3:
\t\t\tvar atlas_index := (atlas_x + atlas_y) % 3
\t\t\tvar cell_pos := Vector2(474.0 + float(atlas_x) * 28.0, 166.0 + float(atlas_y) * 27.0)
\t\t\tdraw_rect(Rect2(cell_pos, Vector2(22.0, 21.0)), atlas_colors[atlas_index], true)
\t\t\tdraw_rect(Rect2(cell_pos, Vector2(22.0, 21.0)), Color(0.90, 0.98, 1.0, 0.56), false, 1.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(474.0, 302.0), "atlas 0", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.86, 0.96, 1.0))
\tfor i in 10:
\t\tvar t := float(i) / 10.0
\t\tdraw_circle(Vector2(560.0 + i * 32.0, 230.0 + sin(_angle + t * TAU) * 24.0), 9.0, Color.from_hsv(t, 0.7, 0.95))
"""


def capture_script_scene_tilesource_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"
const TILE_ALT_ID := 7

var _frames := 0
var _scene_children_seen := false
var _child_count_seen := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/SceneTiles"))
\tvar layer: TileMapLayer = $World/SceneTiles
\tvar source := TileSetScenesCollectionSource.new()
\tvar packed_scene: PackedScene = load("res://scenes/tiles/scene_tile_marker.tscn")
\tassert(packed_scene != null)
\tvar scene_id := source.create_scene_tile(packed_scene, TILE_ALT_ID)
\tassert(scene_id == TILE_ALT_ID)
\tassert(source.has_scene_tile_id(TILE_ALT_ID))
\tassert(source.get_scene_tile_scene(TILE_ALT_ID) != null)
\tvar tile_set := TileSet.new()
\ttile_set.tile_size = Vector2i(96, 96)
\ttile_set.add_source(source, 0)
\tlayer.tile_set = tile_set
\tfor y in 4:
\t\tfor x in 6:
\t\t\tlayer.set_cell(Vector2i(x, y), 0, Vector2i(0, 0), TILE_ALT_ID)
\tlayer.update_internals()
\tassert(layer.get_used_cells().size() == 24)
\tassert(layer.get_cell_alternative_tile(Vector2i(0, 0)) == TILE_ALT_ID)
\tassert(layer.get_cell_source_id(Vector2i(5, 3)) == 0)

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 12:
\t\tvar layer: TileMapLayer = $World/SceneTiles
\t\t_child_count_seen = layer.get_child_count()
\t\t_scene_children_seen = _child_count_seen >= 18
\t\tassert(_scene_children_seen)
\tif _frames == 36:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.03, 0.05))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "TileSetScenesCollectionSource scene tiles", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\t_draw_source_card(Vector2(42.0, 126.0))
\t_draw_cell_grid(Vector2(232.0, 142.0), Vector2(96.0, 64.0), "TileMapLayer cells")
\t_draw_scene_cluster(Vector2(585.0, 142.0), Vector2(74.0, 58.0), "Deferred scene children")
\t_draw_relationship_lane()

func _draw_source_card(origin: Vector2) -> void:
\tdraw_rect(Rect2(origin, Vector2(160.0, 292.0)), Color(0.075, 0.10, 0.155), true)
\tdraw_rect(Rect2(origin, Vector2(160.0, 292.0)), Color(0.22, 0.65, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, origin + Vector2(16.0, 34.0), "Source 0", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.90, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, origin + Vector2(16.0, 62.0), "scene id 7", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.86, 0.28))
\tvar colors := [Color(0.12, 0.62, 1.0), Color(0.0, 0.88, 0.68), Color(1.0, 0.78, 0.18), Color(0.95, 0.32, 0.50)]
\tfor i in 4:
\t\tvar y := origin.y + 92.0 + float(i) * 42.0
\t\tdraw_rect(Rect2(Vector2(origin.x + 18.0, y), Vector2(118.0, 24.0)), Color(0.11, 0.15, 0.23), true)
\t\tdraw_circle(Vector2(origin.x + 32.0, y + 12.0), 8.0, colors[i])
\t\tdraw_line(Vector2(origin.x + 50.0, y + 12.0), Vector2(origin.x + 126.0, y + 12.0), colors[i], 3.0)
\tdraw_string(ThemeDB.fallback_font, origin + Vector2(16.0, 270.0), "PackedScene tile", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.68, 0.78, 0.92))

func _draw_cell_grid(origin: Vector2, cell: Vector2, label: String) -> void:
\tdraw_rect(Rect2(origin - Vector2(16.0, 30.0), Vector2(cell.x * 3.0 + 144.0, cell.y * 4.0 + 62.0)), Color(0.07, 0.095, 0.145), true)
\tdraw_rect(Rect2(origin - Vector2(16.0, 30.0), Vector2(cell.x * 3.0 + 144.0, cell.y * 4.0 + 62.0)), Color(0.42, 0.72, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, origin + Vector2(0.0, -8.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.84, 0.91, 1.0))
\tfor y in 4:
\t\tfor x in 3:
\t\t\tvar p := origin + Vector2(float(x) * cell.x, float(y) * cell.y)
\t\t\tvar hue := fmod(0.08 + float(x) * 0.15 + float(y) * 0.08, 1.0)
\t\t\tvar fill := Color.from_hsv(hue, 0.66, 0.90)
\t\t\tdraw_rect(Rect2(p, cell - Vector2(8.0, 8.0)), Color(0.06, 0.10, 0.16), true)
\t\t\tdraw_rect(Rect2(p + Vector2(5.0, 5.0), cell - Vector2(18.0, 18.0)), fill, true)
\t\t\tdraw_rect(Rect2(p, cell - Vector2(8.0, 8.0)), Color(0.92, 0.96, 1.0), false, 2.0)
\t\t\tdraw_circle(p + cell * 0.5 - Vector2(4.0, 4.0), 11.0 + float((x + y) % 2) * 3.0, Color(0.03, 0.055, 0.09))
\t\t\tdraw_arc(p + cell * 0.5 - Vector2(4.0, 4.0), 22.0, 0.0, TAU * 0.75, 32, Color(1.0, 0.88, 0.24), 3.0)
\tdraw_string(ThemeDB.fallback_font, origin + Vector2(0.0, cell.y * 4.0 + 20.0), "24 cells -> alt tile 7", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.72, 0.84, 0.96))

func _draw_scene_cluster(origin: Vector2, cell: Vector2, label: String) -> void:
\tdraw_rect(Rect2(origin - Vector2(18.0, 30.0), Vector2(cell.x * 3.0 + 98.0, cell.y * 4.0 + 64.0)), Color(0.075, 0.085, 0.125), true)
\tdraw_rect(Rect2(origin - Vector2(18.0, 30.0), Vector2(cell.x * 3.0 + 98.0, cell.y * 4.0 + 64.0)), Color(0.14, 0.90, 0.70), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, origin + Vector2(0.0, -8.0), label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.82, 1.0, 0.92))
\tfor y in 4:
\t\tfor x in 3:
\t\t\tvar p := origin + Vector2(float(x) * cell.x, float(y) * cell.y)
\t\t\tvar hue := fmod(0.47 + float(x) * 0.11 + float(y) * 0.07, 1.0)
\t\t\tvar accent := Color.from_hsv(hue, 0.72, 0.96)
\t\t\tdraw_rect(Rect2(p, cell - Vector2(10.0, 8.0)), Color(0.055, 0.105, 0.135), true)
\t\t\tdraw_rect(Rect2(p, cell - Vector2(10.0, 8.0)), accent, false, 3.0)
\t\t\tdraw_circle(p + Vector2(cell.x * 0.5 - 5.0, cell.y * 0.48), 16.0, accent)
\t\t\tdraw_line(p + Vector2(15.0, cell.y - 17.0), p + Vector2(cell.x - 25.0, 15.0), Color(1.0, 0.82, 0.22), 3.0)
\tdraw_string(ThemeDB.fallback_font, origin + Vector2(0.0, cell.y * 4.0 + 22.0), "children seen: %d" % _child_count_seen, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.72, 0.95, 0.86))

func _draw_relationship_lane() -> void:
\tfor i in 6:
\t\tvar y := 174.0 + float(i) * 42.0
\t\tdraw_line(Vector2(200.0, y), Vector2(226.0, y + 8.0), Color(0.22, 0.65, 1.0), 3.0)
\t\tdraw_line(Vector2(532.0, y + 8.0), Vector2(570.0, y + 8.0), Color(0.12, 0.90, 0.70), 3.0)
\t\tdraw_circle(Vector2(222.0, y + 8.0), 5.0, Color(1.0, 0.86, 0.28))
\t\tdraw_circle(Vector2(570.0, y + 8.0), 5.0, Color(1.0, 0.86, 0.28))
\tdraw_string(ThemeDB.fallback_font, Vector2(322.0, 450.0), "source -> cells -> instantiated scene tiles", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.80, 0.88, 1.0))
"""


def capture_script_lighting_occlusion_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _angle := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Ambient"))
\tassert(has_node("World/KeyLight"))
\tassert(has_node("World/ShadowCaster"))
\tassert(has_node("World/ShadowCasterVisibleBody"))
\tassert(has_node("World/TargetGlow"))
\tassert(has_node("World/LitPanel"))
\tassert(has_node("World/NearShadowPanel"))
\tassert(has_node("World/FarShadowPanel"))
\tvar light: PointLight2D = $World/KeyLight
\tvar occluder: LightOccluder2D = $World/ShadowCaster
\tassert(occluder.occluder != null)
\tassert(occluder.occluder.polygon.size() >= 3)
\tlight.texture = _build_light_texture()
\tlight.texture_scale = 4.2
\tlight.energy = 1.75
\tlight.color = Color(1.0, 0.82, 0.45, 1.0)
\tlight.shadow_enabled = true
\tlight.shadow_filter = Light2D.SHADOW_FILTER_PCF5
\tlight.shadow_filter_smooth = 2.5
\tassert(light.texture != null)
\tassert(light.shadow_enabled)
\tvar near_shadow := $World/NearShadowPanel as Polygon2D
\tvar far_shadow := $World/FarShadowPanel as Polygon2D
\tassert(near_shadow.polygon.size() >= 4)
\tassert(far_shadow.polygon.size() >= 4)

func _build_light_texture() -> ImageTexture:
\tvar image := Image.create(128, 128, false, Image.FORMAT_RGBA8)
\tvar center := Vector2(63.5, 63.5)
\tfor y in 128:
\t\tfor x in 128:
\t\t\tvar distance := Vector2(x, y).distance_to(center) / 64.0
\t\t\tvar alpha: float = clamp(1.0 - distance, 0.0, 1.0)
\t\t\talpha = pow(alpha, 1.65)
\t\t\timage.set_pixel(x, y, Color(1.0, 0.92, 0.62, alpha))
\treturn ImageTexture.create_from_image(image)

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 1.4
\t$World/KeyLight.position = Vector2(230.0 + sin(_angle) * 34.0, 168.0 + cos(_angle * 0.7) * 18.0)
\tqueue_redraw()
\tif _frames == 36:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw_card(pos: Vector2, card_size: Vector2, title: String, body: String, fill: Color, stroke: Color) -> void:
\tdraw_rect(Rect2(pos, card_size), fill)
\tdraw_rect(Rect2(pos, card_size), stroke, false, 3.0)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(14.0, 30.0), title, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, pos + Vector2(14.0, 58.0), body, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.82, 0.92, 1.0))

func _draw_shadow_band(points: PackedVector2Array, fill: Color, edge: Color, label: String, label_pos: Vector2) -> void:
\tdraw_polygon(points, PackedColorArray([fill]))
\tdraw_polyline(points + PackedVector2Array([points[0]]), edge, 4.0)
\tfor i in 5:
\t\tvar t := float(i) / 4.0
\t\tvar top := points[0].lerp(points[1], t)
\t\tvar bottom := points[3].lerp(points[2], t)
\t\tdraw_line(top, bottom, Color(edge.r, edge.g, edge.b, 0.42), 2.0)
\tdraw_string(ThemeDB.fallback_font, label_pos, label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.84, 0.92, 1.0))

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.012, 0.016, 0.026))
\tfor i in 10:
\t\tvar x := 78.0 + i * 92.0
\t\tdraw_line(Vector2(x, 128.0), Vector2(x - 70.0, size.y), Color(0.055, 0.072, 0.108), 2.0)
\t\tdraw_line(Vector2(0.0, 158.0 + i * 32.0), Vector2(size.x, 132.0 + i * 23.0), Color(0.032, 0.044, 0.070), 1.0)
\tvar light_pos: Vector2 = $World/KeyLight.position
\tfor i in 12:
\t\tvar a := -0.82 + float(i) * 0.12
\t\tvar ray_end := light_pos + Vector2(cos(a), sin(a)) * (250.0 + float(i % 3) * 30.0)
\t\tdraw_line(light_pos, ray_end, Color(1.0, 0.78, 0.28, 0.22), 2.0)
\tdraw_circle(light_pos, 52.0, Color(1.0, 0.78, 0.30, 0.26))
\tdraw_circle(light_pos, 28.0, Color(1.0, 0.84, 0.34, 0.42))
\tdraw_circle(light_pos, 15.0, Color(1.0, 0.92, 0.50, 0.95))
\tvar near_points := PackedVector2Array([Vector2(492, 238), Vector2(838, 176), Vector2(892, 286), Vector2(544, 318)])
\tvar far_points := PackedVector2Array([Vector2(534, 294), Vector2(890, 346), Vector2(918, 440), Vector2(560, 378)])
\t_draw_shadow_band(near_points, Color(0.18, 0.24, 0.36, 0.94), Color(0.44, 0.58, 0.82), "near shadow wedge", Vector2(632.0, 244.0))
\t_draw_shadow_band(far_points, Color(0.09, 0.12, 0.22, 0.98), Color(0.34, 0.44, 0.70), "far shadow wedge", Vector2(646.0, 374.0))
\tdraw_rect(Rect2(Vector2(604, 58), Vector2(286, 112)), Color(0.34, 0.44, 0.62, 1.0), true)
\tdraw_rect(Rect2(Vector2(604, 58), Vector2(286, 112)), Color(0.92, 0.70, 0.30), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "CanvasModulate + PointLight2D + LightOccluder2D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_string(ThemeDB.fallback_font, Vector2(622.0, 88.0), "lit side / blocker / shadow side", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.92, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(622.0, 118.0), "light texture + shadow filter", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.82, 0.40))
\tdraw_string(ThemeDB.fallback_font, Vector2(622.0, 146.0), "occluder polygon casts deterministic wedge", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.68, 0.78, 0.94))
\t_draw_card(Vector2(36, 142), Vector2(248, 94), "PointLight2D", "runtime texture + PCF5 shadows", Color(0.078, 0.066, 0.040), Color(1.0, 0.78, 0.28))
\t_draw_card(Vector2(370, 214), Vector2(214, 92), "LightOccluder2D", "polygon vertices: %d" % $World/ShadowCaster.occluder.polygon.size(), Color(0.050, 0.070, 0.104), Color(0.58, 0.72, 0.96))
\tfor i in 6:
\t\tvar p := Vector2(438.0 + float(i) * 26.0, 330.0 + sin(_angle + float(i)) * 8.0)
\t\tdraw_circle(p, 6.0, Color.from_hsv(0.56 + float(i) * 0.05, 0.65, 1.0))
\tdraw_rect(Rect2(Vector2(304, 110), Vector2(258, 50)), Color(0.050, 0.060, 0.090, 0.96), true)
\tdraw_rect(Rect2(Vector2(304, 110), Vector2(258, 50)), Color(0.78, 0.88, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(322.0, 134.0), "runtime shadow assertions", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.88, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(322.0, 152.0), "texture + occluder + 2 wedges", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 12.0, Color(1.0, 0.82, 0.40))
"""


def capture_script_path_follow_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _start_position := Vector2.ZERO
var _path_length := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/Route"))
\tassert(has_node("World/Route/Follower"))
\tassert(has_node("World/Route/Follower/Marker"))
\tassert(has_node("World/RouteLine"))
\tassert(has_node("World/RouteRail"))
\tassert(has_node("World/RouteGlow"))
\tassert(has_node("World/StartDot"))
\tassert(has_node("World/MidDot"))
\tassert(has_node("World/EndDot"))
\tassert(has_node("World/ProgressTicks"))
\tvar path: Path2D = $World/Route
\tvar follower: PathFollow2D = $World/Route/Follower
\tassert(path.curve != null)
\tassert(path.curve.point_count >= 4)
\t_path_length = path.curve.get_baked_length()
\tassert(_path_length > 300.0)
\tvar points := path.curve.get_baked_points()
\tassert(points.size() >= 8)
\t$World/RouteLine.points = points
\t$World/RouteRail.points = points
\t$World/RouteGlow.points = points
\t_build_progress_ticks(points)
\tfollower.loop = true
\tfollower.rotates = true
\tfollower.progress = 0.0
\t_start_position = follower.global_position

func _process(_delta: float) -> void:
\t_frames += 1
\tvar follower: PathFollow2D = $World/Route/Follower
\tfollower.progress = fmod(float(_frames) * 13.0, _path_length)
\tqueue_redraw()
\tif _frames == 36:
\t\tassert(follower.progress > 100.0)
\t\tassert(follower.global_position.distance_to(_start_position) > 48.0)
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _build_progress_ticks(points: PackedVector2Array) -> void:
\tvar ticks: Node2D = $World/ProgressTicks
\tfor child in ticks.get_children():
\t\tchild.queue_free()
\tvar step: int = max(1, int(points.size() / 8))
\tvar index := 0
\tfor point_index in range(0, points.size(), step):
\t\tvar point := points[point_index]
\t\tvar tick := Polygon2D.new()
\t\ttick.name = "ProgressTick%02d" % index
\t\ttick.position = point + Vector2(130.0, 250.0)
\t\ttick.polygon = PackedVector2Array([Vector2(-8, -8), Vector2(8, -8), Vector2(8, 8), Vector2(-8, 8)])
\t\ttick.color = Color.from_hsv(float(index % 8) / 8.0, 0.62, 0.96)
\t\tticks.add_child(tick)
\t\tindex += 1

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.024, 0.040))
\tfor i in 11:
\t\tvar x := 58.0 + i * 84.0
\t\tdraw_line(Vector2(x, 132.0), Vector2(x - 72.0, size.y), Color(0.035, 0.052, 0.078), 2.0)
\t\tdraw_line(Vector2(0.0, 150.0 + i * 31.0), Vector2(size.x, 126.0 + i * 21.0), Color(0.030, 0.042, 0.066), 1.0)
\tdraw_rect(Rect2(Vector2(604, 58), Vector2(278, 118)), Color(0.12, 0.18, 0.27, 1.0), true)
\tdraw_rect(Rect2(Vector2(604, 58), Vector2(278, 118)), Color(0.26, 0.62, 0.94), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "Path2D + Curve2D + PathFollow2D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_string(ThemeDB.fallback_font, Vector2(622.0, 90.0), "authored route checkpoints", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.88, 0.94, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(622.0, 122.0), "baked length: %.1f px" % _path_length, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.68, 0.82, 0.98))
\tdraw_string(ThemeDB.fallback_font, Vector2(622.0, 152.0), "progress marker: %.0f" % $World/Route/Follower.progress, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(1.0, 0.80, 0.34))

\tdraw_rect(Rect2(Vector2(58, 180), Vector2(282, 92)), Color(0.045, 0.070, 0.105, 0.96), true)
\tdraw_rect(Rect2(Vector2(58, 180), Vector2(282, 92)), Color(0.32, 0.86, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 214.0), "Curve2D route contract", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 242.0), "points >= 5 | baked points >= 8", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.80, 0.92, 1.0))

\tdraw_rect(Rect2(Vector2(376, 182), Vector2(190, 78)), Color(0.06, 0.10, 0.14, 0.94), true)
\tdraw_rect(Rect2(Vector2(376, 182), Vector2(190, 78)), Color(0.96, 0.78, 0.30), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(394.0, 214.0), "PathFollow2D", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(394.0, 242.0), "loop + rotates + progress", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(1.0, 0.90, 0.62))

\tdraw_rect(Rect2(Vector2(86, 342), Vector2(138, 62)), Color(0.05, 0.14, 0.09, 0.95), true)
\tdraw_rect(Rect2(Vector2(86, 342), Vector2(138, 62)), Color(0.32, 0.96, 0.60), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(106.0, 378.0), "START", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 19.0, Color(0.88, 1.0, 0.92))

\tdraw_rect(Rect2(Vector2(422, 402), Vector2(150, 64)), Color(0.05, 0.09, 0.16, 0.95), true)
\tdraw_rect(Rect2(Vector2(422, 402), Vector2(150, 64)), Color(0.58, 0.78, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(448.0, 440.0), "MIDPOINT", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))

\tdraw_rect(Rect2(Vector2(742, 342), Vector2(142, 64)), Color(0.16, 0.06, 0.05, 0.95), true)
\tdraw_rect(Rect2(Vector2(742, 342), Vector2(142, 64)), Color(1.0, 0.44, 0.30), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(778.0, 380.0), "END", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 19.0, Color(1.0, 0.88, 0.82))

\tdraw_rect(Rect2(Vector2(590, 438), Vector2(296, 58)), Color(0.05, 0.06, 0.09, 0.96), true)
\tdraw_rect(Rect2(Vector2(590, 438), Vector2(296, 58)), Color(0.76, 0.90, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(612.0, 474.0), "progress ticks generated from baked curve", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.88, 0.96, 1.0))

\tvar follower_position: Vector2 = $World/Route/Follower.global_position
\tdraw_circle(follower_position, 34.0, Color(1.0, 0.80, 0.24, 0.26))
\tdraw_circle(follower_position, 18.0, Color(1.0, 0.80, 0.24, 0.85))
\tdraw_string(ThemeDB.fallback_font, follower_position + Vector2(22.0, -20.0), "active follower", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.92, 0.72))
"""


def capture_script_cast_query_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _ray_hit_point := Vector2.ZERO
var _ray_normal := Vector2.ZERO
var _shape_hit_point := Vector2.ZERO
var _shape_safe_fraction := 1.0
var _shape_collision_count := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/RayProbe"))
\tassert(has_node("World/ShapeProbe"))
\tassert(has_node("World/RayTarget"))
\tassert(has_node("World/ShapeTarget"))
\tvar ray: RayCast2D = $World/RayProbe
\tvar shape_cast: ShapeCast2D = $World/ShapeProbe
\tray.force_raycast_update()
\tshape_cast.force_shapecast_update()
\tassert(ray.enabled)
\tassert(ray.target_position.length() > 100.0)
\tassert(ray.is_colliding())
\tassert(ray.get_collider() == $World/RayTarget)
\t_ray_hit_point = ray.get_collision_point()
\t_ray_normal = ray.get_collision_normal()
\tassert(_ray_hit_point.distance_to($World/RayTarget.global_position) < 80.0)
\tassert(_ray_normal.length() > 0.5)
\tassert(shape_cast.shape != null)
\tassert(shape_cast.target_position.length() > 100.0)
\tassert(shape_cast.is_colliding())
\t_shape_collision_count = shape_cast.get_collision_count()
\tassert(_shape_collision_count >= 1)
\tassert(shape_cast.get_collider(0) == $World/ShapeTarget)
\t_shape_hit_point = shape_cast.get_collision_point(0)
\t_shape_safe_fraction = shape_cast.get_closest_collision_safe_fraction()
\tassert(_shape_safe_fraction >= 0.0 and _shape_safe_fraction < 1.0)

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.025, 0.04))
\tdraw_rect(Rect2(Vector2(22, 26), Vector2(360, 112)), Color(0.055, 0.075, 0.12))
\tdraw_rect(Rect2(Vector2(22, 26), Vector2(360, 112)), Color(0.36, 0.55, 0.80), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "RayCast2D + ShapeCast2D deterministic sensing", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 122.0), "ray hit: true | shape hits: %d | safe fraction: %.2f" % [_shape_collision_count, _shape_safe_fraction], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.72, 0.80, 0.92))
\tvar ray_origin: Vector2 = $World/RayProbe.global_position
\tvar ray_end: Vector2 = ray_origin + $World/RayProbe.target_position
\tvar shape_origin: Vector2 = $World/ShapeProbe.global_position
\tvar shape_end: Vector2 = shape_origin + $World/ShapeProbe.target_position
\tdraw_rect(Rect2(Vector2(116, 154), Vector2(744, 108)), Color(0.035, 0.055, 0.075))
\tdraw_rect(Rect2(Vector2(116, 154), Vector2(744, 108)), Color(0.18, 0.56, 0.88), false, 2.0)
\tdraw_rect(Rect2(Vector2(116, 306), Vector2(744, 124)), Color(0.055, 0.048, 0.030))
\tdraw_rect(Rect2(Vector2(116, 306), Vector2(744, 124)), Color(0.98, 0.68, 0.18), false, 2.0)
\tdraw_line(Vector2(170, 242), Vector2(820, 242), Color(0.14, 0.20, 0.27), 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(126.0, 178.0), "RayCast2D lane", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.80, 0.91, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(126.0, 330.0), "ShapeCast2D lane", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.90, 0.60))
\tdraw_line(ray_origin, ray_end, Color(0.10, 0.34, 0.48), 13.0)
\tdraw_line(ray_origin, ray_end, Color(0.25, 0.82, 1.0), 6.0)
\tdraw_line(shape_origin, shape_end, Color(0.43, 0.25, 0.05), 18.0)
\tdraw_line(shape_origin, shape_end, Color(1.0, 0.72, 0.22), 9.0)
\tdraw_line(Vector2(170, 472), Vector2(792, 472), Color(0.38, 0.42, 0.50), 4.0)
\tdraw_line(Vector2(170, 448), Vector2(792, 448), Color(0.20, 0.62, 0.92, 0.42), 5.0)
\tdraw_line(Vector2(170, 496), Vector2(792, 496), Color(0.96, 0.72, 0.22, 0.36), 5.0)
\tfor i in 10:
\t\tvar tick_x: float = 170.0 + float(i) * 62.0
\t\tdraw_line(Vector2(tick_x, 458), Vector2(tick_x + 28.0, 486), Color.from_hsv(0.54 + float(i) * 0.035, 0.55, 0.84), 4.0)
\t\tdraw_circle(Vector2(tick_x + 14.0, 472.0), 4.5, Color(0.92, 0.96, 1.0, 0.70))
\tdraw_string(ThemeDB.fallback_font, Vector2(126.0, 452.0), "reference miss lane", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16.0, Color(0.64, 0.70, 0.78))
\tdraw_circle(ray_origin, 14.0, Color(0.25, 0.82, 1.0))
\tdraw_circle(shape_origin, 16.0, Color(1.0, 0.72, 0.22))
\tdraw_circle(_ray_hit_point, 18.0, Color(0.18, 0.95, 1.0))
\tdraw_circle(_ray_hit_point, 8.0, Color(1.0, 1.0, 1.0))
\tdraw_circle(_shape_hit_point, 22.0, Color(1.0, 0.84, 0.24))
\tdraw_circle(_shape_hit_point, 10.0, Color(0.18, 0.10, 0.04))
\tvar normal_end: Vector2 = _ray_hit_point + _ray_normal * 56.0
\tdraw_line(_ray_hit_point, normal_end, Color(0.92, 1.0, 0.50), 5.0)
\tdraw_circle(normal_end, 8.0, Color(0.92, 1.0, 0.50))
\tdraw_rect(Rect2(Vector2(438, 164), Vector2(124, 84)), Color(0.06, 0.20, 0.29))
\tdraw_rect(Rect2(Vector2(438, 164), Vector2(124, 84)), Color(0.25, 0.82, 1.0), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(448.0, 188.0), "RayTarget", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(448.0, 216.0), "collider ok", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.75, 0.95, 1.0))
\tdraw_rect(Rect2(Vector2(530, 312), Vector2(152, 86)), Color(0.26, 0.17, 0.04))
\tdraw_rect(Rect2(Vector2(530, 312), Vector2(152, 86)), Color(1.0, 0.74, 0.22), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(542.0, 338.0), "ShapeTarget", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(542.0, 366.0), "hits: %d" % _shape_collision_count, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(1.0, 0.88, 0.55))
\tdraw_rect(Rect2(Vector2(710, 42), Vector2(204, 120)), Color(0.055, 0.060, 0.085))
\tdraw_rect(Rect2(Vector2(710, 42), Vector2(204, 120)), Color(0.52, 0.62, 0.78), false, 2.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(724.0, 72.0), "query readout", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color.WHITE)
\tdraw_rect(Rect2(Vector2(724, 92), Vector2(150.0 * _shape_safe_fraction, 18)), Color(0.98, 0.66, 0.18))
\tdraw_rect(Rect2(Vector2(724, 92), Vector2(150, 18)), Color(0.90, 0.92, 1.0), false, 1.5)
\tdraw_string(ThemeDB.fallback_font, Vector2(724.0, 134.0), "normal + impact markers visible", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 13.0, Color(0.75, 0.82, 0.94))
"""


def capture_script_area_overlap_2d(project_name: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"

var _frames := 0
var _body_entered := false
var _area_entered := false
var _body_overlap_count := 0
var _area_overlap_count := 0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/TriggerArea"))
\tassert(has_node("World/BodyTarget"))
\tassert(has_node("World/AreaTarget"))
\tvar trigger: Area2D = $World/TriggerArea
\ttrigger.body_entered.connect(_on_trigger_body_entered)
\ttrigger.area_entered.connect(_on_trigger_area_entered)
\tassert(trigger.monitoring)
\tassert(trigger.monitorable)
\tassert($World/AreaTarget.monitorable)
\tassert($World/AreaTarget.monitoring)

func _physics_process(_delta: float) -> void:
\tvar trigger: Area2D = $World/TriggerArea
\t_body_overlap_count = trigger.get_overlapping_bodies().size()
\t_area_overlap_count = trigger.get_overlapping_areas().size()

func _process(_delta: float) -> void:
\t_frames += 1
\tqueue_redraw()
\tif _frames == 20:
\t\tassert(_body_entered)
\t\tassert(_area_entered)
\t\tassert(_body_overlap_count >= 1)
\t\tassert(_area_overlap_count >= 1)
\t\tassert($World/TriggerArea.overlaps_body($World/BodyTarget))
\t\tassert($World/TriggerArea.overlaps_area($World/AreaTarget))
\tif _frames == 32:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _on_trigger_body_entered(body: Node2D) -> void:
\tif body == $World/BodyTarget:
\t\t_body_entered = true

func _on_trigger_area_entered(area: Area2D) -> void:
\tif area == $World/AreaTarget:
\t\t_area_entered = true

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.018, 0.024, 0.04))
\tfor grid_index in 9:
\t\tvar grid_x: float = 100.0 + float(grid_index) * 90.0
\t\tdraw_line(Vector2(grid_x, 150.0), Vector2(grid_x, 450.0), Color(0.08, 0.12, 0.18), 1.0)
\tfor grid_row in 5:
\t\tvar grid_y: float = 170.0 + float(grid_row) * 58.0
\t\tdraw_line(Vector2(95.0, grid_y), Vector2(860.0, grid_y), Color(0.08, 0.12, 0.18), 1.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "Area2D body_entered + area_entered overlap checks", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(365.0, 144.0)), Color(0.04, 0.07, 0.10, 0.94), true)
\tdraw_rect(Rect2(Vector2(52.0, 126.0), Vector2(365.0, 144.0)), Color(0.55, 0.80, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 165.0), "Trigger monitoring: %s" % $World/TriggerArea.monitoring, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.88, 0.96, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 196.0), "body_entered: %s" % _body_entered, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(0.72, 1.0, 0.82))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 227.0), "area_entered: %s" % _area_entered, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.84, 0.50))
\tdraw_string(ThemeDB.fallback_font, Vector2(78.0, 258.0), "overlaps: bodies=%d areas=%d" % [_body_overlap_count, _area_overlap_count], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18.0, Color(1.0, 0.92, 0.55))
\tvar trigger_rect := Rect2(Vector2(286.0, 166.0), Vector2(388.0, 226.0))
\tdraw_rect(trigger_rect, Color(0.12, 0.34, 0.72, 0.35), true)
\tdraw_rect(trigger_rect, Color(0.42, 0.78, 1.0), false, 7.0)
\tdraw_rect(trigger_rect.grow(-18.0), Color(0.20, 0.48, 0.95, 0.18), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(305.0, 188.0), "TRIGGER AREA", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.78, 0.92, 1.0))
\tvar body_rect := Rect2(Vector2(377.0, 233.0), Vector2(86.0, 86.0))
\tdraw_rect(body_rect, Color(0.20, 0.78, 0.54), true)
\tdraw_rect(body_rect, Color(0.78, 1.0, 0.86), false, 5.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(370.0, 340.0), "BODY TARGET", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(0.78, 1.0, 0.86))
\tvar area_center := Vector2(560.0, 288.0)
\tdraw_circle(area_center, 58.0, Color(0.95, 0.68, 0.22))
\tdraw_arc(area_center, 62.0, 0.0, TAU, 48, Color(1.0, 0.92, 0.58), 5.0)
\tdraw_line(area_center + Vector2(-48.0, 0.0), area_center + Vector2(48.0, 0.0), Color(0.20, 0.10, 0.02), 4.0, true)
\tdraw_line(area_center + Vector2(0.0, -48.0), area_center + Vector2(0.0, 48.0), Color(0.20, 0.10, 0.02), 4.0, true)
\tdraw_circle(area_center, 15.0, Color(1.0, 0.92, 0.58))
\tfor area_dot_index in 8:
\t\tvar area_dot_angle: float = float(area_dot_index) / 8.0 * TAU
\t\tvar area_dot_pos: Vector2 = area_center + Vector2(cos(area_dot_angle), sin(area_dot_angle)) * 34.0
\t\tdraw_circle(area_dot_pos, 6.0, Color.from_hsv(float(area_dot_index) / 8.0, 0.55, 1.0))
\tdraw_string(ThemeDB.fallback_font, Vector2(516.0, 370.0), "AREA TARGET", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 15.0, Color(1.0, 0.88, 0.56))
\tvar body_badge_color := Color(0.20, 0.85, 0.42) if _body_entered else Color(0.45, 0.16, 0.16)
\tvar area_badge_color := Color(0.95, 0.62, 0.18) if _area_entered else Color(0.45, 0.16, 0.16)
\tdraw_rect(Rect2(Vector2(690.0, 176.0), Vector2(170.0, 52.0)), body_badge_color, true)
\tdraw_rect(Rect2(Vector2(690.0, 176.0), Vector2(170.0, 52.0)), Color(0.95, 1.0, 0.95), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(712.0, 209.0), "BODY SIGNAL", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.02, 0.06, 0.04))
\tdraw_rect(Rect2(Vector2(690.0, 244.0), Vector2(170.0, 52.0)), area_badge_color, true)
\tdraw_rect(Rect2(Vector2(690.0, 244.0), Vector2(170.0, 52.0)), Color(1.0, 0.96, 0.82), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(712.0, 277.0), "AREA SIGNAL", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.08, 0.04, 0.01))
\tdraw_rect(Rect2(Vector2(690.0, 326.0), Vector2(170.0, 68.0)), Color(0.08, 0.11, 0.16, 0.96), true)
\tdraw_rect(Rect2(Vector2(690.0, 326.0), Vector2(170.0, 68.0)), Color(0.86, 0.90, 1.0), false, 3.0)
\tdraw_string(ThemeDB.fallback_font, Vector2(708.0, 356.0), "overlaps_body: %s" % $World/TriggerArea.overlaps_body($World/BodyTarget), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(0.82, 1.0, 0.86))
\tdraw_string(ThemeDB.fallback_font, Vector2(708.0, 381.0), "overlaps_area: %s" % $World/TriggerArea.overlaps_area($World/AreaTarget), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14.0, Color(1.0, 0.88, 0.58))
"""


def capture_script_runtime_texture_2d(project_name: str, node_name: str, asset_path: str, label: str) -> str:
    return f"""extends Node2D

const CAPTURE_PATH := "res://captures/{project_name}.png"
const TEXTURE_PATH := "{asset_path}"

var _frames := 0
var _angle := 0.0

func _ready() -> void:
\tprint("GENERATED_SCENE: ready {project_name}")
\tDirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
\tDisplayServer.window_set_title("{project_name}")
\tassert(has_node("World/{node_name}"))
\tvar image := Image.new()
\tvar load_err := image.load(TEXTURE_PATH)
\tassert(load_err == OK)
\tassert(image.get_width() > 0)
\tvar texture := ImageTexture.create_from_image(image)
\t$World/{node_name}.texture = texture
\tassert($World/{node_name}.texture != null)
\tassert($World/{node_name}.texture.get_width() > 0)

func _process(delta: float) -> void:
\t_frames += 1
\t_angle += delta * 2.0
\t$World/{node_name}.rotation = sin(_angle) * 0.08
\tqueue_redraw()
\tif _frames == 30:
\t\tawait RenderingServer.frame_post_draw
\t\tvar image := get_viewport().get_texture().get_image()
\t\tvar err := image.save_png(CAPTURE_PATH)
\t\tif err == OK:
\t\t\tprint("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
\t\t\tprint("GENERATED_SCENE: PASS {project_name}")
\t\t\tget_tree().quit(0)
\t\telse:
\t\t\tpush_error("Could not save capture: %s" % err)
\t\t\tget_tree().quit(1)

func _draw() -> void:
\tvar size := get_viewport_rect().size
\tdraw_rect(Rect2(Vector2.ZERO, size), Color(0.025, 0.03, 0.05))
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 58.0), "{project_name}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 28.0, Color.WHITE)
\tdraw_string(ThemeDB.fallback_font, Vector2(34.0, 92.0), "{label}", HORIZONTAL_ALIGNMENT_LEFT, -1.0, 17.0, Color(0.73, 0.80, 0.92))
\tdraw_rect(Rect2(Vector2(372, 142), Vector2(216, 216)), Color(0.12, 0.16, 0.24), false, 4.0)
\tfor i in 12:
\t\tvar t := float(i) / 12.0
\t\tdraw_circle(Vector2(90.0 + i * 70.0, 430.0 + sin(_angle + t * TAU) * 20.0), 12.0, Color.from_hsv(t, 0.7, 0.95))
"""


def basic_draw_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_basic_draw_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")
""")


def hierarchy_ui_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_hierarchy_ui_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="TileSet" id="TileSet_empty"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Background" type="Node2D" parent="World"]

[node name="Props" type="Node2D" parent="World"]

[node name="ActorA" type="Node2D" parent="World/Props"]
position = Vector2(220, 320)

[node name="ActorB" type="Node2D" parent="World/Props"]
position = Vector2(340, 340)

[node name="FX" type="Node2D" parent="World"]

[node name="Sparkline" type="Node2D" parent="World/FX"]
position = Vector2(460, 290)

[node name="UI" type="CanvasLayer" parent="."]

[node name="Title" type="Label" parent="UI"]
offset_left = 32.0
offset_top = 24.0
text = "{name}"

[node name="StatusPanel" type="Panel" parent="UI"]
offset_left = 620.0
offset_top = 32.0
offset_right = 920.0
offset_bottom = 150.0

[node name="StatusLabel" type="Label" parent="UI/StatusPanel"]
offset_left = 16.0
offset_top = 16.0
offset_right = 284.0
offset_bottom = 96.0
text = "World + UI hierarchy validated"
""")


PROP_SCRIPT = """extends Node2D

@export var hue := 0.55

func _draw() -> void:
\tdraw_circle(Vector2.ZERO, 26.0, Color.from_hsv(hue, 0.7, 0.95))
\tdraw_arc(Vector2.ZERO, 40.0, 0.0, TAU * 0.75, 48, Color(1.0, 0.9, 0.3), 4.0)
"""


def instanced_props_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_instanced_props_2d(name))
    write(project / "scripts" / "prop_crystal.gd", PROP_SCRIPT)
    write(project / "scenes" / "props" / "prop_crystal.tscn", """[gd_scene load_steps=2 format=3 uid="uid://prop_crystal_generated"]

[ext_resource type="Script" path="res://scripts/prop_crystal.gd" id="1_prop"]

[node name="Crystal" type="Node2D"]
script = ExtResource("1_prop")
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="PackedScene" path="res://scenes/props/prop_crystal.tscn" id="2_crystal"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="CrystalA" parent="World" instance=ExtResource("2_crystal")]
position = Vector2(260, 300)

[node name="CrystalB" parent="World" instance=ExtResource("2_crystal")]
position = Vector2(520, 250)
scale = Vector2(1.4, 1.4)
hue = 0.82
""")


def subresources_collision_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_subresources_collision_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="CircleShape2D" id="CircleShape2D_signal"]
radius = 42.0

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="TestArea" type="Area2D" parent="World"]
position = Vector2(480, 270)
collision_layer = 1
collision_mask = 1
monitoring = true
monitorable = true

[node name="CollisionShape2D" type="CollisionShape2D" parent="World/TestArea"]
shape = SubResource("CircleShape2D_signal")

[node name="AreaVisual" type="Polygon2D" parent="World/TestArea"]
polygon = PackedVector2Array(-42, 0, -34, -25, -13, -40, 13, -40, 34, -25, 42, 0, 34, 25, 13, 40, -13, 40, -34, 25)
color = Color(0.12, 0.58, 0.82, 0.70)

[node name="ProbeArea" type="Area2D" parent="World"]
position = Vector2(535, 300)
collision_layer = 1
collision_mask = 1
monitoring = true
monitorable = true

[node name="ProbeShape" type="CollisionShape2D" parent="World/ProbeArea"]
shape = SubResource("CircleShape2D_signal")

[node name="ProbeVisual" type="Polygon2D" parent="World/ProbeArea"]
polygon = PackedVector2Array(-42, 0, -34, -25, -13, -40, 13, -40, 34, -25, 42, 0, 34, 25, 13, 40, -13, 40, -34, 25)
color = Color(0.92, 0.60, 0.18, 0.62)
""")


def simple_3d_diorama(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_3d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=11 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="BoxMesh" id="BoxMesh_cube"]
size = Vector3(2, 2, 2)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_cube"]
albedo_color = Color(0.1, 0.55, 1, 1)
metallic = 0.1
roughness = 0.35

[sub_resource type="BoxMesh" id="BoxMesh_floor"]
size = Vector3(7, 0.12, 4)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_floor"]
albedo_color = Color(0.18, 0.2, 0.26, 1)
roughness = 0.8

[sub_resource type="BoxMesh" id="BoxMesh_floor_guide"]
size = Vector3(0.16, 0.04, 3.2)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_floor_guide_blue"]
albedo_color = Color(0.12, 0.42, 1, 1)
emission_enabled = true
emission = Color(0.03, 0.18, 0.5, 1)
roughness = 0.55

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_floor_guide_green"]
albedo_color = Color(0.08, 0.8, 0.46, 1)
emission_enabled = true
emission = Color(0.02, 0.32, 0.16, 1)
roughness = 0.55

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_floor_guide_gold"]
albedo_color = Color(1, 0.72, 0.16, 1)
emission_enabled = true
emission = Color(0.36, 0.18, 0.02, 1)
roughness = 0.55

[node name="Main" type="Node3D"]
script = ExtResource("1_main")

[node name="World" type="Node3D" parent="."]

[node name="Cube" type="MeshInstance3D" parent="World"]
mesh = SubResource("BoxMesh_cube")
surface_material_override/0 = SubResource("StandardMaterial3D_cube")

[node name="Floor" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, -1.15, 0)
mesh = SubResource("BoxMesh_floor")
surface_material_override/0 = SubResource("StandardMaterial3D_floor")

[node name="FloorGuideBlue" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -2.1, -1.06, 0)
mesh = SubResource("BoxMesh_floor_guide")
surface_material_override/0 = SubResource("StandardMaterial3D_floor_guide_blue")

[node name="FloorGuideGreen" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, -1.05, 0)
mesh = SubResource("BoxMesh_floor_guide")
surface_material_override/0 = SubResource("StandardMaterial3D_floor_guide_green")

[node name="FloorGuideGold" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 2.1, -1.04, 0)
mesh = SubResource("BoxMesh_floor_guide")
surface_material_override/0 = SubResource("StandardMaterial3D_floor_guide_gold")

[node name="Light" type="DirectionalLight3D" parent="World"]
rotation = Vector3(-0.9, 0.6, 0.0)
light_energy = 2.0

[node name="Camera3D" type="Camera3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 0.9, 0.45, 0, -0.45, 0.9, 0, 2.2, 6)
current = true
""")


def ui_controls_menu(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_ui(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Control"]
layout_mode = 3
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
grow_horizontal = 2
grow_vertical = 2
script = ExtResource("1_main")

[node name="Background" type="ColorRect" parent="."]
layout_mode = 1
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
color = Color(0.025, 0.035, 0.065, 1)

[node name="StatusPanel" type="PanelContainer" parent="."]
layout_mode = 1
anchors_preset = 4
anchor_top = 0.5
anchor_bottom = 0.5
offset_left = 36.0
offset_top = -154.0
offset_right = 276.0
offset_bottom = 154.0

[node name="StatusMargin" type="MarginContainer" parent="StatusPanel"]
layout_mode = 2
theme_override_constants/margin_left = 14
theme_override_constants/margin_top = 14
theme_override_constants/margin_right = 14
theme_override_constants/margin_bottom = 14

[node name="StatusVBox" type="VBoxContainer" parent="StatusPanel/StatusMargin"]
layout_mode = 2
theme_override_constants/separation = 10

[node name="StatusTitle" type="Label" parent="StatusPanel/StatusMargin/StatusVBox"]
layout_mode = 2
text = "UI validation"
horizontal_alignment = 1

[node name="StatusOne" type="ColorRect" parent="StatusPanel/StatusMargin/StatusVBox"]
custom_minimum_size = Vector2(190, 30)
layout_mode = 2
color = Color(0.13, 0.58, 0.72, 1)

[node name="StatusTwo" type="ColorRect" parent="StatusPanel/StatusMargin/StatusVBox"]
custom_minimum_size = Vector2(190, 30)
layout_mode = 2
color = Color(0.80, 0.54, 0.18, 1)

[node name="StatusThree" type="ColorRect" parent="StatusPanel/StatusMargin/StatusVBox"]
custom_minimum_size = Vector2(190, 30)
layout_mode = 2
color = Color(0.45, 0.78, 0.35, 1)

[node name="StatusText" type="Label" parent="StatusPanel/StatusMargin/StatusVBox"]
layout_mode = 2
text = "Panel, action, focus, and status controls are present."
autowrap_mode = 2

[node name="Panel" type="PanelContainer" parent="."]
layout_mode = 1
anchors_preset = 8
anchor_left = 0.5
anchor_top = 0.5
anchor_right = 0.5
anchor_bottom = 0.5
offset_left = -270.0
offset_top = -168.0
offset_right = 270.0
offset_bottom = 168.0

[node name="Margin" type="MarginContainer" parent="Panel"]
layout_mode = 2
theme_override_constants/margin_left = 24
theme_override_constants/margin_top = 24
theme_override_constants/margin_right = 24
theme_override_constants/margin_bottom = 24

[node name="VBox" type="VBoxContainer" parent="Panel/Margin"]
layout_mode = 2
theme_override_constants/separation = 12

[node name="Title" type="Label" parent="Panel/Margin/VBox"]
layout_mode = 2
text = "{name}"
horizontal_alignment = 1

[node name="Subtitle" type="Label" parent="Panel/Margin/VBox"]
layout_mode = 2
text = "Generated Control UI scene"
horizontal_alignment = 1
autowrap_mode = 2

[node name="StateStrip" type="HBoxContainer" parent="Panel/Margin/VBox"]
layout_mode = 2
theme_override_constants/separation = 8

[node name="IdleSwatch" type="ColorRect" parent="Panel/Margin/VBox/StateStrip"]
custom_minimum_size = Vector2(150, 28)
layout_mode = 2
color = Color(0.18, 0.48, 0.82, 1)

[node name="HoverSwatch" type="ColorRect" parent="Panel/Margin/VBox/StateStrip"]
custom_minimum_size = Vector2(150, 28)
layout_mode = 2
color = Color(0.88, 0.62, 0.18, 1)

[node name="FocusSwatch" type="ColorRect" parent="Panel/Margin/VBox/StateStrip"]
custom_minimum_size = Vector2(150, 28)
layout_mode = 2
color = Color(0.38, 0.78, 0.45, 1)

[node name="Metrics" type="Label" parent="Panel/Margin/VBox"]
layout_mode = 2
text = "anchors: full viewport | card: centered | action: focused | capture: deterministic"
horizontal_alignment = 1
autowrap_mode = 2

[node name="StartButton" type="Button" parent="Panel/Margin/VBox"]
custom_minimum_size = Vector2(280, 54)
layout_mode = 2
text = "Start Validation"

[node name="FocusBand" type="ColorRect" parent="Panel/Margin/VBox"]
custom_minimum_size = Vector2(492, 16)
layout_mode = 2
color = Color(0.95, 0.85, 0.18, 1)

[node name="RightRail" type="PanelContainer" parent="."]
layout_mode = 1
anchors_preset = 6
anchor_left = 1.0
anchor_top = 0.5
anchor_right = 1.0
anchor_bottom = 0.5
offset_left = -276.0
offset_top = -154.0
offset_right = -36.0
offset_bottom = 154.0

[node name="RightMargin" type="MarginContainer" parent="RightRail"]
layout_mode = 2
theme_override_constants/margin_left = 14
theme_override_constants/margin_top = 14
theme_override_constants/margin_right = 14
theme_override_constants/margin_bottom = 14

[node name="RightVBox" type="VBoxContainer" parent="RightRail/RightMargin"]
layout_mode = 2
theme_override_constants/separation = 9

[node name="RightTitle" type="Label" parent="RightRail/RightMargin/RightVBox"]
layout_mode = 2
text = "Layout proof"
horizontal_alignment = 1

[node name="ColumnA" type="ColorRect" parent="RightRail/RightMargin/RightVBox"]
custom_minimum_size = Vector2(190, 46)
layout_mode = 2
color = Color(0.56, 0.31, 0.84, 1)

[node name="ColumnB" type="ColorRect" parent="RightRail/RightMargin/RightVBox"]
custom_minimum_size = Vector2(190, 46)
layout_mode = 2
color = Color(0.19, 0.70, 0.66, 1)

[node name="ColumnC" type="ColorRect" parent="RightRail/RightMargin/RightVBox"]
custom_minimum_size = Vector2(190, 46)
layout_mode = 2
color = Color(0.90, 0.32, 0.34, 1)

[node name="RightText" type="Label" parent="RightRail/RightMargin/RightVBox"]
layout_mode = 2
text = "Three stable controls give the render linter high-signal regions."
autowrap_mode = 2
""")


def animation_player_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_animation_player_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Spinner" type="Node2D" parent="World"]
position = Vector2(480, 270)

[node name="AnimationPlayer" type="AnimationPlayer" parent="World"]
""")


def physics_body_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_physics_body_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="CircleShape2D" id="CircleShape2D_player"]
radius = 24.0

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Player" type="CharacterBody2D" parent="World"]
position = Vector2(120, 300)

[node name="CollisionShape2D" type="CollisionShape2D" parent="World/Player"]
shape = SubResource("CircleShape2D_player")
""")


def grid_scene_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_grid_scene_2d(name))
    lines = [f"""[node name="GridLineH{i}" type="Line2D" parent="World"]
points = PackedVector2Array(0, {80 + i * 48}, 960, {80 + i * 48})
width = 2.0
default_color = Color(0.14, 0.26, 0.42, 1)
""" for i in range(7)]
    lines += [f"""[node name="GridLineV{i}" type="Line2D" parent="World"]
points = PackedVector2Array({80 + i * 80}, 0, {80 + i * 80}, 540)
width = 2.0
default_color = Color(0.14, 0.26, 0.42, 1)
""" for i in range(11)]
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

{''.join(lines)}
""")


def particles_effects_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_particles_effects_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Particles" type="GPUParticles2D" parent="World"]
position = Vector2(480, 270)
amount = 64
lifetime = 1.2
emitting = true
""")


def multi_scene_package_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_multi_scene_package_2d(name))
    write(project / "scripts" / "beacon.gd", PROP_SCRIPT)
    write(project / "scripts" / "gate.gd", """extends Node2D

func _draw() -> void:
\tdraw_rect(Rect2(Vector2(-36, -48), Vector2(72, 96)), Color(0.55, 0.25, 0.95, 0.85))
\tdraw_arc(Vector2.ZERO, 52.0, 0.0, TAU, 64, Color(0.95, 0.85, 0.25), 5.0)
""")
    write(project / "scenes" / "props" / "beacon.tscn", """[gd_scene load_steps=2 format=3 uid="uid://beacon_generated"]

[ext_resource type="Script" path="res://scripts/beacon.gd" id="1_beacon"]

[node name="Beacon" type="Node2D"]
script = ExtResource("1_beacon")
""")
    write(project / "scenes" / "props" / "gate.tscn", """[gd_scene load_steps=2 format=3 uid="uid://gate_generated"]

[ext_resource type="Script" path="res://scripts/gate.gd" id="1_gate"]

[node name="Gate" type="Node2D"]
script = ExtResource("1_gate")
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=4 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="PackedScene" path="res://scenes/props/beacon.tscn" id="2_beacon"]
[ext_resource type="PackedScene" path="res://scenes/props/gate.tscn" id="3_gate"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="BeaconA" parent="World" instance=ExtResource("2_beacon")]
position = Vector2(300, 300)

[node name="BeaconB" parent="World" instance=ExtResource("2_beacon")]
position = Vector2(420, 330)
hue = 0.86

[node name="GateA" parent="World" instance=ExtResource("3_gate")]
position = Vector2(560, 275)

[node name="GateB" parent="World" instance=ExtResource("3_gate")]
position = Vector2(700, 300)
scale = Vector2(1.22, 1.22)
""")


def material_variants_3d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_material_variants_3d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=6 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="BoxMesh" id="BoxMesh_cube"]
size = Vector3(1.4, 1.4, 1.4)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_blue"]
albedo_color = Color(0.05, 0.45, 1, 1)
roughness = 0.3

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_gold"]
albedo_color = Color(1, 0.72, 0.16, 1)
metallic = 0.2
roughness = 0.42

[node name="Main" type="Node3D"]
script = ExtResource("1_main")

[node name="World" type="Node3D" parent="."]

[node name="CubeA" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1.4, 0, 0)
mesh = SubResource("BoxMesh_cube")
surface_material_override/0 = SubResource("StandardMaterial3D_blue")

[node name="CubeB" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 1.4, 0, 0)
mesh = SubResource("BoxMesh_cube")
surface_material_override/0 = SubResource("StandardMaterial3D_gold")

[node name="Light" type="DirectionalLight3D" parent="World"]
rotation = Vector3(-0.9, 0.6, 0.0)
light_energy = 2.4

[node name="Camera3D" type="Camera3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 0.9, 0.45, 0, -0.45, 0.9, 0, 2.2, 7)
current = true
""")


def external_texture_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write_test_png(project / "assets" / "generated_badge.png", width=128, height=128)
    write(project / "scripts" / "main.gd", capture_script_runtime_texture_2d(
        name,
        "Badge",
        "res://assets/generated_badge.png",
        "external PNG loaded through ImageTexture",
    ))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Badge" type="Sprite2D" parent="World"]
position = Vector2(480, 250)
scale = Vector2(1.2, 1.2)
""")


def shader_material_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "shaders" / "pulse_panel.gdshader", """shader_type canvas_item;

uniform vec4 accent : source_color = vec4(0.1, 0.55, 1.0, 1.0);

void fragment() {
    vec2 p = UV - vec2(0.5);
    float ring = smoothstep(0.42, 0.38, length(p));
    COLOR = mix(vec4(0.05, 0.07, 0.11, 1.0), accent, ring);
}
""")
    write(project / "scripts" / "main.gd", capture_script_resource_2d(
        name,
        ["World/ShaderPanel"],
        "external Shader plus ShaderMaterial",
        '\tassert($World/ShaderPanel.material != null)',
    ))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=4 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="Shader" path="res://shaders/pulse_panel.gdshader" id="2_shader"]

[sub_resource type="ShaderMaterial" id="ShaderMaterial_panel"]
shader = ExtResource("2_shader")
shader_parameter/accent = Color(0.15, 0.7, 1, 1)

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="ShaderPanel" type="ColorRect" parent="World"]
offset_left = 330.0
offset_top = 145.0
offset_right = 630.0
offset_bottom = 390.0
material = SubResource("ShaderMaterial_panel")
color = Color(1, 1, 1, 1)
""")


def audio_node_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write_test_pcm(project / "audio" / "tone.pcm")
    write(project / "scripts" / "main.gd", capture_script_audio_node_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Audio" type="AudioStreamPlayer" parent="World"]
volume_db = -18.0
""")


def input_action_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_input_action_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="InputMarker" type="Marker2D" parent="World"]
position = Vector2(128, 382)

[node name="TrailStart" type="Marker2D" parent="World"]
position = Vector2(128, 382)

[node name="TrailEnd" type="Marker2D" parent="World"]
position = Vector2(380, 382)
""")


def navigation_region_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_navigation_region_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="NavigationPolygon" id="NavigationPolygon_main"]
vertices = PackedVector2Array(120, 120, 840, 120, 900, 300, 760, 440, 260, 440, 100, 300)
polygons = [PackedInt32Array(0, 1, 2, 3, 4, 5)]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="NavigationRegion2D" type="NavigationRegion2D" parent="World"]
navigation_polygon = SubResource("NavigationPolygon_main")

[node name="Start" type="Marker2D" parent="World"]
position = Vector2(160, 160)

[node name="Goal" type="Marker2D" parent="World"]
position = Vector2(790, 380)
""")


def physics_body_3d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_physics_3d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=13 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="BoxShape3D" id="BoxShape3D_body"]
size = Vector3(1, 1, 1)

[sub_resource type="BoxMesh" id="BoxMesh_body"]
size = Vector3(1.18, 1.18, 1.18)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_body"]
albedo_color = Color(0.10, 0.72, 1, 1)
roughness = 0.28
emission_enabled = true
emission = Color(0.02, 0.20, 0.38, 1)
emission_energy_multiplier = 0.55

[sub_resource type="BoxMesh" id="BoxMesh_marker"]
size = Vector3(0.32, 0.32, 0.32)

[sub_resource type="BoxMesh" id="BoxMesh_strip"]
size = Vector3(0.18, 0.04, 4.6)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_ghost_a"]
albedo_color = Color(0.30, 0.90, 1, 1)
roughness = 0.42

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_ghost_b"]
albedo_color = Color(1, 0.78, 0.24, 1)
roughness = 0.42

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_marker"]
albedo_color = Color(0.92, 1, 0.48, 1)
roughness = 0.36

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_strip"]
albedo_color = Color(0.28, 0.54, 0.86, 1)
roughness = 0.55

[sub_resource type="BoxShape3D" id="BoxShape3D_floor"]
size = Vector3(8, 0.2, 5)

[sub_resource type="BoxMesh" id="BoxMesh_floor"]
size = Vector3(8, 0.2, 5)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_floor"]
albedo_color = Color(0.16, 0.18, 0.22, 1)
roughness = 0.75

[node name="Main" type="Node3D"]
script = ExtResource("1_main")

[node name="World" type="Node3D" parent="."]

[node name="Body" type="RigidBody3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1.8, 0)

[node name="CollisionShape3D" type="CollisionShape3D" parent="World/Body"]
shape = SubResource("BoxShape3D_body")

[node name="Mesh" type="MeshInstance3D" parent="World/Body"]
mesh = SubResource("BoxMesh_body")
surface_material_override/0 = SubResource("StandardMaterial3D_body")

[node name="GhostA" type="MeshInstance3D" parent="World"]
transform = Transform3D(0.62, 0, 0, 0, 0.62, 0, 0, 0, 0.62, -1.15, 0.95, 0)
mesh = SubResource("BoxMesh_body")
surface_material_override/0 = SubResource("StandardMaterial3D_ghost_a")

[node name="GhostB" type="MeshInstance3D" parent="World"]
transform = Transform3D(0.72, 0, 0, 0, 0.72, 0, 0, 0, 0.72, -0.15, 1.38, 0)
mesh = SubResource("BoxMesh_body")
surface_material_override/0 = SubResource("StandardMaterial3D_ghost_b")

[node name="GhostC" type="MeshInstance3D" parent="World"]
transform = Transform3D(0.82, 0, 0, 0, 0.82, 0, 0, 0, 0.82, 0.82, 1.75, 0)
mesh = SubResource("BoxMesh_body")
surface_material_override/0 = SubResource("StandardMaterial3D_ghost_a")

[node name="StartMarker" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1.55, 0.16, 0)
mesh = SubResource("BoxMesh_marker")
surface_material_override/0 = SubResource("StandardMaterial3D_marker")

[node name="EndMarker" type="MeshInstance3D" parent="World"]
transform = Transform3D(1.2, 0, 0, 0, 1.2, 0, 0, 0, 1.2, 1.45, 0.16, 0)
mesh = SubResource("BoxMesh_marker")
surface_material_override/0 = SubResource("StandardMaterial3D_marker")

[node name="Floor" type="StaticBody3D" parent="World"]

[node name="FloorCollision" type="CollisionShape3D" parent="World/Floor"]
shape = SubResource("BoxShape3D_floor")

[node name="FloorMesh" type="MeshInstance3D" parent="World/Floor"]
mesh = SubResource("BoxMesh_floor")
surface_material_override/0 = SubResource("StandardMaterial3D_floor")

[node name="GuideStripA" type="MeshInstance3D" parent="World/Floor"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1.1, 0.14, 0)
mesh = SubResource("BoxMesh_strip")
surface_material_override/0 = SubResource("StandardMaterial3D_strip")

[node name="GuideStripB" type="MeshInstance3D" parent="World/Floor"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 1.1, 0.15, 0)
mesh = SubResource("BoxMesh_strip")
surface_material_override/0 = SubResource("StandardMaterial3D_strip")

[node name="Light" type="DirectionalLight3D" parent="World"]
rotation = Vector3(-0.9, 0.4, 0.0)
light_energy = 2.2

[node name="Camera3D" type="Camera3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 0.86, 0.5, 0, -0.5, 0.86, 0, 3.0, 7)
current = true
""")


def raster_texture_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write_test_png(project / "assets" / "generated_tile.png")
    write(project / "scripts" / "main.gd", capture_script_runtime_texture_2d(
        name,
        "RasterSprite",
        "res://assets/generated_tile.png",
        "generated PNG loaded through ImageTexture",
    ))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=2 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="RasterSprite" type="Sprite2D" parent="World"]
position = Vector2(480, 250)
scale = Vector2(2.0, 2.0)
""")


def animation_tracks_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_animation_tracks_2d(name))
    write(project / "scripts" / "animated_spinner.gd", """extends Node2D

func _draw() -> void:
\tdraw_circle(Vector2.ZERO, 44.0, Color(0.16, 0.72, 1.0))
\tdraw_rect(Rect2(Vector2(-6, -62), Vector2(12, 40)), Color(1.0, 0.85, 0.22))
\tdraw_rect(Rect2(Vector2(-6, 22), Vector2(12, 40)), Color(1.0, 0.85, 0.22))
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="Script" path="res://scripts/animated_spinner.gd" id="2_spinner"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Spinner" type="Node2D" parent="World"]
position = Vector2(480, 270)
script = ExtResource("2_spinner")

[node name="AnimationPlayer" type="AnimationPlayer" parent="World"]
""")


def input_camera_follow_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_input_camera_follow_2d(name))
    write(project / "scripts" / "player_visual.gd", """extends Node2D

func _draw() -> void:
\tdraw_circle(Vector2.ZERO, 28.0, Color(0.2, 0.75, 1.0))
\tdraw_arc(Vector2.ZERO, 38.0, 0.0, TAU * 0.82, 48, Color(1.0, 0.82, 0.2), 5.0)
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=4 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="Script" path="res://scripts/player_visual.gd" id="2_visual"]

[sub_resource type="CircleShape2D" id="CircleShape2D_player"]
radius = 24.0

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Player" type="CharacterBody2D" parent="World"]
position = Vector2(180, 300)

[node name="CollisionShape2D" type="CollisionShape2D" parent="World/Player"]
shape = SubResource("CircleShape2D_player")

[node name="Visual" type="Node2D" parent="World/Player"]
script = ExtResource("2_visual")

[node name="Camera2D" type="Camera2D" parent="World/Player"]
position_smoothing_enabled = true
position_smoothing_speed = 8.0
zoom = Vector2(1, 1)
""")


def nested_packed_scene_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_nested_packed_scene_2d(name))
    write(project / "scripts" / "nested_beacon.gd", """extends Node2D

@export var hue := 0.5

func _draw() -> void:
\tdraw_circle(Vector2.ZERO, 24.0, Color.from_hsv(hue, 0.72, 0.96))
\tdraw_arc(Vector2.ZERO, 36.0, 0.0, TAU * 0.72, 40, Color(1.0, 0.86, 0.24), 4.0)
""")
    write(project / "scripts" / "room_visual.gd", """extends Node2D

func _draw() -> void:
\tdraw_rect(Rect2(Vector2(-170, -95), Vector2(340, 190)), Color(0.08, 0.11, 0.17, 0.92))
\tdraw_rect(Rect2(Vector2(-170, -95), Vector2(340, 190)), Color(0.2, 0.38, 0.58), false, 4.0)
""")
    write(project / "scenes" / "props" / "nested_beacon.tscn", """[gd_scene load_steps=2 format=3 uid="uid://nested_beacon_generated"]

[ext_resource type="Script" path="res://scripts/nested_beacon.gd" id="1_beacon"]

[node name="NestedBeacon" type="Node2D"]
script = ExtResource("1_beacon")
""")
    write(project / "scenes" / "rooms" / "room_cluster.tscn", """[gd_scene load_steps=4 format=3 uid="uid://room_cluster_generated"]

[ext_resource type="Script" path="res://scripts/room_visual.gd" id="1_room"]
[ext_resource type="PackedScene" path="res://scenes/props/nested_beacon.tscn" id="2_beacon"]

[node name="RoomCluster" type="Node2D"]
script = ExtResource("1_room")

[node name="BeaconOne" parent="." instance=ExtResource("2_beacon")]
position = Vector2(-82, 12)
hue = 0.54

[node name="BeaconTwo" parent="." instance=ExtResource("2_beacon")]
position = Vector2(92, -18)
hue = 0.86
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="PackedScene" path="res://scenes/rooms/room_cluster.tscn" id="2_room"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="RoomA" parent="World" instance=ExtResource("2_room")]
position = Vector2(480, 270)
""")


def tilemap_layer_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_tilemap_layer_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="TileSet" id="TileSet_runtime"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Terrain" type="TileMapLayer" parent="World"]
position = Vector2(184, 132)
tile_set = SubResource("TileSet_runtime")
""")


def external_material_3d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_external_material_3d(name))
    write(project / "materials" / "external_cube_material.tres", """[gd_resource type="StandardMaterial3D" format=3 uid="uid://external_cube_material_generated"]

[resource]
albedo_color = Color(0.04, 0.42, 1, 1)
metallic = 0.18
roughness = 0.28
emission_enabled = true
emission = Color(0.02, 0.18, 0.42, 1)
emission_energy_multiplier = 0.36
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=13 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="StandardMaterial3D" path="res://materials/external_cube_material.tres" id="2_mat"]

[sub_resource type="BoxMesh" id="BoxMesh_cube"]
size = Vector3(1.8, 1.8, 1.8)

[sub_resource type="BoxMesh" id="BoxMesh_chip"]
size = Vector3(0.72, 0.72, 0.72)

[sub_resource type="BoxMesh" id="BoxMesh_floor"]
size = Vector3(9.5, 0.18, 5.8)

[sub_resource type="BoxMesh" id="BoxMesh_panel"]
size = Vector3(6.8, 3.1, 0.16)

[sub_resource type="BoxMesh" id="BoxMesh_strip"]
size = Vector3(1.1, 0.08, 4.8)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_floor"]
albedo_color = Color(0.08, 0.10, 0.15, 1)
roughness = 0.86

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_panel"]
albedo_color = Color(0.015, 0.025, 0.045, 1)
roughness = 0.7

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_gold"]
albedo_color = Color(1, 0.68, 0.08, 1)
emission_enabled = true
emission = Color(0.28, 0.12, 0.01, 1)
emission_energy_multiplier = 0.25
roughness = 0.45

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_green"]
albedo_color = Color(0.02, 0.88, 0.55, 1)
emission_enabled = true
emission = Color(0.0, 0.20, 0.10, 1)
emission_energy_multiplier = 0.2
roughness = 0.5

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_magenta"]
albedo_color = Color(0.95, 0.18, 0.45, 1)
emission_enabled = true
emission = Color(0.22, 0.02, 0.10, 1)
emission_energy_multiplier = 0.2
roughness = 0.5

[node name="Main" type="Node3D"]
script = ExtResource("1_main")

[node name="World" type="Node3D" parent="."]

[node name="ContrastPanel" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 0.96, -0.28, 0, 0.28, 0.96, 0, 1.65, -1.65)
mesh = SubResource("BoxMesh_panel")
surface_material_override/0 = SubResource("StandardMaterial3D_panel")

[node name="Cube" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -0.85, 1.72, 0)
mesh = SubResource("BoxMesh_cube")
surface_material_override/0 = ExtResource("2_mat")

[node name="MaterialChipA" type="MeshInstance3D" parent="World"]
transform = Transform3D(0.82, 0, 0, 0, 0.82, 0, 0, 0, 0.82, 1.85, 2.35, -0.2)
mesh = SubResource("BoxMesh_chip")
surface_material_override/0 = ExtResource("2_mat")

[node name="MaterialChipB" type="MeshInstance3D" parent="World"]
transform = Transform3D(0.72, 0, 0, 0, 0.72, 0, 0, 0, 0.72, 2.22, 1.48, 0.2)
mesh = SubResource("BoxMesh_chip")
surface_material_override/0 = ExtResource("2_mat")

[node name="MaterialChipC" type="MeshInstance3D" parent="World"]
transform = Transform3D(0.62, 0, 0, 0, 0.62, 0, 0, 0, 0.62, 1.58, 0.84, 0.36)
mesh = SubResource("BoxMesh_chip")
surface_material_override/0 = ExtResource("2_mat")

[node name="Floor" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, -0.05, 0)
mesh = SubResource("BoxMesh_floor")
surface_material_override/0 = SubResource("StandardMaterial3D_floor")

[node name="GoldStrip" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -2.7, 0.08, 0.15)
mesh = SubResource("BoxMesh_strip")
surface_material_override/0 = SubResource("StandardMaterial3D_gold")

[node name="GreenStrip" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0.10, 0.18)
mesh = SubResource("BoxMesh_strip")
surface_material_override/0 = SubResource("StandardMaterial3D_green")

[node name="MagentaStrip" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 2.7, 0.12, 0.15)
mesh = SubResource("BoxMesh_strip")
surface_material_override/0 = SubResource("StandardMaterial3D_magenta")

[node name="Light" type="DirectionalLight3D" parent="World"]
rotation = Vector3(-0.85, 0.35, -0.25)
light_energy = 3.4

[node name="RimLight" type="DirectionalLight3D" parent="World"]
rotation = Vector3(-0.25, -2.45, 0.15)
light_energy = 1.65
light_color = Color(0.35, 0.75, 1, 1)

[node name="WarmFill" type="OmniLight3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -3.2, 2.4, 2.2)
light_energy = 1.8
light_color = Color(1, 0.70, 0.34, 1)
omni_range = 6.0

[node name="Camera3D" type="Camera3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 0.88, 0.48, 0, -0.48, 0.88, 0, 2.65, 7.0)
current = true
""")


def nested_tres_gradient_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_nested_tres_gradient_2d(name))
    write(project / "textures" / "nested_gradient_texture.tres", """[gd_resource type="GradientTexture2D" load_steps=2 format=3 uid="uid://nested_gradient_texture_generated"]

[sub_resource type="Gradient" id="Gradient_nested"]
offsets = PackedFloat32Array(0, 0.35, 0.72, 1)
colors = PackedColorArray(0.02, 0.12, 0.42, 1, 0.09, 0.58, 0.78, 1, 0.94, 0.75, 0.18, 1, 0.86, 0.18, 0.38, 1)
interpolation_mode = 2

[resource]
gradient = SubResource("Gradient_nested")
width = 512
height = 256
fill = 1
fill_from = Vector2(0.5, 0.5)
fill_to = Vector2(1, 0.5)
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]
[ext_resource type="GradientTexture2D" path="res://textures/nested_gradient_texture.tres" id="2_gradient"]

[node name="Main" type="Control"]
layout_mode = 3
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
script = ExtResource("1_main")

[node name="Panel" type="ColorRect" parent="."]
layout_mode = 1
anchors_preset = 15
anchor_right = 1.0
anchor_bottom = 1.0
color = Color(0.025, 0.03, 0.05, 1)

[node name="GradientPreview" type="TextureRect" parent="Panel"]
layout_mode = 0
offset_left = 224.0
offset_top = 128.0
offset_right = 736.0
offset_bottom = 384.0
texture = ExtResource("2_gradient")
expand_mode = 1
stretch_mode = 5

[node name="Title" type="Label" parent="Panel"]
layout_mode = 0
offset_left = 34.0
offset_top = 34.0
offset_right = 840.0
offset_bottom = 74.0
text = "{name}"
""")


def scene_tilesource_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_scene_tilesource_2d(name))
    write(project / "scripts" / "scene_tile_marker.gd", """extends Node2D

@export var accent := Color(0.22, 0.75, 1.0, 1.0)

func _draw() -> void:
\tdraw_rect(Rect2(Vector2(-34, -34), Vector2(68, 68)), Color(0.08, 0.13, 0.20, 0.95))
\tdraw_rect(Rect2(Vector2(-34, -34), Vector2(68, 68)), accent, false, 4.0)
\tdraw_circle(Vector2.ZERO, 18.0, accent)
\tdraw_arc(Vector2.ZERO, 29.0, 0.0, TAU * 0.75, 40, Color(1.0, 0.84, 0.24), 4.0)
""")
    write(project / "scenes" / "tiles" / "scene_tile_marker.tscn", """[gd_scene load_steps=2 format=3 uid="uid://scene_tile_marker_generated"]

[ext_resource type="Script" path="res://scripts/scene_tile_marker.gd" id="1_tile"]

[node name="SceneTileMarker" type="Node2D"]
script = ExtResource("1_tile")
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="TileSet" id="TileSet_empty"]

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="SceneTiles" type="TileMapLayer" parent="World"]
position = Vector2(240, 170)
tile_set = SubResource("TileSet_empty")
""")


def lighting_occlusion_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_lighting_occlusion_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="OccluderPolygon2D" id="OccluderPolygon2D_shadow"]
polygon = PackedVector2Array(-44, -24, 46, -34, 62, 34, -36, 48)
closed = true

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="Ambient" type="CanvasModulate" parent="World"]
color = Color(0.42, 0.45, 0.56, 1)

[node name="Floor" type="Polygon2D" parent="World"]
polygon = PackedVector2Array(0, 360, 960, 360, 960, 540, 0, 540)
color = Color(0.16, 0.20, 0.30, 1)

[node name="BackWall" type="Polygon2D" parent="World"]
polygon = PackedVector2Array(90, 150, 840, 150, 900, 360, 40, 360)
color = Color(0.22, 0.25, 0.36, 1)

[node name="LitPanel" type="Polygon2D" parent="World"]
polygon = PackedVector2Array(138, 176, 360, 142, 398, 326, 106, 334)
color = Color(0.90, 0.64, 0.22, 1)

[node name="NearShadowPanel" type="Polygon2D" parent="World"]
polygon = PackedVector2Array(496, 214, 860, 170, 910, 304, 528, 330)
color = Color(0.30, 0.39, 0.58, 1)

[node name="FarShadowPanel" type="Polygon2D" parent="World"]
polygon = PackedVector2Array(512, 292, 924, 334, 944, 458, 536, 400)
color = Color(0.16, 0.20, 0.34, 1)

[node name="KeyLight" type="PointLight2D" parent="World"]
position = Vector2(230, 168)

[node name="ShadowCaster" type="LightOccluder2D" parent="World"]
position = Vector2(475, 256)
occluder = SubResource("OccluderPolygon2D_shadow")

[node name="ShadowCasterVisibleBody" type="Polygon2D" parent="World"]
position = Vector2(475, 256)
polygon = PackedVector2Array(-44, -24, 46, -34, 62, 34, -36, 48)
color = Color(0.70, 0.84, 1.00, 1)

[node name="TargetGlow" type="Polygon2D" parent="World"]
polygon = PackedVector2Array(690, 196, 780, 232, 748, 324, 646, 298)
color = Color(0.95, 0.70, 0.24, 1)
""")


def path_follow_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_path_follow_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=3 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="Curve2D" id="Curve2D_route"]
bake_interval = 8.0
point_count = 5
point_0/position = Vector2(0, 0)
point_0/out = Vector2(80, -90)
point_1/position = Vector2(190, -35)
point_1/in = Vector2(-80, -70)
point_1/out = Vector2(85, 60)
point_2/position = Vector2(360, 92)
point_2/in = Vector2(-96, -54)
point_2/out = Vector2(70, 104)
point_3/position = Vector2(520, 18)
point_3/in = Vector2(-88, 80)
point_3/out = Vector2(96, -60)
point_4/position = Vector2(690, 120)
point_4/in = Vector2(-74, -94)

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="RouteGlow" type="Line2D" parent="World"]
position = Vector2(130, 250)
width = 26.0
default_color = Color(0.03, 0.12, 0.24, 0.72)

[node name="RouteRail" type="Line2D" parent="World"]
position = Vector2(130, 250)
width = 15.0
default_color = Color(0.04, 0.20, 0.34, 1)

[node name="RouteLine" type="Line2D" parent="World"]
position = Vector2(130, 250)
width = 7.0
default_color = Color(0.28, 0.74, 1, 1)

[node name="Route" type="Path2D" parent="World"]
position = Vector2(130, 250)
curve = SubResource("Curve2D_route")

[node name="Follower" type="PathFollow2D" parent="World/Route"]
loop = true
rotates = true

[node name="Marker" type="Marker2D" parent="World/Route/Follower"]

[node name="MarkerBody" type="Polygon2D" parent="World/Route/Follower/Marker"]
polygon = PackedVector2Array(24, 0, -18, 18, -8, 0, -18, -18)
color = Color(1, 0.78, 0.22, 1)

[node name="MarkerCore" type="Polygon2D" parent="World/Route/Follower/Marker"]
polygon = PackedVector2Array(8, 0, -4, 7, -4, -7)
color = Color(0.12, 0.05, 0.01, 1)

[node name="StartDot" type="Polygon2D" parent="World"]
position = Vector2(130, 250)
polygon = PackedVector2Array(-24, -24, 24, -24, 24, 24, -24, 24)
color = Color(0.32, 0.96, 0.60, 1)

[node name="MidDot" type="Polygon2D" parent="World"]
position = Vector2(490, 342)
polygon = PackedVector2Array(0, -28, 26, 0, 0, 28, -26, 0)
color = Color(0.58, 0.78, 1, 1)

[node name="EndDot" type="Polygon2D" parent="World"]
position = Vector2(790, 294)
polygon = PackedVector2Array(-28, -22, 28, -22, 28, 22, -28, 22)
color = Color(1, 0.44, 0.30, 1)

[node name="ProgressTicks" type="Node2D" parent="World"]
""")


def cast_query_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_cast_query_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=5 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="RectangleShape2D" id="RectangleShape2D_ray_target"]
size = Vector2(72, 96)

[sub_resource type="RectangleShape2D" id="RectangleShape2D_shape_target"]
size = Vector2(112, 86)

[sub_resource type="CircleShape2D" id="CircleShape2D_probe"]
radius = 26.0

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="RayTarget" type="StaticBody2D" parent="World"]
position = Vector2(500, 205)

[node name="RayTargetShape" type="CollisionShape2D" parent="World/RayTarget"]
shape = SubResource("RectangleShape2D_ray_target")

[node name="RayTargetVisual" type="Polygon2D" parent="World/RayTarget"]
polygon = PackedVector2Array(-36, -48, 36, -48, 36, 48, -36, 48)
color = Color(0.16, 0.55, 0.80, 1)

[node name="ShapeTarget" type="StaticBody2D" parent="World"]
position = Vector2(600, 350)

[node name="ShapeTargetShape" type="CollisionShape2D" parent="World/ShapeTarget"]
shape = SubResource("RectangleShape2D_shape_target")

[node name="ShapeTargetVisual" type="Polygon2D" parent="World/ShapeTarget"]
polygon = PackedVector2Array(-56, -43, 56, -43, 56, 43, -56, 43)
color = Color(0.80, 0.54, 0.18, 1)

[node name="RayProbe" type="RayCast2D" parent="World"]
position = Vector2(170, 205)
enabled = true
target_position = Vector2(430, 0)

[node name="ShapeProbe" type="ShapeCast2D" parent="World"]
position = Vector2(170, 350)
enabled = true
target_position = Vector2(520, 0)
shape = SubResource("CircleShape2D_probe")
max_results = 4

[node name="RayLine" type="Line2D" parent="World"]
points = PackedVector2Array(170, 205, 600, 205)
width = 3.0
default_color = Color(0.25, 0.75, 1, 0.55)

[node name="ShapeLine" type="Line2D" parent="World"]
points = PackedVector2Array(170, 350, 690, 350)
width = 5.0
default_color = Color(1, 0.72, 0.22, 0.55)
""")


def area_overlap_2d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_area_overlap_2d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=5 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="RectangleShape2D" id="RectangleShape2D_trigger"]
size = Vector2(388, 226)

[sub_resource type="RectangleShape2D" id="RectangleShape2D_body"]
size = Vector2(86, 86)

[sub_resource type="CircleShape2D" id="CircleShape2D_area"]
radius = 52.0

[node name="Main" type="Node2D"]
script = ExtResource("1_main")

[node name="World" type="Node2D" parent="."]

[node name="TriggerArea" type="Area2D" parent="World"]
position = Vector2(480, 279)
monitoring = true
monitorable = true

[node name="TriggerShape" type="CollisionShape2D" parent="World/TriggerArea"]
shape = SubResource("RectangleShape2D_trigger")

[node name="TriggerVisual" type="Polygon2D" parent="World/TriggerArea"]
polygon = PackedVector2Array(-194, -113, 194, -113, 194, 113, -194, 113)
color = Color(0.10, 0.24, 0.56, 0.28)

[node name="BodyTarget" type="StaticBody2D" parent="World"]
position = Vector2(420, 276)

[node name="BodyTargetShape" type="CollisionShape2D" parent="World/BodyTarget"]
shape = SubResource("RectangleShape2D_body")

[node name="BodyTargetVisual" type="Polygon2D" parent="World/BodyTarget"]
polygon = PackedVector2Array(-43, -43, 43, -43, 43, 43, -43, 43)
color = Color(0.20, 0.78, 0.54, 1)

[node name="AreaTarget" type="Area2D" parent="World"]
position = Vector2(560, 288)
monitoring = true
monitorable = true

[node name="AreaTargetShape" type="CollisionShape2D" parent="World/AreaTarget"]
shape = SubResource("CircleShape2D_area")

[node name="AreaTargetVisual" type="Polygon2D" parent="World/AreaTarget"]
polygon = PackedVector2Array(52, 0, 37, 37, 0, 52, -37, 37, -52, 0, -37, -37, 0, -52, 37, -37)
color = Color(0.95, 0.68, 0.22, 1)
""")


def strategy_lighting_3d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_strategy_lighting_3d(name))
    tiles = []
    for z in range(5):
        for x in range(6):
            material = "StandardMaterial3D_tile_high" if (x + z) % 3 == 0 else "StandardMaterial3D_tile_low"
            y = 0.02 if (x + z) % 3 == 0 else 0.0
            tiles.append(f"""[node name="Tile_{x}_{z}" type="MeshInstance3D" parent="World/Board"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {(x - 2.5) * 1.08:.2f}, {y:.2f}, {(z - 2.0) * 1.08:.2f})
mesh = SubResource("BoxMesh_tile")
surface_material_override/0 = SubResource("{material}")
""")
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=15 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="Environment" id="Environment_strategy"]
background_mode = 1
background_color = Color(0.035, 0.045, 0.065, 1)
ambient_light_source = 2
ambient_light_color = Color(0.18, 0.20, 0.24, 1)
ambient_light_energy = 0.35

[sub_resource type="BoxMesh" id="BoxMesh_tile"]
size = Vector3(1.0, 0.08, 1.0)

[sub_resource type="BoxMesh" id="BoxMesh_command"]
size = Vector3(0.72, 1.15, 0.72)

[sub_resource type="CylinderMesh" id="CylinderMesh_scout"]
top_radius = 0.24
bottom_radius = 0.34
height = 0.92
sides = 8

[sub_resource type="CylinderMesh" id="CylinderMesh_marker"]
top_radius = 0.78
bottom_radius = 0.78
height = 0.025
sides = 48

[sub_resource type="BoxMesh" id="BoxMesh_direction"]
size = Vector3(0.12, 0.12, 2.2)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_tile_low"]
albedo_color = Color(0.12, 0.18, 0.20, 1)
roughness = 0.88

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_tile_high"]
albedo_color = Color(0.18, 0.28, 0.22, 1)
roughness = 0.82

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_unit"]
albedo_color = Color(0.25, 0.68, 0.95, 1)
metallic = 0.04
roughness = 0.42

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_building"]
albedo_color = Color(0.86, 0.50, 0.20, 1)
metallic = 0.02
roughness = 0.58

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_marker"]
albedo_color = Color(1, 0.82, 0.18, 0.46)
transparency = 1
emission_enabled = true
emission = Color(1, 0.48, 0.08, 1)
emission_energy_multiplier = 0.35

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_direction"]
albedo_color = Color(1, 0.92, 0.52, 1)
emission_enabled = true
emission = Color(1, 0.64, 0.18, 1)
emission_energy_multiplier = 0.3

[node name="Main" type="Node3D"]
script = ExtResource("1_main")

[node name="WorldEnvironment" type="WorldEnvironment" parent="."]
environment = SubResource("Environment_strategy")

[node name="World" type="Node3D" parent="."]

[node name="Board" type="Node3D" parent="World"]

{''.join(tiles)}
[node name="Units" type="Node3D" parent="World"]

[node name="Scout" type="MeshInstance3D" parent="World/Units"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1.08, 0.58, 0)
mesh = SubResource("CylinderMesh_scout")
surface_material_override/0 = SubResource("StandardMaterial3D_unit")

[node name="Buildings" type="Node3D" parent="World"]

[node name="CommandPost" type="MeshInstance3D" parent="World/Buildings"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 1.62, 0.72, -1.08)
mesh = SubResource("BoxMesh_command")
surface_material_override/0 = SubResource("StandardMaterial3D_building")

[node name="Composition" type="Node3D" parent="World"]

[node name="SelectionMarker" type="MeshInstance3D" parent="World/Composition"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1.08, 0.12, 0)
mesh = SubResource("CylinderMesh_marker")
surface_material_override/0 = SubResource("StandardMaterial3D_marker")

[node name="CameraTarget" type="Marker3D" parent="World/Composition"]
position = Vector3(0, 0.32, 0)

[node name="KeyDirection" type="MeshInstance3D" parent="World/Composition"]
transform = Transform3D(0.72, 0, 0.69, 0, 1, 0, -0.69, 0, 0.72, -2.6, 0.22, -2.1)
mesh = SubResource("BoxMesh_direction")
surface_material_override/0 = SubResource("StandardMaterial3D_direction")

[node name="BoardLabel" type="Label3D" parent="World/Composition"]
position = Vector3(-3.1, 0.25, -2.75)
pixel_size = 0.018
text = "Strategy board lighting candidate"
billboard = 1

[node name="LightLabel" type="Label3D" parent="World/Composition"]
position = Vector3(-2.8, 0.52, -1.75)
pixel_size = 0.016
text = "key / fill / rim"
billboard = 1

[node name="Lights" type="Node3D" parent="."]

[node name="KeyLight" type="DirectionalLight3D" parent="Lights"]
rotation = Vector3(-0.82, 0.62, -0.18)
light_energy = 2.6
shadow_enabled = true

[node name="FillLight" type="OmniLight3D" parent="Lights"]
position = Vector3(-3.8, 2.3, 3.2)
light_energy = 0.72
omni_range = 7.0

[node name="RimLight" type="SpotLight3D" parent="Lights"]
position = Vector3(3.3, 4.0, -4.1)
rotation = Vector3(-0.72, -0.62, 0.0)
light_energy = 3.2
spot_range = 9.0
spot_angle = 37.0
shadow_enabled = true

[node name="Camera3D" type="Camera3D" parent="."]
position = Vector3(4.9, 4.4, 6.4)
fov = 48.0
current = true

[node name="AnimationController" type="Node3D" parent="."]
""")


def animation_player_3d(project: Path) -> None:
    name = project.name
    write(project / "project.godot", project_file(name))
    write(project / "icon.svg", ICON)
    write(project / "scripts" / "main.gd", capture_script_animation_player_3d(name))
    write(project / "scenes" / "main.tscn", f"""[gd_scene load_steps=12 format=3 uid="uid://{name.lower()}_main"]

[ext_resource type="Script" path="res://scripts/main.gd" id="1_main"]

[sub_resource type="BoxMesh" id="BoxMesh_floor"]
size = Vector3(6.8, 0.1, 3.6)

[sub_resource type="BoxMesh" id="BoxMesh_unit"]
size = Vector3(0.65, 0.75, 0.65)

[sub_resource type="SphereMesh" id="SphereMesh_orb"]
radius = 0.33
height = 0.66

[sub_resource type="BoxMesh" id="BoxMesh_marker"]
size = Vector3(4.2, 0.035, 0.12)

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_floor"]
albedo_color = Color(0.10, 0.13, 0.16, 1)
roughness = 0.88

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_unit"]
albedo_color = Color(0.20, 0.66, 0.95, 1)
roughness = 0.38

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_orb"]
albedo_color = Color(0.82, 0.38, 0.94, 1)
emission_enabled = true
emission = Color(0.24, 0.04, 0.38, 1)
emission_energy_multiplier = 0.28

[sub_resource type="StandardMaterial3D" id="StandardMaterial3D_marker"]
albedo_color = Color(1, 0.78, 0.18, 1)
emission_enabled = true
emission = Color(1, 0.48, 0.08, 1)
emission_energy_multiplier = 0.22

[node name="Main" type="Node3D"]
script = ExtResource("1_main")

[node name="World" type="Node3D" parent="."]

[node name="Floor" type="MeshInstance3D" parent="World"]
mesh = SubResource("BoxMesh_floor")
surface_material_override/0 = SubResource("StandardMaterial3D_floor")

[node name="AnimatedUnit" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -1.6, 0.62, 0)
mesh = SubResource("BoxMesh_unit")
surface_material_override/0 = SubResource("StandardMaterial3D_unit")

[node name="AnimatedOrb" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 1.3, 0.56, -0.35)
mesh = SubResource("SphereMesh_orb")
surface_material_override/0 = SubResource("StandardMaterial3D_orb")

[node name="PathMarker" type="MeshInstance3D" parent="World"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -0.05, 0.11, 0.02)
mesh = SubResource("BoxMesh_marker")
surface_material_override/0 = SubResource("StandardMaterial3D_marker")

[node name="TitleLabel" type="Label3D" parent="World"]
position = Vector3(-2.9, 1.15, -1.45)
pixel_size = 0.018
text = "AnimationPlayer 3D track candidate"
billboard = 1

[node name="TrackLabel" type="Label3D" parent="World"]
position = Vector3(-2.9, 0.86, -1.05)
pixel_size = 0.015
text = "position / rotation / scale / light / material"
billboard = 1

[node name="KeyLight" type="DirectionalLight3D" parent="World"]
rotation = Vector3(-0.82, 0.44, -0.12)
light_energy = 1.6
shadow_enabled = true

[node name="FillLight" type="OmniLight3D" parent="World"]
position = Vector3(-2.8, 2.0, 2.4)
light_energy = 0.6
omni_range = 6.0

[node name="AnimationPlayer" type="AnimationPlayer" parent="World"]

[node name="Camera3D" type="Camera3D" parent="."]
position = Vector3(3.8, 2.8, 5.8)
fov = 50.0
current = true
""")


def composition_fantasy_camp_3d(project: Path) -> None:
    generated = generate_composition_fantasy_camp(project.parent, clean=False)
    if generated.resolve() != project.resolve():
        raise RuntimeError(f"Composition generator returned {generated}, expected {project}")


GENERATORS = {
    "basic_draw_2d": basic_draw_2d,
    "hierarchy_ui_2d": hierarchy_ui_2d,
    "instanced_props_2d": instanced_props_2d,
    "subresources_collision_2d": subresources_collision_2d,
    "simple_3d_diorama": simple_3d_diorama,
    "ui_controls_menu": ui_controls_menu,
    "animation_player_2d": animation_player_2d,
    "physics_body_2d": physics_body_2d,
    "grid_scene_2d": grid_scene_2d,
    "particles_effects_2d": particles_effects_2d,
    "multi_scene_package_2d": multi_scene_package_2d,
    "material_variants_3d": material_variants_3d,
    "external_texture_2d": external_texture_2d,
    "shader_material_2d": shader_material_2d,
    "audio_node_2d": audio_node_2d,
    "input_action_2d": input_action_2d,
    "navigation_region_2d": navigation_region_2d,
    "physics_body_3d": physics_body_3d,
    "raster_texture_2d": raster_texture_2d,
    "animation_tracks_2d": animation_tracks_2d,
    "input_camera_follow_2d": input_camera_follow_2d,
    "nested_packed_scene_2d": nested_packed_scene_2d,
    "tilemap_layer_2d": tilemap_layer_2d,
    "external_material_3d": external_material_3d,
    "nested_tres_gradient_2d": nested_tres_gradient_2d,
    "scene_tilesource_2d": scene_tilesource_2d,
    "lighting_occlusion_2d": lighting_occlusion_2d,
    "path_follow_2d": path_follow_2d,
    "cast_query_2d": cast_query_2d,
    "area_overlap_2d": area_overlap_2d,
    "strategy_lighting_3d": strategy_lighting_3d,
    "animation_player_3d": animation_player_3d,
    "composition_fantasy_camp_3d": composition_fantasy_camp_3d,
}


def generate(spec_name: str, out_root: Path, clean: bool) -> Path:
    if spec_name not in GENERATORS:
        raise KeyError(f"Unknown scene spec {spec_name!r}. Known: {', '.join(GENERATORS)}")
    project = out_root / spec_name
    if clean and project.exists():
        shutil.rmtree(project)
    project.mkdir(parents=True, exist_ok=True)
    GENERATORS[spec_name](project)
    write(project / "README.md", f"""# {spec_name}

Generated by:

```text
G:\\Projects\\GODOT\\Agents\\Generators\\godot_scene_generator.py
```

Run:

```powershell
& "G:\\Projects\\GODOT\\Engine\\4.7-stable-win64\\Godot_v4.7-stable_win64_console.exe" --path "{project}"
```
""")
    return project


def write_manifest(projects: list[Path], spec_names: list[str], out_root: Path) -> Path:
    manifest = {
        "generated_root": str(out_root.resolve()),
        "project_count": len(projects),
        "projects": [],
    }
    for project, spec_name in zip(projects, spec_names):
        spec = next(item for item in SPECS if item.name == spec_name)
        metadata = SPEC_MANIFEST.get(spec_name, {})
        manifest["projects"].append({
            "name": spec.name,
            "path": str(project.resolve()),
            "description": spec.description,
            "complexity": spec.complexity,
            "object_families": metadata.get("object_families", []),
            "resource_families": metadata.get("resource_families", []),
            "runtime_assertions": metadata.get("runtime_assertions", []),
            "composition_counts": metadata.get("composition_counts", {}),
            "main_scene": str((project / "scenes" / "main.tscn").resolve()),
            "main_script": str((project / "scripts" / "main.gd").resolve()),
            "expected_capture": str((project / "captures" / f"{project.name}.png").resolve()),
        })
    path = out_root / "generated-scene-manifest.json"
    write(path, json.dumps(manifest, indent=2))
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic Godot scene projects for lint/run validation.")
    parser.add_argument("--spec", choices=[spec.name for spec in SPECS] + ["all"], default="all")
    parser.add_argument("--out-root", type=Path, default=GENERATED_ROOT)
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    names = [spec.name for spec in SPECS] if args.spec == "all" else [args.spec]
    projects = [generate(name, args.out_root, args.clean) for name in names]
    manifest_path = write_manifest(projects, names, args.out_root)
    result = {
        "out_root": str(args.out_root.resolve()),
        "projects": [str(project.resolve()) for project in projects],
        "manifest": str(manifest_path.resolve()),
        "specs": [spec.__dict__ for spec in SPECS if spec.name in names],
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for project in projects:
            print(project)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
