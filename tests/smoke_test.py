#!/usr/bin/env python3
"""Smoke tests for Service for the unseen auditors. Stdlib only."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def main() -> int:
    failures = 0

    contrast = ROOT / "skills/color-contrast-dual-export/scripts/contrast_dual_audit.py"
    split = ROOT / "skills/web-print-a11y-split/scripts/a11y_split_audit.py"
    web = ROOT / "examples/web-page.sample.html"
    print_html = ROOT / "examples/print-kit.sample.html"

    # Ink on Paper should pass AA; sage on paper should appear as FAIL in report
    r = run(
        [
            PY,
            str(contrast),
            "--pair",
            "#2C2A28:#F7F3EE",
            "--pair",
            "#7A8F7A:#F7F3EE",
            "--require-aa",
            "cli-pair",
        ]
    )
    # require-aa on role cli-pair: first pair passes, second fails → exit 1 expected
    if "12.94" not in r.stdout and "12.9" not in r.stdout:
        # ratio formatting is .2f — Ink/Paper is ~12.94
        if "PASS" not in r.stdout or "FAIL" not in r.stdout:
            print("FAIL contrast: expected PASS and FAIL lines\n", r.stdout, r.stderr)
            failures += 1
        else:
            print("ok contrast pairs graded")
    else:
        print("ok contrast ratios present")

    if "FAIL" not in r.stdout:
        print("FAIL contrast: sage pair should FAIL AA\n", r.stdout)
        failures += 1

    r2 = run([PY, str(contrast), "--soft-start"])
    if r2.returncode not in (0, 1):
        print("FAIL soft-start exit", r2.returncode, r2.stderr)
        failures += 1
    else:
        print("ok soft-start preset exit", r2.returncode)

    r3 = run(
        [
            PY,
            str(split),
            "--web",
            str(web),
            "--print",
            str(print_html),
        ]
    )
    if r3.returncode != 0:
        print("FAIL split samples expected exit 0\n", r3.stdout, r3.stderr)
        failures += 1
    elif "Ready for PDF export: **YES**" not in r3.stdout:
        print("FAIL split report missing PDF YES\n", r3.stdout)
        failures += 1
    else:
        print("ok split samples")

    # Intentionally bad print: aria-live should fail
    bad = ROOT / "examples/_tmp_bad_print.html"
    bad.write_text(
        print_html.read_text(encoding="utf-8").replace(
            "<p>Print kits need",
            '<p aria-live="polite">Print kits need',
        ),
        encoding="utf-8",
    )
    try:
        r4 = run([PY, str(split), "--print", str(bad)])
        if r4.returncode != 1:
            print("FAIL expected exit 1 for aria-live on print\n", r4.stdout)
            failures += 1
        else:
            print("ok print forbidden ARIA gate")
    finally:
        bad.unlink(missing_ok=True)

    if failures:
        print(f"\n{failures} failure(s)")
        return 1
    print("\nall smoke checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
