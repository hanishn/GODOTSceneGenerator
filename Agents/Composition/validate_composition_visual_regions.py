from __future__ import annotations

import argparse
import json
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


SPEC_NAME = "composition_fantasy_camp_3d"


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


REGION_SPECS = [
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
]


def paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png_rgb(path: Path) -> tuple[int, int, list[bytearray]]:
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG: {path}")
    width, height = struct.unpack(">II", data[16:24])
    bit_depth = data[24]
    color_type = data[25]
    if bit_depth != 8 or color_type not in {2, 6}:
        raise ValueError(f"Unsupported PNG bit depth/color type: {bit_depth}/{color_type}")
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


def pixel_rgb(row: bytearray, x: int) -> tuple[int, int, int]:
    idx = x * 4
    return row[idx], row[idx + 1], row[idx + 2]


def region_metrics(width: int, height: int, rows: list[bytearray], spec: RegionSpec) -> dict:
    x0 = max(0, min(width - 1, int(width * spec.x)))
    y0 = max(0, min(height - 1, int(height * spec.y)))
    x1 = max(x0 + 1, min(width, int(width * (spec.x + spec.w))))
    y1 = max(y0 + 1, min(height, int(height * (spec.y + spec.h))))
    step_x = max(1, (x1 - x0) // 90)
    step_y = max(1, (y1 - y0) // 70)
    colors: set[tuple[int, int, int]] = set()
    luminance_values: list[int] = []
    non_background = 0
    total = 0
    for y in range(y0, y1, step_y):
        row = rows[y]
        for x in range(x0, x1, step_x):
            r, g, b = pixel_rgb(row, x)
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
        "minimums": {
            "unique_rgb_samples": spec.min_unique_rgb,
            "luminance_range": spec.min_luminance_range,
            "non_background_ratio": spec.min_non_background_ratio,
        },
        "ok": not issues,
        "issues": issues,
    }


def validate_project(project: Path) -> dict:
    project = project.resolve()
    capture = project / "captures" / f"{SPEC_NAME}.png"
    if not capture.exists():
        return {
            "project": str(project),
            "capture": str(capture),
            "ok": False,
            "issues": [f"missing capture: {capture}"],
            "regions": [],
        }
    width, height, rows = read_png_rgb(capture)
    regions = [region_metrics(width, height, rows, spec) for spec in REGION_SPECS]
    issues = [f"{region['name']}: {issue}" for region in regions for issue in region["issues"]]
    return {
        "project": str(project),
        "capture": str(capture),
        "feature_capability": "Focused composition visual-region validation",
        "ok": not issues,
        "width": width,
        "height": height,
        "region_count": len(regions),
        "regions": regions,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate focused Godot composition screenshot regions.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = validate_project(args.project)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "region_count": report.get("region_count", 0), "project": report["project"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
