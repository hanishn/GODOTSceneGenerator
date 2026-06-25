from __future__ import annotations

import argparse
import json
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CompositionQualitySpec:
    name: str
    max_bottom_near_black_ratio: float
    min_bottom_non_black_ratio: float
    min_full_frame_non_black_ratio: float
    near_black_luminance: int = 12


QUALITY_SPECS: dict[str, CompositionQualitySpec] = {
    "composition_fantasy_camp_3d": CompositionQualitySpec(
        name="composition_fantasy_camp_3d",
        max_bottom_near_black_ratio=0.45,
        min_bottom_non_black_ratio=0.45,
        min_full_frame_non_black_ratio=0.50,
    ),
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
                reconstructed[x] = (value + ((left + up) >> 1)) & 0xFF
            elif filter_type == 4:
                reconstructed[x] = (value + paeth_predictor(left, up, upper_left)) & 0xFF
            else:
                raise ValueError(f"Unsupported PNG filter type: {filter_type}")
        previous = reconstructed
        if channels == 4:
            rgba = reconstructed
        else:
            rgba = bytearray()
            for idx in range(0, len(reconstructed), 3):
                rgba.extend(reconstructed[idx:idx + 3])
                rgba.append(255)
        rows.append(rgba)
    return width, height, rows


def frame_metrics(width: int, height: int, rows: list[bytearray], near_black_luminance: int) -> dict:
    bottom_start = int(height * 0.66)
    full_total = 0
    full_non_black = 0
    bottom_total = 0
    bottom_non_black = 0
    bottom_near_black = 0
    for y, row in enumerate(rows):
        for x in range(width):
            idx = x * 4
            r, g, b = row[idx], row[idx + 1], row[idx + 2]
            luminance = (r * 299 + g * 587 + b * 114) // 1000
            is_non_black = luminance > near_black_luminance
            full_total += 1
            if is_non_black:
                full_non_black += 1
            if y >= bottom_start:
                bottom_total += 1
                if is_non_black:
                    bottom_non_black += 1
                else:
                    bottom_near_black += 1
    return {
        "full_non_black_ratio": round(full_non_black / full_total, 4),
        "bottom_non_black_ratio": round(bottom_non_black / bottom_total, 4),
        "bottom_near_black_ratio": round(bottom_near_black / bottom_total, 4),
        "bottom_start_y": bottom_start,
    }


def validate_spec(project_root: Path, spec_name: str) -> dict:
    if spec_name not in QUALITY_SPECS:
        return {"spec": spec_name, "ok": False, "issues": [f"no composition quality spec registered for {spec_name}"]}
    spec = QUALITY_SPECS[spec_name]
    capture = project_root / spec_name / "captures" / f"{spec_name}.png"
    width, height, rows = read_png_rgb(capture)
    metrics = frame_metrics(width, height, rows, spec.near_black_luminance)
    issues = []
    if metrics["bottom_near_black_ratio"] > spec.max_bottom_near_black_ratio:
        issues.append(
            f"bottom near-black ratio {metrics['bottom_near_black_ratio']:.3f} above maximum {spec.max_bottom_near_black_ratio:.3f}"
        )
    if metrics["bottom_non_black_ratio"] < spec.min_bottom_non_black_ratio:
        issues.append(
            f"bottom non-black ratio {metrics['bottom_non_black_ratio']:.3f} below minimum {spec.min_bottom_non_black_ratio:.3f}"
        )
    if metrics["full_non_black_ratio"] < spec.min_full_frame_non_black_ratio:
        issues.append(
            f"full-frame non-black ratio {metrics['full_non_black_ratio']:.3f} below minimum {spec.min_full_frame_non_black_ratio:.3f}"
        )
    return {
        "spec": spec_name,
        "ok": not issues,
        "capture": str(capture.resolve()),
        "width": width,
        "height": height,
        "metrics": metrics,
        "thresholds": {
            "max_bottom_near_black_ratio": spec.max_bottom_near_black_ratio,
            "min_bottom_non_black_ratio": spec.min_bottom_non_black_ratio,
            "min_full_frame_non_black_ratio": spec.min_full_frame_non_black_ratio,
            "near_black_luminance": spec.near_black_luminance,
        },
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated capture composition quality gates.")
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--spec", action="append", default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    specs = args.spec or sorted(QUALITY_SPECS)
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
