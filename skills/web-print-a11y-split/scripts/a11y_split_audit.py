#!/usr/bin/python3
"""web-print-a11y-split — dual-surface accessibility compliance audit.

Stdlib only. Exit 0 if print assets have no web-only blockers and physical
page markers are present; exit 1 on FAIL. Web checks are advisory PASS/FAIL
in the report but only print blockers force exit 1 (print is the PDF risk).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Interactive / widget ARIA — must not remain on print/PDF HTML
PRINT_FORBIDDEN_ARIA = re.compile(
    r"""
    \baria-live\b
    |\baria-expanded\b
    |\baria-controls\b
    |\baria-modal\b
    |\baria-haspopup\b
    |\baria-pressed\b
    |\baria-selected\b
    |\baria-checked\b
    |\brole\s*=\s*["'](?:button|dialog|menu|menuitem|tab|tablist|tabpanel|
        listbox|option|switch|checkbox|radio|combobox|tooltip|alertdialog)["']
    """,
    re.I | re.X,
)

PRINT_FORBIDDEN_INTEROP = re.compile(
    r"""
    \btabindex\b
    |\bonclick\b
    |\bonkeydown\b
    |\bonkeyup\b
    |\bonkeypress\b
    |\bonfocus\b
    |\bonblur\b
    |\baddEventListener\b
    |href\s*=\s*["']javascript:
    |<script\b
    """,
    re.I | re.X,
)

# Decorative aria-hidden is allowed on print
ARIA_HIDDEN_OK = re.compile(r'\baria-hidden\s*=\s*["\']true["\']', re.I)

PAGE_SIZE = re.compile(r"@page\s*\{[^}]*\}", re.I | re.S)
PAGE_DIM = re.compile(
    r"(?:width\s*:\s*8\.5in|height\s*:\s*11in|size\s*:\s*letter)",
    re.I,
)
FONT_PT = re.compile(r"font-size\s*:\s*([0-9.]+)\s*pt", re.I)
BODYISH = re.compile(
    r"(^|\s)(p|li|td|th|body|\.lede|\.line|\.body|body\s*\{)",
    re.I,
)

WEB_FOCUS = re.compile(r":focus(?:-visible)?", re.I)
WEB_LIVE = re.compile(r"aria-live", re.I)
WEB_H1 = re.compile(r"<h1\b", re.I)
LANDMARK = re.compile(r"<(header|main|nav|footer)\b", re.I)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def scan_print(path: Path, text: str) -> dict:
    fails: list[str] = []
    notes: list[str] = []
    chrome: list[str] = []

    forbidden = []
    for m in PRINT_FORBIDDEN_ARIA.finditer(text):
        forbidden.append(f"ARIA/widget: {m.group(0)!r} @ char {m.start()}")
    for m in PRINT_FORBIDDEN_INTEROP.finditer(text):
        # allow empty or JSON-LD type scripts? still flag <script
        forbidden.append(f"interop: {m.group(0)!r} @ char {m.start()}")

    if forbidden:
        fails.append("web-only markup present")
    else:
        notes.append("no interactive ARIA / tabindex / listeners / script tags")

    hidden_n = len(ARIA_HIDDEN_OK.findall(text))
    notes.append(f"aria-hidden decorative markers: {hidden_n} (allowed)")

    if not PAGE_SIZE.search(text) and not PAGE_DIM.search(text):
        fails.append("missing @page / letter physical size markers")
    else:
        notes.append("physical page markers found (@page and/or 8.5in/11in/letter)")

    # font-size inventory
    under_body = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in FONT_PT.finditer(line):
            pt = float(m.group(1))
            if pt < 12:
                snippet = line.strip()[:100]
                # chrome heuristics
                if any(
                    k in line.lower()
                    for k in (".running", ".foot", "running", "footer", "eyebrow", "uppercase")
                ):
                    chrome.append(f"L{i}: {pt}pt — {snippet}")
                elif pt <= 9:
                    chrome.append(f"L{i}: {pt}pt (likely chrome) — {snippet}")
                else:
                    under_body.append(f"L{i}: {pt}pt — {snippet}")

    if under_body:
        fails.append(f"body-ish sizes under 12pt: {len(under_body)} hit(s)")
    else:
        notes.append("no non-chrome font-size < 12pt detected (heuristic)")

    # fonts present? (advisory — any real text + @font-face/webfont is fine)
    if "@font-face" not in text and "fonts.googleapis" not in text and "fonts.gstatic" not in text:
        notes.append("WARN: no @font-face / webfont link detected (check embedded text fonts)")

    if "print-color-adjust" not in text:
        notes.append("WARN: print-color-adjust not set")

    return {
        "path": str(path),
        "fails": fails,
        "notes": notes,
        "forbidden": forbidden,
        "chrome": chrome,
        "under_body": under_body,
        "ok": not fails,
    }


def scan_web(path: Path, text: str) -> dict:
    fails: list[str] = []
    notes: list[str] = []

    h1s = len(WEB_H1.findall(text))
    if h1s != 1:
        fails.append(f"h1 count={h1s} (want 1)")
    else:
        notes.append("single h1")

    if not LANDMARK.search(text):
        fails.append("no header/main/nav/footer landmarks found")
    else:
        notes.append("landmark elements present")

    if not WEB_FOCUS.search(text):
        fails.append("no :focus / :focus-visible rules found")
    else:
        notes.append("focus styles present")

    if WEB_LIVE.search(text):
        notes.append("aria-live present (cart/status path)")
    else:
        notes.append("no aria-live (OK if no live status UI)")

    # Pure white/black can increase glare for some ND readers on screen
    if re.search(r"#(?:fff|ffffff|000|000000)\b", text, re.I):
        notes.append("WARN: pure #fff/#000 literal found — consider warm off-white + dark ink for screen comfort")

    return {
        "path": str(path),
        "fails": fails,
        "notes": notes,
        "ok": not fails,
    }


def report(print_results: list[dict], web_results: list[dict]) -> str:
    lines = ["## A11y split report", ""]
    if web_results:
        lines.append("- Web files: " + ", ".join(r["path"] for r in web_results))
    else:
        lines.append("- Web files: (none)")
    if print_results:
        lines.append("- Print files: " + ", ".join(r["path"] for r in print_results))
    else:
        lines.append("- Print files: (none)")
    lines.append("")

    lines.append("### Workflow 1 — Web")
    if not web_results:
        lines.append("- (skipped)")
    for r in web_results:
        status = "PASS" if r["ok"] else "FAIL"
        lines.append(f"- `{r['path']}`: **{status}**")
        for n in r["notes"]:
            lines.append(f"  - {n}")
        for f in r["fails"]:
            lines.append(f"  - FAIL: {f}")
    lines.append("")

    lines.append("### Workflow 2 — Print")
    if not print_results:
        lines.append("- (skipped)")
    for r in print_results:
        status = "PASS" if r["ok"] else "FAIL"
        lines.append(f"- `{r['path']}`: **{status}**")
        for n in r["notes"]:
            lines.append(f"  - {n}")
        for f in r["fails"]:
            lines.append(f"  - FAIL: {f}")
        if r["under_body"]:
            lines.append("  - Under-12pt body-ish hits (sample ≤8):")
            for u in r["under_body"][:8]:
                lines.append(f"    - {u}")
    lines.append("")

    lines.append("### Compliance")
    any_forbidden = False
    chrome_all: list[str] = []
    for r in print_results:
        if r["forbidden"]:
            any_forbidden = True
            lines.append(f"- Web-only markup in `{r['path']}`:")
            for item in r["forbidden"][:20]:
                lines.append(f"  - {item}")
        chrome_all.extend(r.get("chrome") or [])
    if print_results and not any_forbidden:
        lines.append("- Web-only markup in print: **NONE**")
    if chrome_all:
        lines.append("- Chrome <12pt exceptions:")
        for c in chrome_all[:12]:
            lines.append(f"  - {c}")
    elif print_results:
        lines.append("- Chrome <12pt exceptions: none flagged")

    print_ready = bool(print_results) and all(r["ok"] for r in print_results)
    if not print_results:
        lines.append("- Ready for PDF export: N/A (no print files)")
    else:
        lines.append(f"- Ready for PDF export: **{'YES' if print_ready else 'NO'}**")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Split web vs print a11y audit")
    p.add_argument("--print", dest="print_paths", action="append", default=[], help="Print/PDF HTML path")
    p.add_argument("--web", dest="web_paths", action="append", default=[], help="Interactive web HTML path")
    args = p.parse_args(argv)

    if not args.print_paths and not args.web_paths:
        print("Provide at least one --print and/or --web path", file=sys.stderr)
        return 2

    print_results = []
    for raw in args.print_paths:
        path = Path(raw).expanduser()
        if not path.is_file():
            print(f"MISSING print file: {path}", file=sys.stderr)
            return 2
        print_results.append(scan_print(path, read(path)))

    web_results = []
    for raw in args.web_paths:
        path = Path(raw).expanduser()
        if not path.is_file():
            print(f"MISSING web file: {path}", file=sys.stderr)
            return 2
        web_results.append(scan_web(path, read(path)))

    sys.stdout.write(report(print_results, web_results))

    # Exit 1 only on print FAIL (PDF ship gate). Web FAIL still prints but exit 0
    # unless user only passed web and wants strict — keep print as hard gate.
    if print_results and not all(r["ok"] for r in print_results):
        return 1
    if not print_results and web_results and not all(r["ok"] for r in web_results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
