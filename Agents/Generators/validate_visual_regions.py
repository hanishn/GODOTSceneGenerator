from __future__ import annotations

import argparse
import json
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class RegionSpec:
    name: str
    x: float
    y: float
    w: float
    h: float
    min_unique_rgb: int
    min_luminance_range: int
    min_non_background_ratio: float


REGION_SPECS: dict[str, list[RegionSpec]] = {
    "basic_draw_2d": [
        RegionSpec("title_and_primitive_readout", 0.02, 0.05, 0.46, 0.23, 74, 180, 0.051),
        RegionSpec("draw_inventory_card", 0.60, 0.07, 0.35, 0.25, 60, 120, 0.09),
        RegionSpec("rect_primitive_panel", 0.07, 0.34, 0.23, 0.28, 8, 150, 0.38),
        RegionSpec("circle_arc_panel", 0.33, 0.28, 0.24, 0.38, 30, 160, 0.20),
        RegionSpec("line_marker_panel", 0.62, 0.36, 0.30, 0.27, 7, 180, 0.051),
        RegionSpec("polyline_panel", 0.07, 0.70, 0.34, 0.20, 30, 160, 0.08),
        RegionSpec("polygon_panel", 0.49, 0.69, 0.22, 0.28, 12, 120, 0.18),
        RegionSpec("text_badge_panel", 0.72, 0.72, 0.24, 0.19, 70, 110, 0.12),
    ],
    "hierarchy_ui_2d": [
        RegionSpec("title_and_hierarchy_readout", 0.02, 0.05, 0.50, 0.23, 170, 160, 0.09),
        RegionSpec("runtime_readout_card", 0.60, 0.07, 0.35, 0.25, 60, 120, 0.10),
        RegionSpec("root_node_card", 0.40, 0.34, 0.19, 0.19, 20, 140, 0.22),
        RegionSpec("world_branch_node", 0.10, 0.58, 0.25, 0.18, 24, 140, 0.18),
        RegionSpec("ui_branch_node", 0.66, 0.58, 0.24, 0.18, 24, 140, 0.18),
        RegionSpec("world_child_cards", 0.06, 0.78, 0.54, 0.18, 45, 150, 0.18),
        RegionSpec("ui_child_cards", 0.64, 0.78, 0.34, 0.18, 35, 150, 0.18),
        RegionSpec("connector_band", 0.08, 0.48, 0.84, 0.44, 50, 160, 0.08),
        RegionSpec("assertion_badge", 0.63, 0.33, 0.31, 0.17, 55, 120, 0.12),
    ],
    "instanced_props_2d": [
        RegionSpec("title_and_instance_readout", 0.02, 0.05, 0.54, 0.24, 180, 170, 0.08),
        RegionSpec("runtime_instance_card", 0.61, 0.07, 0.35, 0.25, 60, 120, 0.07),
        RegionSpec("packed_scene_source_card", 0.36, 0.34, 0.27, 0.20, 45, 130, 0.14),
        RegionSpec("source_to_instance_connectors", 0.22, 0.42, 0.56, 0.32, 35, 150, 0.08),
        RegionSpec("left_instance_prop", 0.09, 0.56, 0.30, 0.30, 35, 150, 0.16),
        RegionSpec("right_instance_prop", 0.53, 0.52, 0.34, 0.36, 45, 150, 0.18),
        RegionSpec("left_crystal_body", 0.20, 0.62, 0.14, 0.20, 12, 140, 0.12),
        RegionSpec("right_crystal_body", 0.62, 0.58, 0.18, 0.24, 16, 140, 0.14),
        RegionSpec("instance_override_badge", 0.13, 0.89, 0.74, 0.08, 55, 110, 0.10),
    ],
    "ui_controls_menu": [
        RegionSpec("left_status_panel", 0.04, 0.31, 0.24, 0.39, 80, 150, 0.30),
        RegionSpec("center_menu_card", 0.24, 0.27, 0.52, 0.46, 80, 160, 0.08),
        RegionSpec("title_stack", 0.31, 0.29, 0.38, 0.13, 100, 160, 0.12),
        RegionSpec("state_swatch_row", 0.26, 0.37, 0.48, 0.20, 80, 160, 0.26),
        RegionSpec("primary_button", 0.24, 0.50, 0.52, 0.22, 70, 140, 0.08),
        RegionSpec("right_layout_rail", 0.71, 0.30, 0.25, 0.39, 80, 150, 0.36),
    ],
    "grid_scene_2d": [
        RegionSpec("title_and_grid_readout", 0.02, 0.05, 0.48, 0.23, 220, 190, 0.12),
        RegionSpec("grid_readout_card", 0.60, 0.07, 0.35, 0.25, 60, 120, 0.12),
        RegionSpec("grid_full_stage", 0.06, 0.25, 0.86, 0.62, 36, 135, 0.13),
        RegionSpec("column_header_rail", 0.08, 0.25, 0.78, 0.10, 70, 120, 0.10),
        RegionSpec("row_header_rail", 0.02, 0.32, 0.13, 0.55, 70, 130, 0.10),
        RegionSpec("highlighted_cells", 0.14, 0.40, 0.66, 0.44, 32, 140, 0.15),
        RegionSpec("selected_cell_crosshair", 0.44, 0.54, 0.16, 0.14, 30, 120, 0.12),
        RegionSpec("coordinate_badge", 0.66, 0.84, 0.28, 0.11, 70, 120, 0.11),
    ],
    "subresources_collision_2d": [
        RegionSpec("title_and_subresource_readout", 0.02, 0.05, 0.46, 0.23, 252, 180, 0.08),
        RegionSpec("subresource_proof_card", 0.63, 0.07, 0.31, 0.24, 60, 120, 0.13),
        RegionSpec("collision_stage", 0.36, 0.24, 0.28, 0.42, 40, 180, 0.17),
        RegionSpec("test_area_shape", 0.41, 0.36, 0.16, 0.22, 18, 140, 0.28),
        RegionSpec("probe_area_overlap", 0.51, 0.45, 0.22, 0.28, 20, 180, 0.19),
        RegionSpec("shared_radius_connector", 0.46, 0.44, 0.14, 0.13, 12, 170, 0.346),
        RegionSpec("overlap_probe_badge", 0.61, 0.84, 0.30, 0.11, 57, 175, 0.12),
    ],
    "animation_player_2d": [
        RegionSpec("animation_title", 0.03, 0.06, 0.68, 0.14, 220, 220, 0.10),
        RegionSpec("animation_status_panel", 0.05, 0.23, 0.37, 0.27, 90, 130, 0.09),
        RegionSpec("animation_target", 0.55, 0.39, 0.24, 0.28, 24, 150, 0.12),
        RegionSpec("motion_ghosts", 0.20, 0.36, 0.58, 0.28, 36, 130, 0.12),
        RegionSpec("timeline_track", 0.08, 0.71, 0.84, 0.16, 45, 130, 0.24),
        RegionSpec("keyframe_markers", 0.08, 0.74, 0.84, 0.22, 54, 150, 0.20),
    ],
    "particles_effects_2d": [
        RegionSpec("particle_title", 0.03, 0.06, 0.56, 0.13, 150, 180, 0.10),
        RegionSpec("particle_status_panel", 0.05, 0.23, 0.38, 0.30, 90, 170, 0.10),
        RegionSpec("emission_bounds", 0.31, 0.26, 0.58, 0.56, 40, 110, 0.13),
        RegionSpec("emitter_core", 0.46, 0.39, 0.12, 0.20, 100, 140, 0.22),
        RegionSpec("particle_field", 0.36, 0.30, 0.50, 0.45, 70, 160, 0.06),
        RegionSpec("particle_palette", 0.30, 0.80, 0.60, 0.11, 80, 140, 0.30),
    ],
    "simple_3d_diorama": [
        RegionSpec("cube_region", 0.39, 0.27, 0.22, 0.33, 12, 90, 0.58),
        RegionSpec("floor_region", 0.25, 0.44, 0.50, 0.24, 12, 45, 0.65),
        RegionSpec("environment_frame", 0.0, 0.0, 1.0, 0.92, 16, 90, 0.72),
    ],
    "multi_scene_package_2d": [
        RegionSpec("title_and_package_readout", 0.03, 0.06, 0.54, 0.18, 180, 180, 0.10),
        RegionSpec("runtime_package_card", 0.60, 0.07, 0.35, 0.25, 60, 120, 0.08),
        RegionSpec("source_scene_cards", 0.11, 0.34, 0.79, 0.20, 80, 150, 0.12),
        RegionSpec("main_scene_card", 0.36, 0.55, 0.28, 0.20, 45, 140, 0.14),
        RegionSpec("source_to_instance_connectors", 0.14, 0.44, 0.75, 0.36, 60, 150, 0.08),
        RegionSpec("beacon_instance_pair", 0.10, 0.72, 0.32, 0.22, 45, 150, 0.28),
        RegionSpec("gate_instance_pair", 0.64, 0.61, 0.25, 0.32, 20, 150, 0.16),
        RegionSpec("package_override_badge", 0.12, 0.83, 0.82, 0.16, 36, 130, 0.20),
    ],
    "material_variants_3d": [
        RegionSpec("left_material_cube", 0.35, 0.25, 0.18, 0.24, 8, 90, 0.55),
        RegionSpec("right_material_cube", 0.50, 0.24, 0.18, 0.25, 10, 100, 0.55),
        RegionSpec("both_material_cubes", 0.35, 0.24, 0.34, 0.27, 16, 150, 0.35),
        RegionSpec("environment_frame", 0.32, 0.20, 0.40, 0.36, 16, 150, 0.35),
    ],
    "external_texture_2d": [
        RegionSpec("title_and_subtitle", 0.03, 0.06, 0.50, 0.14, 170, 170, 0.06),
        RegionSpec("external_texture_panel", 0.39, 0.25, 0.23, 0.40, 500, 160, 0.45),
        RegionSpec("rainbow_dot_row", 0.06, 0.81, 0.86, 0.04, 6, 169, 0.054),
    ],
    "shader_material_2d": [
        RegionSpec("title_and_subtitle", 0.03, 0.06, 0.36, 0.14, 240, 180, 0.08),
        RegionSpec("shader_blob", 0.34, 0.25, 0.30, 0.28, 160, 90, 0.32),
        RegionSpec("rainbow_dot_row", 0.06, 0.70, 0.86, 0.15, 25, 155, 0.19),
    ],
    "audio_node_2d": [
        RegionSpec("audio_title", 0.03, 0.06, 0.58, 0.14, 200, 220, 0.10),
        RegionSpec("waveform_panel", 0.05, 0.22, 0.90, 0.42, 120, 180, 0.38),
        RegionSpec("waveform_beat_markers", 0.07, 0.54, 0.84, 0.08, 48, 160, 0.30),
        RegionSpec("stream_status_panel", 0.07, 0.68, 0.36, 0.22, 90, 130, 0.70),
        RegionSpec("speaker_glyph", 0.50, 0.66, 0.20, 0.26, 8, 100, 0.16),
        RegionSpec("level_meter", 0.66, 0.65, 0.24, 0.27, 24, 130, 0.24),
    ],
    "input_action_2d": [
        RegionSpec("input_status_panel", 0.07, 0.25, 0.42, 0.32, 120, 150, 0.55),
        RegionSpec("active_space_key", 0.55, 0.25, 0.13, 0.18, 18, 120, 0.55),
        RegionSpec("inactive_key_bank", 0.67, 0.25, 0.27, 0.18, 32, 110, 0.35),
        RegionSpec("movement_trail", 0.11, 0.70, 0.30, 0.08, 6, 120, 0.16),
        RegionSpec("player_marker", 0.36, 0.68, 0.07, 0.10, 5, 130, 0.15),
    ],
    "navigation_region_2d": [
        RegionSpec("navigation_title", 0.03, 0.06, 0.70, 0.14, 160, 160, 0.06),
        RegionSpec("navigation_status_panel", 0.05, 0.23, 0.36, 0.25, 80, 120, 0.12),
        RegionSpec("navigation_polygon_fill", 0.44, 0.25, 0.36, 0.40, 25, 95, 0.62),
        RegionSpec("start_marker", 0.13, 0.24, 0.09, 0.16, 45, 125, 0.08),
        RegionSpec("goal_marker", 0.74, 0.59, 0.11, 0.18, 40, 120, 0.16),
        RegionSpec("route_waypoints", 0.17, 0.27, 0.62, 0.44, 35, 140, 0.18),
    ],
    "raster_texture_2d": [
        RegionSpec("title_and_subtitle", 0.03, 0.06, 0.42, 0.14, 170, 170, 0.06),
        RegionSpec("raster_texture_panel", 0.39, 0.25, 0.23, 0.40, 500, 160, 0.65),
        RegionSpec("rainbow_dot_row", 0.06, 0.80, 0.86, 0.05, 6, 169, 0.054),
    ],
    "animation_tracks_2d": [
        RegionSpec("title_and_animation_readout", 0.02, 0.05, 0.54, 0.24, 170, 160, 0.08),
        RegionSpec("runtime_proof_card", 0.61, 0.07, 0.35, 0.25, 70, 130, 0.06),
        RegionSpec("track_list_panel", 0.05, 0.34, 0.34, 0.38, 45, 150, 0.18),
        RegionSpec("value_track_row", 0.08, 0.45, 0.28, 0.12, 24, 120, 0.18),
        RegionSpec("keyframe_rail", 0.43, 0.47, 0.46, 0.18, 35, 150, 0.14),
        RegionSpec("keyframe_markers", 0.45, 0.48, 0.42, 0.14, 35, 140, 0.10),
        RegionSpec("rotation_curve_panel", 0.41, 0.65, 0.48, 0.24, 45, 150, 0.12),
        RegionSpec("animated_track_target", 0.66, 0.66, 0.24, 0.26, 24, 160, 0.22),
        RegionSpec("assertion_badge", 0.07, 0.77, 0.33, 0.15, 55, 130, 0.07),
    ],
    "physics_body_2d": [
        RegionSpec("physics_title", 0.03, 0.06, 0.70, 0.14, 150, 160, 0.055),
        RegionSpec("physics_status_panel", 0.05, 0.23, 0.38, 0.30, 90, 130, 0.10),
        RegionSpec("motion_contract_card", 0.54, 0.23, 0.38, 0.25, 80, 120, 0.12),
        RegionSpec("motion_corridor", 0.08, 0.60, 0.78, 0.20, 28, 120, 0.12),
        RegionSpec("sample_markers_and_ghosts", 0.10, 0.58, 0.75, 0.24, 28, 125, 0.10),
        RegionSpec("player_body_and_trail", 0.18, 0.47, 0.42, 0.20, 18, 130, 0.10),
        RegionSpec("velocity_vector", 0.34, 0.49, 0.44, 0.18, 24, 130, 0.10),
        RegionSpec("start_end_checkpoints", 0.08, 0.58, 0.78, 0.13, 40, 130, 0.10),
    ],
    "input_camera_follow_2d": [
        RegionSpec("title_and_subtitle", 0.03, 0.06, 0.54, 0.15, 160, 190, 0.08),
        RegionSpec("runtime_movement_card", 0.60, 0.07, 0.36, 0.26, 92, 180, 0.06),
        RegionSpec("input_action_card", 0.05, 0.32, 0.29, 0.20, 45, 180, 0.35),
        RegionSpec("camera_current_card", 0.36, 0.32, 0.27, 0.20, 225, 180, 0.19),
        RegionSpec("camera_view_frame", 0.10, 0.52, 0.77, 0.34, 35, 180, 0.08),
        RegionSpec("movement_trail", 0.16, 0.58, 0.58, 0.26, 45, 180, 0.147),
        RegionSpec("start_marker", 0.36, 0.60, 0.12, 0.18, 20, 170, 0.17),
        RegionSpec("player_marker", 0.58, 0.56, 0.18, 0.25, 22, 170, 0.14),
        RegionSpec("camera_follow_badge", 0.84, 0.80, 0.15, 0.10, 65, 180, 0.08),
    ],
    "physics_body_3d": [
        RegionSpec("body_cube_region", 0.42, 0.26, 0.20, 0.23, 18, 70, 0.65),
        RegionSpec("trajectory_ghosts", 0.31, 0.25, 0.38, 0.30, 22, 70, 0.30),
        RegionSpec("start_end_markers", 0.28, 0.45, 0.46, 0.18, 14, 55, 0.22),
        RegionSpec("floor_guides", 0.23, 0.38, 0.56, 0.28, 22, 55, 0.55),
        RegionSpec("environment_frame", 0.0, 0.0, 1.0, 0.92, 24, 80, 0.88),
    ],
    "nested_packed_scene_2d": [
        RegionSpec("nested_title", 0.03, 0.06, 0.70, 0.14, 150, 160, 0.06),
        RegionSpec("nested_status_panel", 0.05, 0.23, 0.38, 0.30, 90, 160, 0.12),
        RegionSpec("main_scene_badge", 0.51, 0.23, 0.36, 0.17, 60, 130, 0.20),
        RegionSpec("room_shell", 0.28, 0.27, 0.45, 0.48, 24, 140, 0.29),
        RegionSpec("beacon_one", 0.37, 0.50, 0.18, 0.24, 20, 160, 0.16),
        RegionSpec("beacon_two", 0.54, 0.42, 0.18, 0.24, 14, 170, 0.16),
        RegionSpec("ownership_connectors", 0.39, 0.36, 0.35, 0.34, 30, 150, 0.10),
        RegionSpec("resource_chain_badge", 0.52, 0.78, 0.36, 0.13, 60, 100, 0.14),
    ],
    "cast_query_2d": [
        RegionSpec("title_and_readout", 0.02, 0.05, 0.38, 0.22, 180, 190, 0.12),
        RegionSpec("query_readout_card", 0.73, 0.07, 0.22, 0.23, 45, 120, 0.18),
        RegionSpec("raycast_lane", 0.12, 0.28, 0.78, 0.22, 20, 150, 0.18),
        RegionSpec("raycast_hit_marker", 0.48, 0.31, 0.16, 0.18, 18, 140, 0.22),
        RegionSpec("shape_cast_lane", 0.12, 0.56, 0.78, 0.24, 20, 160, 0.20),
        RegionSpec("shape_hit_marker", 0.56, 0.60, 0.18, 0.18, 16, 150, 0.20),
        RegionSpec("reference_miss_lane", 0.12, 0.82, 0.74, 0.10, 24, 130, 0.10),
    ],
    "tilemap_layer_2d": [
        RegionSpec("title_and_header", 0.05, 0.08, 0.32, 0.18, 90, 160, 0.08),
        RegionSpec("tile_grid_center", 0.12, 0.22, 0.32, 0.36, 6, 135, 0.28),
        RegionSpec("tile_grid_right", 0.35, 0.22, 0.24, 0.36, 6, 135, 0.16),
    ],
    "scene_tilesource_2d": [
        RegionSpec("title_and_header", 0.05, 0.08, 0.34, 0.18, 100, 180, 0.08),
        RegionSpec("scene_tile_source_card", 0.04, 0.23, 0.18, 0.54, 30, 180, 0.20),
        RegionSpec("scene_tile_cell_grid", 0.23, 0.22, 0.36, 0.54, 36, 180, 0.40),
        RegionSpec("scene_tile_cluster_left", 0.60, 0.22, 0.15, 0.54, 40, 180, 0.30),
        RegionSpec("scene_tile_cluster_right", 0.75, 0.22, 0.18, 0.54, 24, 180, 0.18),
        RegionSpec("scene_tile_relationship_lane", 0.20, 0.31, 0.42, 0.44, 24, 160, 0.30),
    ],
    "nested_tres_gradient_2d": [
        RegionSpec("gradient_upper", 0.25, 0.15, 0.46, 0.24, 280, 130, 0.42),
        RegionSpec("gradient_middle", 0.25, 0.30, 0.48, 0.30, 500, 115, 0.67),
        RegionSpec("gradient_lower", 0.30, 0.50, 0.36, 0.20, 250, 120, 0.35),
    ],
    "external_material_3d": [
        RegionSpec("external_cube_upper", 0.25, 0.13, 0.30, 0.23, 18, 70, 0.52),
        RegionSpec("external_cube_middle", 0.24, 0.25, 0.34, 0.23, 24, 60, 0.54),
        RegionSpec("external_material_chips", 0.54, 0.14, 0.24, 0.38, 24, 70, 0.28),
        RegionSpec("contrast_panel", 0.20, 0.12, 0.58, 0.46, 28, 90, 0.48),
        RegionSpec("floor_color_strips", 0.18, 0.43, 0.62, 0.20, 18, 80, 0.45),
    ],
    "lighting_occlusion_2d": [
        RegionSpec("title_and_light_contract", 0.03, 0.08, 0.57, 0.22, 170, 170, 0.08),
        RegionSpec("lighting_status_panel", 0.62, 0.10, 0.31, 0.23, 90, 100, 0.70),
        RegionSpec("light_source_and_rays", 0.04, 0.25, 0.31, 0.34, 24, 130, 0.16),
        RegionSpec("occluder_proof_card", 0.38, 0.38, 0.24, 0.24, 35, 120, 0.15),
        RegionSpec("occluder_body_and_markers", 0.43, 0.36, 0.48, 0.34, 45, 90, 0.30),
        RegionSpec("near_shadow_wedge", 0.45, 0.32, 0.50, 0.34, 35, 90, 0.30),
        RegionSpec("far_shadow_wedge", 0.45, 0.38, 0.48, 0.18, 45, 90, 0.30),
        RegionSpec("shadow_assertion_badge", 0.31, 0.20, 0.28, 0.11, 55, 90, 0.12),
    ],
    "path_follow_2d": [
        RegionSpec("title_and_route_readout", 0.03, 0.06, 0.42, 0.12, 177, 180, 0.06),
        RegionSpec("status_panel", 0.62, 0.10, 0.30, 0.24, 80, 180, 0.70),
        RegionSpec("route_contract_card", 0.05, 0.32, 0.31, 0.20, 107, 180, 0.229),
        RegionSpec("pathfollow_contract_card", 0.38, 0.32, 0.22, 0.17, 111, 180, 0.145),
        RegionSpec("route_curve_body", 0.12, 0.36, 0.76, 0.38, 40, 180, 0.14),
        RegionSpec("progress_tick_markers", 0.13, 0.38, 0.76, 0.36, 53, 180, 0.08),
        RegionSpec("active_follower_marker", 0.52, 0.42, 0.18, 0.22, 86, 180, 0.13),
        RegionSpec("start_checkpoint", 0.08, 0.62, 0.16, 0.18, 20, 140, 0.10),
        RegionSpec("mid_checkpoint", 0.42, 0.73, 0.18, 0.17, 22, 140, 0.10),
        RegionSpec("end_checkpoint", 0.75, 0.62, 0.17, 0.18, 20, 130, 0.12),
        RegionSpec("tick_legend_badge", 0.60, 0.80, 0.33, 0.12, 63, 180, 0.10),
    ],
    "area_overlap_2d": [
        RegionSpec("overlap_title", 0.03, 0.06, 0.70, 0.14, 145, 160, 0.052),
        RegionSpec("overlap_status_panel", 0.05, 0.23, 0.38, 0.30, 90, 130, 0.10),
        RegionSpec("trigger_volume", 0.30, 0.32, 0.40, 0.40, 24, 120, 0.35),
        RegionSpec("body_target_shape", 0.38, 0.42, 0.13, 0.22, 8, 120, 0.20),
        RegionSpec("area_target_shape", 0.52, 0.40, 0.18, 0.26, 6, 110, 0.18),
        RegionSpec("signal_badges", 0.70, 0.31, 0.21, 0.25, 18, 110, 0.45),
        RegionSpec("query_readout", 0.70, 0.60, 0.21, 0.15, 40, 100, 0.20),
    ],
    "strategy_lighting_3d": [
        RegionSpec("board_center", 0.30, 0.36, 0.40, 0.34, 50, 95, 0.22),
        RegionSpec("unit_and_marker", 0.28, 0.30, 0.28, 0.34, 45, 90, 0.18),
        RegionSpec("upper_composition_band", 0.20, 0.25, 0.40, 0.18, 60, 90, 0.16),
    ],
    "animation_player_3d": [
        RegionSpec("animated_unit_path", 0.28, 0.30, 0.46, 0.36, 80, 130, 0.35),
        RegionSpec("orb_and_light", 0.44, 0.25, 0.32, 0.36, 80, 120, 0.35),
        RegionSpec("track_label", 0.07, 0.30, 0.58, 0.13, 45, 90, 0.30),
    ],
    "composition_fantasy_camp_3d": [
        RegionSpec("overlay_legend", 0.015, 0.02, 0.29, 0.20, 90, 120, 0.18),
        RegionSpec("camp_center_fire_and_labels", 0.34, 0.22, 0.32, 0.38, 60, 110, 0.35),
        RegionSpec("left_supply_cluster", 0.16, 0.42, 0.28, 0.32, 40, 55, 0.32),
        RegionSpec("right_stone_and_crate_cluster", 0.56, 0.34, 0.30, 0.40, 45, 75, 0.32),
        RegionSpec("camp_banner_pair", 0.10, 0.24, 0.78, 0.36, 52, 65, 0.45),
        RegionSpec("foreground_terrain_path", 0.22, 0.60, 0.56, 0.30, 45, 40, 0.95),
        RegionSpec("foreground_stone_details", 0.18, 0.68, 0.64, 0.22, 35, 42, 0.95),
        RegionSpec("foreground_gear_bundle", 0.18, 0.54, 0.66, 0.30, 42, 45, 0.90),
        RegionSpec("foreground_food_cache", 0.28, 0.48, 0.44, 0.28, 42, 45, 0.82),
        RegionSpec("side_tool_racks", 0.10, 0.38, 0.78, 0.32, 46, 50, 0.62),
        RegionSpec("tree_line_frame", 0.00, 0.12, 1.00, 0.76, 85, 120, 0.48),
    ],
}


def paeth_predictor(left: int, up: int, upper_left: int) -> int:
    prediction = left + up - upper_left
    distance_left = abs(prediction - left)
    distance_up = abs(prediction - up)
    distance_upper_left = abs(prediction - upper_left)
    if distance_left <= distance_up and distance_left <= distance_upper_left:
        return left
    if distance_up <= distance_upper_left:
        return up
    return upper_left


def read_png_rgb(path: Path) -> tuple[int, int, list[bytearray]]:
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG: {path}")
    width, height = struct.unpack(">II", data[16:24])
    bit_depth = data[24]
    color_type = data[25]
    if bit_depth != 8 or color_type not in {2, 6}:
        raise ValueError(f"Unsupported PNG bit depth/color type for region validation: {bit_depth}/{color_type}")
    channels = 3 if color_type == 2 else 4
    row_bytes = width * channels
    pos = 8
    compressed = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        chunk_type = data[pos + 4:pos + 8]
        chunk_data = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if chunk_type == b"IDAT":
            compressed.extend(chunk_data)
        elif chunk_type == b"IEND":
            break

    raw = zlib.decompress(bytes(compressed))
    rows: list[bytearray] = []
    offset = 0
    previous = bytearray(row_bytes)
    for _y in range(height):
        filter_type = raw[offset]
        offset += 1
        scanline = bytearray(raw[offset:offset + row_bytes])
        offset += row_bytes
        reconstructed = bytearray(row_bytes)
        for x in range(row_bytes):
            left = reconstructed[x - channels] if x >= channels else 0
            up = previous[x]
            upper_left = previous[x - channels] if x >= channels else 0
            value = scanline[x]
            if filter_type == 0:
                reconstructed[x] = value
            elif filter_type == 1:
                reconstructed[x] = (value + left) & 0xFF
            elif filter_type == 2:
                reconstructed[x] = (value + up) & 0xFF
            elif filter_type == 3:
                reconstructed[x] = (value + ((left + up) // 2)) & 0xFF
            elif filter_type == 4:
                reconstructed[x] = (value + paeth_predictor(left, up, upper_left)) & 0xFF
            else:
                raise ValueError(f"Unsupported PNG row filter: {filter_type}")
        rows.append(reconstructed)
        previous = reconstructed
    return width, height, rows


def region_metrics(width: int, height: int, rows: list[bytearray], spec: RegionSpec) -> dict:
    x0 = max(0, min(width - 1, int(width * spec.x)))
    y0 = max(0, min(height - 1, int(height * spec.y)))
    x1 = max(x0 + 1, min(width, int(width * (spec.x + spec.w))))
    y1 = max(y0 + 1, min(height, int(height * (spec.y + spec.h))))
    step_x = max(1, (x1 - x0) // 80)
    step_y = max(1, (y1 - y0) // 60)
    colors: set[tuple[int, int, int]] = set()
    luminance_values: list[int] = []
    non_background = 0
    total = 0
    for y in range(y0, y1, step_y):
        row = rows[y]
        for x in range(x0, x1, step_x):
            idx = x * 4
            r, g, b = row[idx], row[idx + 1], row[idx + 2]
            colors.add((r, g, b))
            luminance = (r * 299 + g * 587 + b * 114) // 1000
            luminance_values.append(luminance)
            if luminance > 34:
                non_background += 1
            total += 1
    luminance_range = max(luminance_values) - min(luminance_values) if luminance_values else 0
    non_background_ratio = non_background / total if total else 0.0
    issues = []
    if len(colors) < spec.min_unique_rgb:
        issues.append(f"unique RGB samples {len(colors)} below minimum {spec.min_unique_rgb}")
    if luminance_range < spec.min_luminance_range:
        issues.append(f"luminance range {luminance_range} below minimum {spec.min_luminance_range}")
    if non_background_ratio < spec.min_non_background_ratio:
        issues.append(f"non-background ratio {non_background_ratio:.3f} below minimum {spec.min_non_background_ratio:.3f}")
    return {
        "name": spec.name,
        "bounds": {"x0": x0, "y0": y0, "x1": x1, "y1": y1},
        "sampled_pixels": total,
        "unique_rgb_samples": len(colors),
        "luminance_range": luminance_range,
        "non_background_ratio": round(non_background_ratio, 4),
        "ok": not issues,
        "issues": issues,
    }


def validate_spec(project_root: Path, spec_name: str) -> dict:
    capture = project_root / spec_name / "captures" / f"{spec_name}.png"
    if spec_name not in REGION_SPECS:
        return {
            "spec": spec_name,
            "ok": False,
            "capture": str(capture),
            "issues": [f"no visual region spec registered for {spec_name}"],
            "regions": [],
        }
    width, height, rows = read_png_rgb(capture)
    regions = [region_metrics(width, height, rows, spec) for spec in REGION_SPECS[spec_name]]
    issues = [f"{region['name']}: {issue}" for region in regions for issue in region["issues"]]
    return {
        "spec": spec_name,
        "ok": not issues,
        "capture": str(capture),
        "width": width,
        "height": height,
        "regions": regions,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate rendered screenshot regions for Golden candidate scenes.")
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--spec", action="append", default=None, help="Spec to validate. Defaults to all registered region specs.")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    specs = args.spec or sorted(REGION_SPECS)
    results = [validate_spec(args.project_root, spec) for spec in specs]
    report = {
        "ok": all(item["ok"] for item in results),
        "project_root": str(args.project_root.resolve()),
        "spec_count": len(results),
        "results": results,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "spec_count": report["spec_count"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
