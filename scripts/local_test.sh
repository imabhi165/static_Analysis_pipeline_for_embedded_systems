#!/usr/bin/env bash
# Local build, MISRA analysis, and HTML report generation.
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== Configure =="
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug || exit $?

echo "== Build =="
cmake --build build --parallel || exit $?

echo "== MISRA analysis =="
set +e
cmake --build build --target misra_check
MISRA_STATUS=$?
set -e

echo "== HTML report =="
if [ -s build/cppcheck_output.xml ]; then
    python3 scripts/generate_report.py
    REPORT_STATUS=$?
else
    echo "No cppcheck XML report was generated."
    REPORT_STATUS=1
fi

echo
echo "Reports:"
echo "  build/cppcheck_output.xml"
echo "  build/misra_report.txt"
echo "  build/misra_report.html"
echo
if [ "$REPORT_STATUS" -ne 0 ]; then
    exit "$REPORT_STATUS"
fi
exit "$MISRA_STATUS"
