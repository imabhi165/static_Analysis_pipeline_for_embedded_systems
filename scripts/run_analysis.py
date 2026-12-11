#!/usr/bin/env python3
"""Configure, build, and run the repository's MISRA analysis target."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"


def run(command: list[str]) -> int:
    print("+", " ".join(command), flush=True)
    return subprocess.run(command, cwd=ROOT, check=False).returncode


def main() -> int:
    commands = [
        ["cmake", "-S", str(ROOT), "-B", str(BUILD), "-DCMAKE_BUILD_TYPE=Debug"],
        ["cmake", "--build", str(BUILD), "--parallel"],
        ["cmake", "--build", str(BUILD), "--target", "misra_check"],
    ]
    for command in commands:
        status = run(command)
        if status != 0:
            print(f"Command failed with exit status {status}", file=sys.stderr)
            print(f"Inspect reports under {BUILD}", file=sys.stderr)
            return status
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
