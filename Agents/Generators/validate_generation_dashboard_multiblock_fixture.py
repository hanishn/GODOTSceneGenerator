from __future__ import annotations

import argparse
import json
from pathlib import Path

from validate_generation_dashboard_markdown import validate


SYNTHETIC_DASHBOARD = {
    "complexity_ladder": [
        {
            "name": "composition_fantasy_camp_3d",
            "composition_counts": {
                "camp_banners": 2,
                "foreground_gear_bundles": 2,
            },
        },
        {
            "name": "composition_synthetic_market_3d",
            "composition_counts": {
                "market_stalls": 3,
                "lanterns": 5,
            },
        },
    ]
}


def markdown_for_dashboard(include_second_block: bool = True) -> str:
    blocks = [
        "# Synthetic Generation Dashboard",
        "",
        "## Composition Count Contracts",
        "",
        "### `composition_fantasy_camp_3d`",
        "",
        "| Count | Value |",
        "|---|---:|",
        "| `camp_banners` | 2 |",
        "| `foreground_gear_bundles` | 2 |",
    ]
    if include_second_block:
        blocks.extend([
            "",
            "### `composition_synthetic_market_3d`",
            "",
            "| Count | Value |",
            "|---|---:|",
            "| `market_stalls` | 3 |",
            "| `lanterns` | 5 |",
        ])
    blocks.append("")
    return "\n".join(blocks)


def run_fixture(evidence_root: Path) -> dict:
    evidence_root.mkdir(parents=True, exist_ok=True)
    dashboard_json = evidence_root / "synthetic-multiblock-dashboard.json"
    good_markdown = evidence_root / "synthetic-multiblock-dashboard.md"
    missing_second_markdown = evidence_root / "synthetic-multiblock-dashboard-missing-second-block.md"

    dashboard_json.write_text(json.dumps(SYNTHETIC_DASHBOARD, indent=2), encoding="utf-8", newline="\n")
    good_markdown.write_text(markdown_for_dashboard(include_second_block=True), encoding="utf-8", newline="\n")
    missing_second_markdown.write_text(markdown_for_dashboard(include_second_block=False), encoding="utf-8", newline="\n")

    positive = validate(good_markdown, dashboard_json)
    negative = validate(missing_second_markdown, dashboard_json)
    expected_issue = "missing composition count heading: ### `composition_synthetic_market_3d`"
    expectation_met = (
        positive["ok"] is True
        and positive["composition_count_block_count"] == 2
        and positive["required_row_count"] == 4
        and negative["ok"] is False
        and expected_issue in negative["issues"]
    )
    return {
        "ok": expectation_met,
        "expectation_met": expectation_met,
        "dashboard_json": str(dashboard_json.resolve()),
        "good_markdown": str(good_markdown.resolve()),
        "missing_second_block_markdown": str(missing_second_markdown.resolve()),
        "expected_issue": expected_issue,
        "positive": positive,
        "negative": negative,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthetic multi-block fixture for generated dashboard Markdown validation.")
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = run_fixture(args.evidence_root)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps({
        "ok": report["ok"],
        "expectation_met": report["expectation_met"],
        "positive_block_count": report["positive"]["composition_count_block_count"],
        "positive_required_row_count": report["positive"]["required_row_count"],
        "negative_issue_count": len(report["negative"]["issues"]),
    }, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
