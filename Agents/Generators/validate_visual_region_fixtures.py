from __future__ import annotations

import argparse
import json
import shutil
import struct
import zlib
from pathlib import Path

from validate_visual_regions import REGION_SPECS, validate_spec


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FIXTURE_ROOT = ROOT / "Agents" / "Generators" / "fixtures" / "visual_regions"


def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)


def write_rgba_png(path: Path, width: int, height: int, fill: tuple[int, int, int, int]) -> None:
    rows = bytearray()
    pixel = bytes(fill)
    for _y in range(height):
        rows.append(0)
        rows.extend(pixel * width)
    data = bytearray(b"\x89PNG\r\n\x1a\n")
    data += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    data += png_chunk(b"IDAT", zlib.compress(bytes(rows), 9))
    data += png_chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def fixture_capture_path(root: Path, spec: str) -> Path:
    return root / spec / "captures" / f"{spec}.png"


def build_fixtures(fixture_root: Path, good_root: Path | None) -> dict:
    if fixture_root.exists():
        shutil.rmtree(fixture_root)
    created: list[dict] = []

    dark_fill = (3, 4, 6, 255)
    specs = sorted(REGION_SPECS)

    for spec in specs:
        capture = fixture_capture_path(fixture_root / "blank_regions", spec)
        write_rgba_png(capture, 960, 540, dark_fill)
        created.append({
            "name": f"blank_regions/{spec}",
            "spec": spec,
            "capture": str(capture.resolve()),
            "expected_failure": True,
            "expected_issue_substrings": ["unique RGB samples", "luminance range", "non-background ratio"],
        })

    if good_root is not None:
        for spec in specs:
            source = good_root / spec / "captures" / f"{spec}.png"
            target = fixture_capture_path(fixture_root / "copied_good", spec)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            created.append({
                "name": f"copied_good/{spec}",
                "spec": spec,
                "capture": str(target.resolve()),
                "expected_failure": False,
                "expected_issue_substrings": [],
            })

    manifest = {
        "fixture_root": str(fixture_root.resolve()),
        "good_root": str(good_root.resolve()) if good_root else None,
        "fixtures": created,
    }
    (fixture_root / "visual-region-fixtures.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def validate_fixture_group(root: Path, spec: str, expected_failure: bool, expected_issue_substrings: list[str]) -> dict:
    result = validate_spec(root, spec)
    issues = result.get("issues", [])
    missing_substrings = [
        expected
        for expected in expected_issue_substrings
        if not any(expected in issue for issue in issues)
    ]
    expectation_met = (not result["ok"]) if expected_failure else result["ok"]
    return {
        "root": str(root.resolve()),
        "spec": spec,
        "ok": expectation_met and not missing_substrings,
        "validator_ok": result["ok"],
        "expected_failure": expected_failure,
        "expected_issue_substrings": expected_issue_substrings,
        "missing_expected_issue_substrings": missing_substrings,
        "issues": issues,
        "regions": result.get("regions", []),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and validate visual-region negative fixtures.")
    parser.add_argument("--fixture-root", type=Path, default=DEFAULT_FIXTURE_ROOT)
    parser.add_argument("--good-root", type=Path, default=None, help="Optional generated root containing known-good captures to copy as positive fixtures.")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    manifest = build_fixtures(args.fixture_root, args.good_root)
    results = []
    for fixture in manifest["fixtures"]:
        group_root = args.fixture_root / fixture["name"].split("/")[0]
        results.append(validate_fixture_group(
            group_root,
            fixture["spec"],
            fixture["expected_failure"],
            fixture["expected_issue_substrings"],
        ))
    report = {
        "ok": all(item["ok"] for item in results),
        "fixture_root": str(args.fixture_root.resolve()),
        "fixture_count": len(results),
        "results": results,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "fixture_count": report["fixture_count"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
