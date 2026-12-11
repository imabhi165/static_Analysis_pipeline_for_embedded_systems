#!/usr/bin/env python3
"""Generate an HTML and JSON summary from cppcheck's MISRA XML report."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_XML = PROJECT_ROOT / "build" / "cppcheck_output.xml"
DEFAULT_HTML = PROJECT_ROOT / "build" / "misra_report.html"
DEFAULT_JSON = PROJECT_ROOT / "build" / "report_summary.json"
MISRA_ID = re.compile(r"^misra-c2012-(\\d+(?:\\.\\d+)*)$", re.IGNORECASE)


def parse_cppcheck_output(xml_file: Path) -> list[dict[str, str]]:
    """Return only MISRA C:2012 addon diagnostics from a cppcheck XML file."""
    if not xml_file.is_file():
        raise FileNotFoundError(f"cppcheck XML report not found: {xml_file}")

    try:
        root = ET.parse(xml_file).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"Invalid cppcheck XML in {xml_file}: {exc}") from exc

    violations: list[dict[str, str]] = []
    for error in root.findall(".//error"):
        error_id = error.get("id", "")
        match = MISRA_ID.match(error_id)
        if not match:
            continue

        location = error.find("location")
        file_path = location.get("file", "Unknown") if location is not None else "Unknown"
        line_number = location.get("line", "?") if location is not None else "?"
        violations.append(
            {
                "rule": match.group(1),
                "file": Path(file_path).name if file_path != "Unknown" else "Unknown",
                "full_path": file_path,
                "line": line_number,
                "severity": error.get("severity", "unknown"),
                "message": error.get("msg", "No message"),
                "id": error_id,
            }
        )

    return sorted(
        violations,
        key=lambda item: (
            item["full_path"].lower(),
            item["line"].zfill(10) if item["line"].isdigit() else item["line"],
            item["rule"],
        ),
    )


def build_summary(violations: list[dict[str, str]]) -> dict:
    """Build a compact machine-readable summary."""
    rules = Counter(item["rule"] for item in violations)
    files = Counter(item["full_path"] for item in violations)
    severities = Counter(item["severity"] for item in violations)
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "standard": "MISRA C:2012",
        "source": "cppcheck MISRA addon",
        "total_misra_findings": len(violations),
        "unique_rules": len(rules),
        "affected_files": len(files),
        "severity_counts": dict(sorted(severities.items())),
        "rule_counts": dict(sorted(rules.items())),
        "file_counts": dict(sorted(files.items())),
        "violations": violations,
    }


def render_html(summary: dict) -> str:
    """Render a self-contained HTML report with escaped diagnostic content."""
    violations = summary["violations"]
    total = summary["total_misra_findings"]

    if violations:
        rows = []
        for item in violations:
            rows.append(
                "<tr>"
                f"<td><code>{html.escape(item['rule'])}</code></td>"
                f"<td>{html.escape(item['file'])}</td>"
                f"<td>{html.escape(item['line'])}</td>"
                f"<td>{html.escape(item['severity'])}</td>"
                f"<td>{html.escape(item['message'])}</td>"
                "</tr>"
            )
        table_body = "\\n".join(rows)
    else:
        table_body = (
            '<tr><td colspan="5" class="empty">'
            "No MISRA C:2012 findings were reported."
            "</td></tr>"
        )

    generated = html.escape(summary["generated_at_utc"])
    status_class = "warning" if total else "success"
    status_text = "Findings detected" if total else "No findings detected"

    return f\'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MISRA C:2012 Static Analysis Report</title>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, -apple-system, Segoe UI, sans-serif; }}
    body {{ margin: 0; padding: 2rem; background: #f5f7fa; color: #172033; }}
    main {{ max-width: 1100px; margin: 0 auto; }}
    h1 {{ margin-bottom: .35rem; }}
    .muted {{ color: #596579; }}
    .summary {{ display: flex; flex-wrap: wrap; gap: 1rem; margin: 1.5rem 0; }}
    .metric {{ background: white; border: 1px solid #dce2ea; border-radius: 10px; padding: 1rem 1.25rem; min-width: 150px; }}
    .metric strong {{ display: block; font-size: 1.6rem; }}
    .status {{ display: inline-block; border-radius: 999px; padding: .35rem .75rem; font-weight: 600; }}
    .warning {{ background: #fff1d6; color: #815000; }}
    .success {{ background: #dff6e8; color: #145c32; }}
    .table-wrap {{ overflow-x: auto; background: white; border: 1px solid #dce2ea; border-radius: 10px; }}
    table {{ border-collapse: collapse; width: 100%; min-width: 760px; }}
    th, td {{ text-align: left; padding: .8rem; border-bottom: 1px solid #e8ecf2; vertical-align: top; }}
    th {{ background: #eef2f7; }}
    tr:last-child td {{ border-bottom: 0; }}
    code {{ background: #eef2f7; padding: .12rem .3rem; border-radius: 4px; }}
    .empty {{ text-align: center; padding: 2rem; color: #596579; }}
    footer {{ margin-top: 1rem; font-size: .9rem; color: #596579; }}
  </style>
</head>
<body>
<main>
  <h1>MISRA C:2012 Static Analysis</h1>
  <p class="muted">Generated by the cppcheck MISRA addon · {generated}</p>
  <p><span class="status {status_class}">{status_text}</span></p>
  <section class="summary" aria-label="Report summary">
    <div class="metric"><span class="muted">MISRA findings</span><strong>{total}</strong></div>
    <div class="metric"><span class="muted">Unique rules</span><strong>{summary["unique_rules"]}</strong></div>
    <div class="metric"><span class="muted">Affected files</span><strong>{summary["affected_files"]}</strong></div>
  </section>
  <h2>Findings</h2>
  <div class="table-wrap">
    <table>
      <thead><tr><th>Rule</th><th>File</th><th>Line</th><th>Severity</th><th>Message</th></tr></thead>
      <tbody>
        {table_body}
      </tbody>
    </table>
  </div>
  <footer>This is an educational static-analysis report, not a certification or proof of MISRA compliance.</footer>
</main>
</body>
</html>
\'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml", type=Path, default=DEFAULT_XML, help="cppcheck XML input")
    parser.add_argument("--html", type=Path, default=DEFAULT_HTML, help="HTML report output")
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON, help="JSON summary output")
    args = parser.parse_args()

    try:
        violations = parse_cppcheck_output(args.xml)
        summary = build_summary(violations)
        html_path = args.html.resolve()
        json_path = args.json.resolve()
        html_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(render_html(summary), encoding="utf-8")
        json_path.write_text(json.dumps(summary, indent=2) + "\\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"MISRA findings: {len(violations)}")
    print(f"HTML report: {html_path}")
    print(f"JSON summary: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
\n