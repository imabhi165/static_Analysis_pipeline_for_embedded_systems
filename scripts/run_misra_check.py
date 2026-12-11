#!/usr/bin/env python3
"""Run cppcheck with its MISRA C:2012 addon and write machine-readable reports.

The sample source intentionally contains MISRA findings. The command therefore
returns a non-zero status when MISRA findings are present, while preserving the
XML and text reports for inspection.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cppcheck", default="cppcheck", help="cppcheck executable")
    parser.add_argument("--source", type=Path, default=Path("src"))
    parser.add_argument("--include", type=Path, default=Path("include"))
    parser.add_argument("--xml-output", type=Path, default=Path("build/cppcheck_output.xml"))
    parser.add_argument("--text-output", type=Path, default=Path("build/misra_report.txt"))
    args = parser.parse_args()

    executable = shutil.which(args.cppcheck)
    if executable is None:
        print(f"ERROR: cppcheck executable not found: {args.cppcheck}", file=sys.stderr)
        return 2

    source = args.source.resolve()
    include = args.include.resolve()
    xml_path = args.xml_output.resolve()
    text_path = args.text_output.resolve()
    xml_path.parent.mkdir(parents=True, exist_ok=True)
    text_path.parent.mkdir(parents=True, exist_ok=True)

    command = [
        executable,
        "--quiet",
        "--enable=all",
        "--inconclusive",
        "--addon=misra",
        "--std=c99",
        "--suppress=missingIncludeSystem",
        "--xml",
        "--xml-version=2",
        f"-I{include}",
        str(source),
    ]

    print("Running:", " ".join(command))
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    xml_path.write_text(result.stderr, encoding="utf-8")

    if result.stdout.strip():
        print(result.stdout, end="")

    try:
        root = ET.fromstring(result.stderr)
    except ET.ParseError as exc:
        details = result.stderr.strip() or result.stdout.strip() or "cppcheck produced no XML output"
        text_path.write_text(
            f"cppcheck did not produce valid XML. Exit code: {result.returncode}\n{details}\n",
            encoding="utf-8",
        )
        print(f"ERROR: Could not parse cppcheck XML: {exc}", file=sys.stderr)
        print(f"Raw analyzer output saved to {xml_path}", file=sys.stderr)
        return result.returncode or 2

    findings = root.findall(".//error")
    misra_findings = [
        finding for finding in findings
        if "misra-c2012" in finding.get("id", "").lower()
        or "misra" in finding.get("id", "").lower()
    ]

    lines = [
        "MISRA C:2012 static-analysis report",
        f"Analyzer: {executable}",
        f"cppcheck exit code: {result.returncode}",
        f"Total cppcheck findings: {len(findings)}",
        f"MISRA findings: {len(misra_findings)}",
        "",
    ]
    for finding in misra_findings:
        location = finding.find("location")
        file_name = location.get("file", "unknown") if location is not None else "unknown"
        line_number = location.get("line", "?") if location is not None else "?"
        rule_id = finding.get("id", "unknown-rule")
        severity = finding.get("severity", "unknown")
        message = finding.get("msg", "No message")
        lines.append(f"{file_name}:{line_number}: [{severity}] {rule_id}: {message}")

    if not misra_findings:
        lines.append("No MISRA C:2012 findings were reported.")

    text_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"XML report:  {xml_path}")
    print(f"Text report: {text_path}")

    if result.returncode != 0:
        print(f"ERROR: cppcheck exited with status {result.returncode}", file=sys.stderr)
        return result.returncode
    if misra_findings:
        print(
            f"QUALITY GATE FAILED: {len(misra_findings)} MISRA finding(s). "
            "The sample intentionally contains violations for demonstration.",
            file=sys.stderr,
        )
        return 1

    print("QUALITY GATE PASSED: no MISRA C:2012 findings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
