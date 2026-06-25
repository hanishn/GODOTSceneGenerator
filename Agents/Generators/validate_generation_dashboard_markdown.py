from __future__ import annotations

import argparse
import json
from pathlib import Path


def composition_count_blocks(dashboard_json: Path) -> list[dict]:
    dashboard = json.loads(dashboard_json.read_text(encoding="utf-8"))
    blocks = []
    for item in dashboard.get("complexity_ladder", []):
        counts = item.get("composition_counts") or {}
        if counts:
            blocks.append({
                "name": item.get("name", ""),
                "counts": counts,
            })
    return blocks


def heading_context(text: str, heading: str, line_count: int = 6) -> list[str]:
    lines = text.splitlines()
    try:
        heading_index = lines.index(heading)
    except ValueError:
        return []
    return lines[heading_index + 1:heading_index + 1 + line_count]


def has_count_table_shape(lines: list[str]) -> bool:
    normalized = [line.strip() for line in lines if line.strip()]
    return "| Count | Value |" in normalized and "|---|---:|" in normalized


def validate(markdown_path: Path, dashboard_json: Path) -> dict:
    text = markdown_path.read_text(encoding="utf-8") if markdown_path.exists() else ""
    issues: list[str] = []
    if not markdown_path.exists():
        issues.append(f"dashboard markdown missing: {markdown_path}")
    if not dashboard_json.exists():
        issues.append(f"dashboard json missing: {dashboard_json}")
        blocks: list[dict] = []
    else:
        blocks = composition_count_blocks(dashboard_json)

    required_row_count = sum(len(block["counts"]) for block in blocks)
    if blocks and "## Composition Count Contracts" not in text:
        issues.append("missing Composition Count Contracts section")
    for block in blocks:
        heading = f"### `{block['name']}`"
        if heading not in text:
            issues.append(f"missing composition count heading: {heading}")
        elif not has_count_table_shape(heading_context(text, heading)):
            issues.append(f"malformed composition count table for {block['name']}: expected Count/Value table header")
        for key, value in block["counts"].items():
            row = f"| `{key}` | {value} |"
            if row not in text:
                issues.append(f"missing composition count row for {block['name']}: {row}")
    return {
        "ok": not issues,
        "dashboard_markdown": str(markdown_path.resolve()),
        "dashboard_json": str(dashboard_json.resolve()),
        "composition_count_block_count": len(blocks),
        "required_row_count": required_row_count,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated dashboard Markdown exposes composition count contracts.")
    parser.add_argument("dashboard_markdown", type=Path)
    parser.add_argument("--dashboard-json", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = validate(args.dashboard_markdown, args.dashboard_json)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": report["ok"],
        "composition_count_block_count": report["composition_count_block_count"],
        "required_row_count": report["required_row_count"],
        "dashboard_markdown": report["dashboard_markdown"],
    }, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
