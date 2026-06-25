from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from verify_generated_scenes import png_info, sha256


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASELINE_ROOT = ROOT / "Agents" / "Generators" / "baselines" / "captures"
DEFAULT_SPECS = [
    "basic_draw_2d",
    "hierarchy_ui_2d",
    "instanced_props_2d",
    "ui_controls_menu",
    "grid_scene_2d",
    "subresources_collision_2d",
    "simple_3d_diorama",
    "animation_player_2d",
    "particles_effects_2d",
    "multi_scene_package_2d",
    "material_variants_3d",
    "external_texture_2d",
    "shader_material_2d",
    "audio_node_2d",
    "input_action_2d",
    "navigation_region_2d",
    "raster_texture_2d",
    "animation_tracks_2d",
    "physics_body_2d",
    "input_camera_follow_2d",
    "physics_body_3d",
    "nested_packed_scene_2d",
    "tilemap_layer_2d",
    "external_material_3d",
    "nested_tres_gradient_2d",
    "scene_tilesource_2d",
    "lighting_occlusion_2d",
    "path_follow_2d",
    "cast_query_2d",
    "area_overlap_2d",
    "strategy_lighting_3d",
    "animation_player_3d",
    "composition_fantasy_camp_3d",
]


def validate_capture(project_root: Path, spec: str, baseline_root: Path, update: bool) -> dict:
    capture = project_root / spec / "captures" / f"{spec}.png"
    baseline_dir = baseline_root / spec
    baseline_png = baseline_dir / f"{spec}.png"
    baseline_json = baseline_dir / "baseline.json"

    current_info = png_info(capture)
    current_hash = sha256(capture)

    created_or_updated = False
    if update or not baseline_png.exists() or not baseline_json.exists():
        baseline_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(capture, baseline_png)
        baseline_payload = {
            "spec": spec,
            "capture": str(capture.resolve()),
            "baseline_png": str(baseline_png.resolve()),
            "sha256": current_hash,
            "png": current_info,
        }
        baseline_json.write_text(json.dumps(baseline_payload, indent=2), encoding="utf-8")
        created_or_updated = True

    baseline_payload = json.loads(baseline_json.read_text(encoding="utf-8"))
    baseline_info = baseline_payload.get("png", {})
    issues = []
    warnings = []
    hash_matches = current_hash == baseline_payload.get("sha256")
    if not hash_matches:
        warnings.append("capture hash differs from baseline")
    if current_info.get("width") != baseline_info.get("width") or current_info.get("height") != baseline_info.get("height"):
        issues.append("capture dimensions differ from baseline")
    current_variation = current_info.get("pixel_variation", {})
    baseline_variation = baseline_info.get("pixel_variation", {})
    if current_variation.get("unique_rgb_samples", 0) < max(8, int(baseline_variation.get("unique_rgb_samples", 0) * 0.75)):
        issues.append("unique RGB samples dropped below baseline tolerance")
    if current_variation.get("luminance_range", 0) < max(24, int(baseline_variation.get("luminance_range", 0) * 0.75)):
        issues.append("luminance range dropped below baseline tolerance")

    return {
        "spec": spec,
        "ok": not issues,
        "created_or_updated": created_or_updated,
        "capture": str(capture),
        "baseline_png": str(baseline_png),
        "current_hash": current_hash,
        "baseline_hash": baseline_payload.get("sha256"),
        "hash_matches": hash_matches,
        "warnings": warnings,
        "issues": issues,
        "current_png": current_info,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate selected generated captures against stored baselines.")
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--baseline-root", type=Path, default=DEFAULT_BASELINE_ROOT)
    parser.add_argument("--spec", action="append", default=None, help="Spec to validate. May be repeated.")
    parser.add_argument("--update", action="store_true", help="Create/update baselines from current captures.")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    specs = args.spec or DEFAULT_SPECS
    results = [validate_capture(args.project_root, spec, args.baseline_root, args.update) for spec in specs]
    report = {
        "ok": all(item["ok"] for item in results),
        "project_root": str(args.project_root.resolve()),
        "baseline_root": str(args.baseline_root.resolve()),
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
