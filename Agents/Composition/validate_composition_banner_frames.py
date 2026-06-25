from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path


SPEC_NAME = "composition_fantasy_camp_3d"
FRAME_NAMES = {
    "low": f"{SPEC_NAME}_banner_low.png",
    "high": f"{SPEC_NAME}_banner_high.png",
    "final": f"{SPEC_NAME}.png",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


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


def read_png_rgba(path: Path) -> tuple[int, int, list[bytearray]]:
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
        previous = reconstructed
        if channels == 4:
            rows.append(reconstructed)
        else:
            rgba = bytearray()
            for idx in range(0, len(reconstructed), 3):
                rgba.extend(reconstructed[idx:idx + 3])
                rgba.append(255)
            rows.append(rgba)
    return width, height, rows


def region_samples(width: int, height: int, rows: list[bytearray]) -> list[tuple[int, int, int]]:
    x0 = int(width * 0.09)
    x1 = int(width * 0.90)
    y0 = int(height * 0.22)
    y1 = int(height * 0.62)
    step_x = max(1, (x1 - x0) // 140)
    step_y = max(1, (y1 - y0) // 90)
    samples: list[tuple[int, int, int]] = []
    for y in range(y0, y1, step_y):
        row = rows[y]
        for x in range(x0, x1, step_x):
            idx = x * 4
            samples.append((row[idx], row[idx + 1], row[idx + 2]))
    return samples


def sample_metrics(samples: list[tuple[int, int, int]]) -> dict:
    luminance_values = [(r * 299 + g * 587 + b * 114) // 1000 for r, g, b in samples]
    red_banner_pixels = sum(1 for r, g, b in samples if r >= 70 and r > g * 1.25 and r > b * 1.20)
    return {
        "sample_count": len(samples),
        "mean_red": round(sum(r for r, _g, _b in samples) / len(samples), 3),
        "mean_green": round(sum(g for _r, g, _b in samples) / len(samples), 3),
        "mean_blue": round(sum(b for _r, _g, b in samples) / len(samples), 3),
        "mean_luminance": round(sum(luminance_values) / len(luminance_values), 3),
        "luminance_range": max(luminance_values) - min(luminance_values),
        "red_banner_pixel_ratio": round(red_banner_pixels / len(samples), 4),
    }


def compare_samples(low: list[tuple[int, int, int]], high: list[tuple[int, int, int]]) -> dict:
    changed_pixels = 0
    total_rgb_delta = 0
    total_luminance_delta = 0
    for low_rgb, high_rgb in zip(low, high):
        rgb_delta = sum(abs(high_rgb[idx] - low_rgb[idx]) for idx in range(3))
        low_lum = (low_rgb[0] * 299 + low_rgb[1] * 587 + low_rgb[2] * 114) // 1000
        high_lum = (high_rgb[0] * 299 + high_rgb[1] * 587 + high_rgb[2] * 114) // 1000
        total_rgb_delta += rgb_delta
        total_luminance_delta += abs(high_lum - low_lum)
        if rgb_delta >= 10:
            changed_pixels += 1
    count = len(low)
    return {
        "sample_count": count,
        "changed_pixel_ratio": round(changed_pixels / count, 4),
        "mean_rgb_delta": round(total_rgb_delta / count, 3),
        "mean_luminance_delta": round(total_luminance_delta / count, 3),
    }


def validate_project(project: Path) -> dict:
    project = project.resolve()
    captures = project / "captures"
    issues: list[str] = []
    frame_paths = {name: captures / filename for name, filename in FRAME_NAMES.items()}
    for name, path in frame_paths.items():
        if not path.exists():
            issues.append(f"missing {name} banner sway capture: {path}")
    if issues:
        return {"project": str(project), "ok": False, "frames": {name: str(path) for name, path in frame_paths.items()}, "issues": issues}

    decoded = {name: read_png_rgba(path) for name, path in frame_paths.items()}
    dimensions = {name: (width, height) for name, (width, height, _rows) in decoded.items()}
    if len(set(dimensions.values())) != 1:
        issues.append(f"banner sway frame dimensions differ: {dimensions}")

    hashes = {name: sha256(path) for name, path in frame_paths.items()}
    if hashes["low"] == hashes["high"]:
        issues.append("banner low and banner high captures have identical hashes")

    width, height, low_rows = decoded["low"]
    _high_width, _high_height, high_rows = decoded["high"]
    low_samples = region_samples(width, height, low_rows)
    high_samples = region_samples(width, height, high_rows)
    low_metrics = sample_metrics(low_samples)
    high_metrics = sample_metrics(high_samples)
    comparison = compare_samples(low_samples, high_samples)

    if comparison["changed_pixel_ratio"] < 0.010:
        issues.append(f"changed pixel ratio {comparison['changed_pixel_ratio']} below minimum 0.010")
    if comparison["mean_rgb_delta"] < 1.5:
        issues.append(f"mean RGB delta {comparison['mean_rgb_delta']} below minimum 1.5")
    if comparison["mean_luminance_delta"] < 0.9:
        issues.append(f"mean luminance delta {comparison['mean_luminance_delta']} below minimum 0.9")
    if max(low_metrics["red_banner_pixel_ratio"], high_metrics["red_banner_pixel_ratio"]) < 0.004:
        issues.append("banner region does not include enough red banner pixels for a meaningful sway check")

    return {
        "project": str(project),
        "feature_capability": "Banner sway animation with rendered low/high/final frame capture validation",
        "ok": not issues,
        "frames": {
            name: {
                "path": str(path),
                "hash": hashes[name],
                "dimensions": dimensions[name],
            }
            for name, path in frame_paths.items()
        },
        "low_metrics": low_metrics,
        "high_metrics": high_metrics,
        "comparison": comparison,
        "thresholds": {
            "changed_pixel_ratio_min": 0.010,
            "mean_rgb_delta_min": 1.5,
            "mean_luminance_delta_min": 0.9,
            "red_banner_pixel_ratio_min": 0.004,
        },
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate focused composition banner sway frame captures.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = validate_project(args.project)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "project": report["project"], "issues": report["issues"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
