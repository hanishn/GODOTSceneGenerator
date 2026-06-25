from __future__ import annotations

import argparse
import json
from pathlib import Path

from validate_visual_regions import REGION_SPECS, RegionSpec


LOW_MIN_UNIQUE_RGB = 5
LOW_MIN_LUMINANCE_RANGE = 35
LOW_MIN_NON_BACKGROUND_RATIO = 0.05
NEAR_THRESHOLD_RATIO = 1.25


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def ratio(actual: float, minimum: float) -> float | None:
    if minimum <= 0:
        return None
    return actual / minimum


def clamp_score(value: float, *, cap: float = 100.0) -> float:
    return round(max(0.0, min(cap, value)), 2)


def threshold_strength(spec: RegionSpec) -> float:
    unique_score = min(spec.min_unique_rgb / 250.0, 1.0)
    luminance_score = min(spec.min_luminance_range / 180.0, 1.0)
    fill_score = min(spec.min_non_background_ratio / 0.35, 1.0)
    return clamp_score((unique_score * 30.0) + (luminance_score * 30.0) + (fill_score * 40.0))


def evidence_margin(region: dict, spec: RegionSpec) -> float:
    checks: list[float] = []
    unique_ratio = ratio(float(region.get("unique_rgb_samples", 0)), float(spec.min_unique_rgb))
    luminance_ratio = ratio(float(region.get("luminance_range", 0)), float(spec.min_luminance_range))
    fill_ratio = ratio(float(region.get("non_background_ratio", 0)), float(spec.min_non_background_ratio))
    for value in (unique_ratio, luminance_ratio, fill_ratio):
        if value is not None:
            checks.append(min(value, 3.0) / 3.0)
    if not checks:
        return 0.0
    return clamp_score((sum(checks) / len(checks)) * 100.0)


def classify_region(region: dict, spec: RegionSpec) -> tuple[str, list[str]]:
    reasons: list[str] = []
    if spec.min_unique_rgb <= LOW_MIN_UNIQUE_RGB:
        reasons.append(f"low unique-rgb threshold ({spec.min_unique_rgb})")
    if spec.min_luminance_range <= LOW_MIN_LUMINANCE_RANGE:
        reasons.append(f"low luminance threshold ({spec.min_luminance_range})")
    if spec.min_non_background_ratio <= LOW_MIN_NON_BACKGROUND_RATIO:
        reasons.append(f"low non-background threshold ({spec.min_non_background_ratio:.3f})")

    unique_ratio = ratio(float(region.get("unique_rgb_samples", 0)), float(spec.min_unique_rgb))
    luminance_ratio = ratio(float(region.get("luminance_range", 0)), float(spec.min_luminance_range))
    fill_ratio = ratio(float(region.get("non_background_ratio", 0)), float(spec.min_non_background_ratio))
    near = []
    if unique_ratio is not None and unique_ratio < NEAR_THRESHOLD_RATIO:
        near.append("unique-rgb")
    if luminance_ratio is not None and luminance_ratio < NEAR_THRESHOLD_RATIO:
        near.append("luminance")
    if fill_ratio is not None and fill_ratio < NEAR_THRESHOLD_RATIO:
        near.append("non-background")
    if near:
        reasons.append("near pass threshold: " + ", ".join(near))

    strength = threshold_strength(spec)
    margin = evidence_margin(region, spec)
    if strength >= 65.0 and margin >= 70.0 and not near:
        band = "strong"
    elif strength >= 35.0 and margin >= 50.0 and len(reasons) <= 1:
        band = "moderate"
    else:
        band = "weak"
    return band, reasons


def matching_spec(spec_name: str, region_name: str) -> RegionSpec:
    for spec in REGION_SPECS[spec_name]:
        if spec.name == region_name:
            return spec
    raise KeyError(f"No visual-region spec for {spec_name}:{region_name}")


def analyze_report(report: dict) -> dict:
    analyzed_specs = []
    weak_regions = []
    unknown_specs = []
    missing_regions = []

    for result in report.get("results", []):
        spec_name = result.get("spec", "")
        if spec_name not in REGION_SPECS:
            unknown_specs.append(spec_name)
            continue
        expected_names = {spec.name for spec in REGION_SPECS[spec_name]}
        actual_names = {region.get("name", "") for region in result.get("regions", [])}
        missing = sorted(expected_names - actual_names)
        if missing:
            missing_regions.append({"spec": spec_name, "missing_regions": missing})

        region_rows = []
        band_order = {"weak": 0, "moderate": 1, "strong": 2}
        for region in result.get("regions", []):
            region_name = region.get("name", "")
            if region_name not in expected_names:
                continue
            spec = matching_spec(spec_name, region_name)
            band, reasons = classify_region(region, spec)
            strength = threshold_strength(spec)
            margin = evidence_margin(region, spec)
            quality_score = clamp_score((strength * 0.55) + (margin * 0.45))
            row = {
                "spec": spec_name,
                "region": region_name,
                "band": band,
                "quality_score": quality_score,
                "threshold_strength": strength,
                "evidence_margin": margin,
                "actual": {
                    "unique_rgb_samples": region.get("unique_rgb_samples"),
                    "luminance_range": region.get("luminance_range"),
                    "non_background_ratio": region.get("non_background_ratio"),
                },
                "minimums": {
                    "unique_rgb_samples": spec.min_unique_rgb,
                    "luminance_range": spec.min_luminance_range,
                    "non_background_ratio": spec.min_non_background_ratio,
                },
                "reasons": reasons,
            }
            region_rows.append(row)
            if band == "weak":
                weak_regions.append(row)

        if region_rows:
            weakest = min(region_rows, key=lambda row: row["quality_score"])
            average_score = round(sum(row["quality_score"] for row in region_rows) / len(region_rows), 2)
            weakest_band = min(region_rows, key=lambda row: band_order[row["band"]])["band"]
        else:
            weakest = None
            average_score = 0.0
            weakest_band = "weak"
        analyzed_specs.append({
            "spec": spec_name,
            "ok": result.get("ok") is True,
            "quality_band": weakest_band,
            "average_quality_score": average_score,
            "weakest_region": weakest,
            "regions": sorted(region_rows, key=lambda row: row["quality_score"]),
        })

    ranked_specs = sorted(analyzed_specs, key=lambda row: (row["average_quality_score"], row["spec"]))
    report_specs = {item.get("spec", "") for item in report.get("results", []) if item.get("spec")}
    missing_report_specs = sorted(set(REGION_SPECS) - report_specs)
    summary = {
        "ok": report.get("ok") is True and not unknown_specs and not missing_regions and not missing_report_specs,
        "source_project_root": report.get("project_root"),
        "spec_count": len(analyzed_specs),
        "region_count": sum(len(item["regions"]) for item in analyzed_specs),
        "weak_region_count": len(weak_regions),
        "strong_spec_count": sum(1 for item in analyzed_specs if item["quality_band"] == "strong"),
        "moderate_spec_count": sum(1 for item in analyzed_specs if item["quality_band"] == "moderate"),
        "weak_spec_count": sum(1 for item in analyzed_specs if item["quality_band"] == "weak"),
        "unknown_specs": unknown_specs,
        "missing_regions": missing_regions,
        "missing_report_specs": missing_report_specs,
    }
    return {
        **summary,
        "ranked_specs": ranked_specs,
        "weakest_regions": sorted(weak_regions, key=lambda row: row["quality_score"])[:30],
    }


def write_markdown(quality: dict, path: Path) -> None:
    lines = [
        "# Godot Visual Region Quality Report",
        "",
        f"Source project root: `{quality.get('source_project_root')}`",
        f"Overall status: `{'PASS' if quality.get('ok') else 'FAIL'}`",
        "",
        "## Summary",
        "",
        f"- Specs analyzed: `{quality['spec_count']}`",
        f"- Regions analyzed: `{quality['region_count']}`",
        f"- Weak regions: `{quality['weak_region_count']}`",
        f"- Strong specs: `{quality['strong_spec_count']}`",
        f"- Moderate specs: `{quality['moderate_spec_count']}`",
        f"- Weak specs: `{quality['weak_spec_count']}`",
        "",
        "## Weakest Specs",
        "",
        "| Rank | Spec | Band | Average score | Weakest region | Weakest score |",
        "|---:|---|---|---:|---|---:|",
    ]
    for index, item in enumerate(quality["ranked_specs"][:16], start=1):
        weakest = item.get("weakest_region") or {}
        lines.append(
            f"| {index} | `{item['spec']}` | `{item['quality_band']}` | "
            f"{item['average_quality_score']:.2f} | `{weakest.get('region', 'none')}` | "
            f"{float(weakest.get('quality_score', 0.0)):.2f} |"
        )

    lines.extend([
        "",
        "## Weakest Regions",
        "",
        "| Spec | Region | Score | Threshold strength | Evidence margin | Reasons |",
        "|---|---|---:|---:|---:|---|",
    ])
    for item in quality["weakest_regions"][:20]:
        reasons = "; ".join(item["reasons"]) if item["reasons"] else "none"
        lines.append(
            f"| `{item['spec']}` | `{item['region']}` | {item['quality_score']:.2f} | "
            f"{item['threshold_strength']:.2f} | {item['evidence_margin']:.2f} | {reasons} |"
        )

    lines.extend([
        "",
        "## Recommended Next Generator Work",
        "",
        "- Raise or replace regions that only check broad dot rows or sparse markers.",
        "- Add richer generated visible content to weak specs before tightening thresholds.",
        "- Prefer object-specific regions over background-wide regions when a scene feature has a clear visual signature.",
        "- Keep blank-negative fixtures and promotion guards unchanged.",
        "",
        "## Validation Notes",
        "",
        f"- Unknown specs: `{len(quality['unknown_specs'])}`",
        f"- Missing regions: `{len(quality['missing_regions'])}`",
        f"- Missing report specs: `{len(quality['missing_report_specs'])}`",
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Rank Godot visual-region validation quality and strictness.")
    parser.add_argument("visual_region_report", type=Path)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--markdown-out", type=Path, default=None)
    args = parser.parse_args()

    quality = analyze_report(read_json(args.visual_region_report))
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(quality, indent=2), encoding="utf-8")
    if args.markdown_out:
        write_markdown(quality, args.markdown_out)
    print(json.dumps({
        "ok": quality["ok"],
        "spec_count": quality["spec_count"],
        "region_count": quality["region_count"],
        "weak_region_count": quality["weak_region_count"],
        "weak_spec_count": quality["weak_spec_count"],
    }, indent=2))
    return 0 if quality["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

