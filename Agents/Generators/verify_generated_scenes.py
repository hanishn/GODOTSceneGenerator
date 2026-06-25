from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
GODOT = Path(os.environ.get("GODOT_CONSOLE", "")) if os.environ.get("GODOT_CONSOLE") else ROOT / "Engine" / "4.7-stable-win64" / "Godot_v4.7-stable_win64_console.exe"
LINTER = ROOT / "Agents" / "Linters" / "lint_godot_project_scenes.py"
DEFAULT_GENERATED = ROOT / "GeneratedScenes"
DEFAULT_EVIDENCE = ROOT / "Agents" / "GenerationEvidence"


def sha256(path: Path) -> str | None:
    if not path.exists() or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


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


def png_pixel_variation(data: bytes, width: int, height: int, bit_depth: int, color_type: int) -> dict:
    if bit_depth != 8 or color_type not in {0, 2, 4, 6}:
        return {
            "checked": False,
            "reason": f"Unsupported PNG bit depth/color type for variation check: {bit_depth}/{color_type}",
        }

    channels_by_type = {0: 1, 2: 3, 4: 2, 6: 4}
    channels = channels_by_type[color_type]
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

    try:
        raw = zlib.decompress(bytes(compressed))
    except zlib.error as exc:
        return {"checked": False, "reason": f"Could not decompress PNG IDAT data: {exc}"}

    rows: list[bytearray] = []
    offset = 0
    previous = bytearray(row_bytes)
    for _y in range(height):
        if offset + 1 + row_bytes > len(raw):
            return {"checked": False, "reason": "PNG pixel data ended before expected rows were decoded."}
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
                return {"checked": False, "reason": f"Unsupported PNG row filter: {filter_type}"}
        rows.append(reconstructed)
        previous = reconstructed

    sample_step_x = max(1, width // 96)
    sample_step_y = max(1, height // 54)
    colors: set[tuple[int, int, int]] = set()
    luminance_values: list[int] = []
    for y in range(0, height, sample_step_y):
        row = rows[y]
        for x in range(0, width, sample_step_x):
            idx = x * channels
            if color_type == 0:
                r = g = b = row[idx]
            elif color_type == 2:
                r, g, b = row[idx], row[idx + 1], row[idx + 2]
            elif color_type == 4:
                r = g = b = row[idx]
            else:
                r, g, b = row[idx], row[idx + 1], row[idx + 2]
            colors.add((r, g, b))
            luminance_values.append((r * 299 + g * 587 + b * 114) // 1000)

    unique_colors = len(colors)
    luminance_range = max(luminance_values) - min(luminance_values) if luminance_values else 0
    return {
        "checked": True,
        "sampled_pixels": len(luminance_values),
        "unique_rgb_samples": unique_colors,
        "luminance_range": luminance_range,
        "nonblank": unique_colors >= 8 and luminance_range >= 24,
    }


def png_info(path: Path) -> dict:
    if not path.exists() or not path.is_file():
        return {"exists": False, "valid_png": False}
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return {"exists": True, "valid_png": False, "size_bytes": len(data)}
    width, height = struct.unpack(">II", data[16:24])
    bit_depth = data[24]
    color_type = data[25]
    variation = png_pixel_variation(data, width, height, bit_depth, color_type)
    return {
        "exists": True,
        "valid_png": True,
        "size_bytes": len(data),
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "nontrivial_size": len(data) > 2048,
        "expected_dimensions": width >= 320 and height >= 180,
        "pixel_variation": variation,
    }


def run_command(command: list[str], cwd: Path, timeout: int) -> dict:
    start = time.time()
    try:
        proc = subprocess.run(command, cwd=str(cwd), text=True, capture_output=True, timeout=timeout)
        return {
            "command": command,
            "cwd": str(cwd),
            "returncode": proc.returncode,
            "duration_seconds": round(time.time() - start, 3),
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "timeout": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": command,
            "cwd": str(cwd),
            "returncode": 124,
            "duration_seconds": round(time.time() - start, 3),
            "stdout": exc.stdout or "",
            "stderr": exc.stderr or "",
            "timeout": True,
            "timeout_seconds": timeout,
        }


def verify_project(project: Path, evidence_root: Path, run_godot: bool = True) -> dict:
    project = project.resolve()
    name = project.name
    evidence_dir = evidence_root / name
    evidence_dir.mkdir(parents=True, exist_ok=True)
    lint_report = evidence_dir / "scene-lint.json"
    lint = run_command([sys.executable, str(LINTER), str(project), "--json-out", str(lint_report)], ROOT, 60)
    capture = project / "captures" / f"{name}.png"
    if capture.exists():
        capture.unlink()
    godot = None
    if run_godot and lint["returncode"] == 0:
        godot = run_command([str(GODOT), "--audio-driver", "Dummy", "--path", str(project)], project, 90)
    files = {
        "project": str(project),
        "project_godot_hash": sha256(project / "project.godot"),
        "main_scene_hash": sha256(project / "scenes" / "main.tscn"),
        "main_script_hash": sha256(project / "scripts" / "main.gd"),
        "capture": str(capture),
        "capture_exists": capture.exists(),
        "capture_hash": sha256(capture),
        "capture_png": png_info(capture),
    }
    if name in {"strategy_lighting_3d", "animation_player_3d"}:
        frame_paths = {
            "start": project / "captures" / f"{name}_start.png",
            "mid": project / "captures" / f"{name}_mid.png",
            "end": capture,
        }
        frame_hashes = {key: sha256(path) for key, path in frame_paths.items()}
        frame_infos = {key: png_info(path) for key, path in frame_paths.items()}
        frame_ok = all(info.get("valid_png") and info.get("pixel_variation", {}).get("nonblank") for info in frame_infos.values())
        frames_differ = len({value for value in frame_hashes.values() if value}) == len(frame_hashes)
        files["animation_frames"] = {
            key: {
                "path": str(path),
                "hash": frame_hashes[key],
                "png": frame_infos[key],
            }
            for key, path in frame_paths.items()
        }
        files["animation_frame_contract"] = {
            "ok": frame_ok and frames_differ,
            "frames_differ": frames_differ,
        }
    pass_line = godot is not None and "GENERATED_SCENE: PASS" in godot.get("stdout", "")
    godot_stderr = godot.get("stderr", "") if godot is not None else ""
    godot_error_output = "ERROR:" in godot_stderr or "SCRIPT ERROR:" in godot_stderr
    variation = files["capture_png"].get("pixel_variation", {})
    capture_ok = (
        files["capture_png"].get("valid_png")
        and files["capture_png"].get("nontrivial_size")
        and files["capture_png"].get("expected_dimensions")
        and variation.get("checked")
        and variation.get("nonblank")
    )
    animation_contract_ok = files.get("animation_frame_contract", {}).get("ok", True)
    ok = lint["returncode"] == 0 and (not run_godot or (godot is not None and godot["returncode"] == 0 and not godot_error_output and pass_line and capture_ok and animation_contract_ok))
    result = {
        "project": str(project),
        "ok": ok,
        "lint": lint,
        "godot": godot,
        "files": files,
        "failure_rules_to_add": [],
    }
    if lint["returncode"] != 0:
        result["failure_rules_to_add"].append("Inspect lint JSON and convert any accepted malformed scene pattern into a generator rule or linter check.")
    if godot is not None and godot["returncode"] != 0:
        result["failure_rules_to_add"].append("Godot runtime failed. Add a linter/generator rule for the first parse/runtime error in stdout/stderr.")
    if godot is not None and godot_error_output:
        result["failure_rules_to_add"].append("Godot emitted ERROR or SCRIPT ERROR on stderr. Fix generated resources/scripts even if the process returned 0.")
    if godot is not None and godot.get("timeout"):
        result["failure_rules_to_add"].append("Godot runtime timed out. Add generator rule requiring deterministic quit path after capture or failure.")
    if godot is not None and godot["returncode"] == 0 and not pass_line:
        result["failure_rules_to_add"].append("Godot exited successfully but did not print GENERATED_SCENE: PASS. Add generator rule requiring explicit pass marker after runtime assertions.")
    if godot is not None and not capture.exists():
        result["failure_rules_to_add"].append("Godot run did not produce viewport capture. Add generator rule requiring capture script and captures directory.")
    if godot is not None and capture.exists() and not capture_ok:
        result["failure_rules_to_add"].append("Capture exists but failed PNG/dimension/size checks. Add generator rule for real viewport rendering before quit.")
    if godot is not None and capture.exists() and variation.get("checked") and not variation.get("nonblank"):
        result["failure_rules_to_add"].append("Capture is valid PNG but has too little sampled pixel variation. Add generator rule requiring visible foreground/background contrast.")
    if godot is not None and name in {"strategy_lighting_3d", "animation_player_3d"} and not animation_contract_ok:
        result["failure_rules_to_add"].append(f"{name} did not produce distinct nonblank start/mid/end captures. Add generator/runtime rule for visible animation deltas before Golden promotion.")
    (evidence_dir / "verification.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def iter_projects(root: Path) -> list[Path]:
    return sorted(path for path in root.iterdir() if path.is_dir() and (path / "project.godot").exists())


def main() -> int:
    parser = argparse.ArgumentParser(description="Run lint and Godot verification for generated scene projects.")
    parser.add_argument("paths", nargs="*", type=Path, help="Specific projects or generated root. Defaults to G:\\Projects\\GODOT\\GeneratedScenes.")
    parser.add_argument("--evidence-root", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--lint-only", action="store_true")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    if args.paths:
        projects: list[Path] = []
        for path in args.paths:
            if (path / "project.godot").exists():
                projects.append(path)
            else:
                projects.extend(iter_projects(path))
    else:
        projects = iter_projects(DEFAULT_GENERATED)

    results = [verify_project(project, args.evidence_root, run_godot=not args.lint_only) for project in projects]
    report = {
        "ok": all(item["ok"] for item in results),
        "project_count": len(results),
        "evidence_root": str(args.evidence_root.resolve()),
        "results": results,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "project_count": report["project_count"], "evidence_root": report["evidence_root"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
