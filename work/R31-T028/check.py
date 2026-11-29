#!/usr/bin/env python3
"""Verify the refs guide check, including its deliberately broken variant."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
test = root / "tests/guides/refs.py"
passed = subprocess.run([sys.executable, str(test)], cwd=root, text=True,
                        capture_output=True, check=True)
report = json.loads(passed.stdout)
failed = subprocess.run([sys.executable, str(test), "--omit-update"], cwd=root,
                        text=True, capture_output=True, check=False)
checks = [
    ("omitting update-ref fails", failed.returncode != 0),
    ("failure is the decisive ref assertion", "AssertionError: update-ref creates guide-test at B" in failed.stderr),
    ("failed run removes temporary repository", "temporary directory removed: True" in failed.stderr),
    ("successful run removes temporary repository", "temporary directory removed: True" in passed.stderr),
]
for label, actual in checks:
    report["checks"].append({"name": label, "expected": True, "actual": actual})
    if not actual:
        raise AssertionError(label)
report["negative_control"] = {
    "argv": ["python3", "tests/guides/refs.py", "--omit-update"],
    "expected_returncode": "nonzero", "actual_returncode": failed.returncode,
    "failure": "AssertionError: update-ref creates guide-test at B",
    "temporary_directory_removed": True,
}
print(json.dumps(report, indent=2))
