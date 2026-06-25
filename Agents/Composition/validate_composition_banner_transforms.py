from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


SPEC_NAME = "composition_fantasy_camp_3d"
SNAPSHOT_REL = Path("captures/composition_fantasy_camp_3d_banner_transforms.json")
REQUIRED_LABELS = ["low", "high", "final"]
REQUIRED_BANNERS = ["CampBanner_01", "CampBanner_02"]
REQUIRED_CHANNELS = ["position", "rotation_degrees", "scale"]


def issue(severity: str, code: str, message: str, path: Path | None = None) -> dict:
    return {
        "severity": severity,
        "code": code,
        "message": message,
        "path": str(path) if path else None,
    }


def distance(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((float(a[index]) - float(b[index])) ** 2 for index in range(3)))


def validate_project(project: Path) -> dict:
    project = project.resolve()
    snapshot_path = project / SNAPSHOT_REL
    issues: list[dict] = []

    if project.name != SPEC_NAME:
        issues.append(issue("error", "banner-transform-unexpected-project-name", f"Expected project directory named {SPEC_NAME}.", project))
    if not snapshot_path.exists():
        issues.append(issue("error", "banner-transform-missing-snapshot-json", f"Missing {SNAPSHOT_REL}.", snapshot_path))
        return {
            "ok": False,
            "project": str(project),
            "snapshot_path": str(snapshot_path),
            "issues": issues,
        }

    try:
        data = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        issues.append(issue("error", "banner-transform-invalid-json", f"Snapshot JSON is invalid: {exc}", snapshot_path))
        data = {}

    for label in REQUIRED_LABELS:
        if label not in data:
            issues.append(issue("error", "banner-transform-missing-label", f"Missing snapshot label {label}.", snapshot_path))

    deltas: dict[str, dict[str, float]] = {}
    for banner in REQUIRED_BANNERS:
        deltas[banner] = {}
        for label in REQUIRED_LABELS:
            snapshot = data.get(label, {})
            banners = snapshot.get("banners", {}) if isinstance(snapshot, dict) else {}
            if banner not in banners:
                issues.append(issue("error", "banner-transform-missing-banner", f"Missing {banner} in {label} snapshot.", snapshot_path))
                continue
            for channel in REQUIRED_CHANNELS:
                value = banners[banner].get(channel)
                if not isinstance(value, list) or len(value) != 3 or not all(isinstance(item, (int, float)) for item in value):
                    issues.append(issue("error", "banner-transform-invalid-channel", f"{label}.{banner}.{channel} must be a 3-number array.", snapshot_path))

        low = data.get("low", {}).get("banners", {}).get(banner, {})
        high = data.get("high", {}).get("banners", {}).get(banner, {})
        final = data.get("final", {}).get("banners", {}).get(banner, {})
        for channel in REQUIRED_CHANNELS:
            low_value = low.get(channel)
            high_value = high.get(channel)
            final_value = final.get(channel)
            if isinstance(low_value, list) and isinstance(high_value, list) and len(low_value) == 3 and len(high_value) == 3:
                delta = distance(low_value, high_value)
                deltas[banner][f"{channel}_low_high_delta"] = delta
                if delta <= 0.01:
                    issues.append(issue("error", "banner-transform-low-high-delta-too-small", f"{banner}.{channel} low/high delta too small: {delta:.6f}.", snapshot_path))
            if isinstance(high_value, list) and isinstance(final_value, list) and len(high_value) == 3 and len(final_value) == 3:
                final_delta = distance(high_value, final_value)
                deltas[banner][f"{channel}_high_final_delta"] = final_delta
                if final_delta > 0.001:
                    issues.append(issue("error", "banner-transform-final-not-high", f"{banner}.{channel} final should match high after seek 0.5, delta: {final_delta:.6f}.", snapshot_path))

    times = {
        label: data.get(label, {}).get("time")
        for label in REQUIRED_LABELS
        if isinstance(data.get(label), dict)
    }
    if times.get("low") != 0.0 or times.get("high") != 0.5 or times.get("final") != 0.5:
        issues.append(issue("error", "banner-transform-wrong-times", f"Expected times low=0.0 high=0.5 final=0.5, found {times}.", snapshot_path))

    return {
        "ok": not any(item["severity"] == "error" for item in issues),
        "project": str(project),
        "feature_capability": "runtime_banner_transform_snapshot_validation",
        "snapshot_path": str(snapshot_path),
        "required_labels": REQUIRED_LABELS,
        "required_banners": REQUIRED_BANNERS,
        "required_channels": REQUIRED_CHANNELS,
        "times": times,
        "deltas": deltas,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate runtime banner transform snapshots emitted by the Godot composition scene.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = validate_project(args.project)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "project": report["project"], "snapshot_path": report["snapshot_path"], "issues": report["issues"]}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
