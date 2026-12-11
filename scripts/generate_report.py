#!/usr/bin/env python3
"""
MISRA Report Generator - Converts cppcheck output to beautiful HTML
All files are read from and written to the build directory
"""

import xml.etree.ElementTree as ET
import html
import re
import os
import json
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BUILD_DIR = PROJECT_ROOT / 'build'


def parse_cppcheck_output(xml_file):
    """Parse cppcheck XML and retain only MISRA C:2012 addon diagnostics."""
    violations = []
    xml_path = Path(xml_file)

    if not xml_path.exists():
        xml_path = BUILD_DIR / xml_file
        if not xml_path.exists():
            return violations

    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        for error in root.findall('.//error'):
            error_id = error.get('id', '').lower()
            if not error_id.startswith('misra-c2012-'):
                continue

            location = error.find('location')
            file_path = location.get('file', 'Unknown') if location is not None else 'Unknown'
            line_num = location.get('line', '?') if location is not None else '?'
            msg = error.get('msg', 'No message')
            severity = error.get('severity', 'style')

            # cppcheck MISRA addon IDs use the form misra-c2012-<rule>.
            rule_match = re.search(r'misra-c2012-(\\d+\\.\\d+)', error_id)
            rule = rule_match.group(1) if rule_match else error_id

            violations.append({
                'rule': rule,
                'file': os.path.basename(file_path),
                'full_path': file_path,
                'line': line_num,
                'severity': severity,
                'message': html.escape(msg[:200])
            })
    except (ET.ParseError, OSError) as exc:
        print(f"Error parsing cppcheck output: {exc}")

    return violations
)