#!/usr/bin/python3
"""color-contrast-dual-export — WCAG contrast + print-risk + dual-export hints.

Stdlib only. Computes relative luminance / contrast ratio per WCAG 2.1.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HEX = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")
ROOT_BLOCK = re.compile(r":root\s*\{([^}]+)\}", re.I | re.S)
VAR_PAIR = re.compile(
    r"--([a-z0-9_-]+)\s*:\s*(#[0-9a-fA-F]{3,8})",
    re.I,
)

SOFT_START = {
    "paper": "#F7F3EE",
    "sand": "#E8D9C8",
    "sand_soft": "#F0E8DC",
    "sage": "#7A8F7A",
    "moss": "#4A5D4E",
    "ink": "#2C2A28",
    "muted": "#5C5854",
}

# Typical text roles to evaluate for Soft Start
SOFT_START_PAIRS = [
    ("ink", "paper", "body"),
    ("ink", "sand", "body-on-sand"),
    ("ink", "sand_soft", "body-on-sand-soft"),
    ("moss", "paper", "heading"),
    ("moss", "sand", "heading-on-sand"),
    ("muted", "paper", "muted-chrome"),
    ("sage", "paper", "sage-as-text"),
    ("sage", "sand", "sage-on-sand"),
    ("paper", "moss", "btn-label"),
    ("sand", "moss", "btn-muted"),
    ("sage", "moss", "sage-on-moss"),
    ("muted", "ink", "muted-on-ink"),
]


def norm_hex(h: str) -> str:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) == 8:
        h = h[:6]  # drop alpha for contrast of opaque assumption
    return "#" + h.upper()


def hex_to_srgb(h: str) -> tuple[float, float, float]:
    h = norm_hex(h).lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore


def linearize(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rel_luminance(h: str) -> float:
    r, g, b = hex_to_srgb(h)
    return 0.2126 * linearize(r) + 0.7152 * linearize(g) + 0.0722 * linearize(b)


def contrast_ratio(a: str, b: str) -> float:
    la, lb = rel_luminance(a), rel_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def parse_pair(s: str) -> tuple[str, str]:
    if ":" not in s:
        raise ValueError(f"pair must be fg:bg, got {s!r}")
    fg, bg = s.split(":", 1)
    return norm_hex(fg), norm_hex(bg)


def extract_vars(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for block in ROOT_BLOCK.findall(text):
        for name, val in VAR_PAIR.findall(block):
            out[name.lower().replace("-", "_")] = norm_hex(val)
    return out


def extract_hexes(text: str) -> list[str]:
    found = []
    for m in HEX.finditer(text):
        found.append(norm_hex("#" + m.group(1)))
    # unique preserve order
    seen = set()
    uniq = []
    for h in found:
        if h not in seen:
            seen.add(h)
            uniq.append(h)
    return uniq


def rgb(h: str) -> tuple[int, int, int]:
    h = norm_hex(h).lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def saturation(h: str) -> float:
    r, g, b = [x / 255 for x in rgb(h)]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx == 0:
        return 0.0
    return (mx - mn) / mx


def is_reddish(h: str) -> bool:
    r, g, b = rgb(h)
    return r > 150 and r > g + 30 and r > b + 30


def is_greenish(h: str) -> bool:
    r, g, b = rgb(h)
    return g > 120 and g > r + 20 and g >= b


def print_risks(fg: str, bg: str, ratio: float, role: str) -> list[str]:
    risks = []
    if is_reddish(fg) and is_greenish(bg) or is_greenish(fg) and is_reddish(bg):
        risks.append(f"PRINT_RISK red/green pairing ({role}) {fg} on {bg}")
    if saturation(fg) < 0.25 and ratio < 4.5:
        risks.append(f"PRINT_RISK low-sat / weak text ({role}) {fg} on {bg} {ratio:.2f}:1")
    if ratio < 3.0:
        risks.append(f"PRINT_RISK very low contrast ({role}) {fg} on {bg} {ratio:.2f}:1")
    if ratio < 7.0 and role.startswith("body"):
        risks.append(f"PRINT_RISK body below 7:1 HC target ({role}) {ratio:.2f}:1")
    # pastel bg + pastel fg
    if saturation(fg) < 0.35 and saturation(bg) < 0.35 and ratio < 4.5:
        risks.append(f"PRINT_RISK pastel-on-pastel ({role}) {fg} on {bg}")
    return risks


def grade(ratio: float) -> str:
    if ratio >= 7:
        return "AAA_7+"
    if ratio >= 4.5:
        return "AA_4.5"
    if ratio >= 3:
        return "AA_large_only_3"
    return "FAIL"


def nd_notes(pairs: list[tuple[str, str, str, float]]) -> list[str]:
    notes = []
    for fg, bg, role, ratio in pairs:
        if norm_hex(bg) in ("#FFFFFF", "#FFF") and norm_hex(fg) in ("#000000", "#000"):
            notes.append(
                f"ND_GLARE pure black on pure white used as {role} — prefer Ink on Paper for screen comfort"
            )
        if norm_hex(bg) == "#FFFFFF" and role.startswith("body"):
            notes.append(
                f"ND_GLARE white full field behind {role}; prefer warm off-white (e.g. Paper #F7F3EE) for screen comfort"
            )
        if "sage" in role and ratio < 4.5:
            notes.append(
                f"ND_READABILITY {role} fails AA — Sage must not carry body copy"
            )
    # de-dupe
    return list(dict.fromkeys(notes))


def mono_spec(ink: str = "#2C2A28") -> list[str]:
    ink = norm_hex(ink)
    return [
        f"HC print BG #FFFFFF × FG #000000 → {contrast_ratio('#000000','#FFFFFF'):.2f}:1",
        f"HC print BG #FFFFFF × FG {ink} → {contrast_ratio(ink,'#FFFFFF'):.2f}:1",
        f"HC print BG #F7F3EE × FG {ink} → {contrast_ratio(ink,'#F7F3EE'):.2f}:1 (brand paper retained)",
        "Map Sage accents → black rules; Sand fills → white + 1.5pt black border",
        "Drop color-only meaning; keep geometry from print kit @page/.page",
    ]


def dual_export_advice() -> list[str]:
    return [
        "File A On-Screen Comfort: warm off-white grounds, dark ink body, muted headings, no pure #FFF bleed",
        "File B High-Contrast Print: mono/near-mono ≥7:1, black|ink text, black rules, inkjet-safe",
        "Prefer one DOM + body[data-export=screen|print-hc] OR sibling *.print-hc.html at export",
        "Package labels: 'Screen / tablet reading' vs 'High-contrast home print'",
        "Structural print physics still via companion skill web-print-a11y-split",
    ]


def eval_pair(fg: str, bg: str, role: str) -> dict:
    fg, bg = norm_hex(fg), norm_hex(bg)
    ratio = contrast_ratio(fg, bg)
    return {
        "fg": fg,
        "bg": bg,
        "role": role,
        "ratio": ratio,
        "grade": grade(ratio),
        "aa": ratio >= 4.5,
        "aaa": ratio >= 7.0,
        "risks": print_risks(fg, bg, ratio, role),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="WCAG contrast + dual-export audit")
    ap.add_argument("--html", action="append", default=[], help="HTML/CSS file to scan")
    ap.add_argument("--pair", action="append", default=[], help="fg:bg hex pair")
    ap.add_argument("--soft-start", action="store_true", help="Include example ND-friendly token pairs (Paper/Sand/Sage/Moss/Ink)")
    ap.add_argument(
        "--require-aa",
        action="append",
        default=[],
        help="role name that must pass 4.5:1 (repeatable)",
    )
    args = ap.parse_args(argv)

    results: list[dict] = []
    risks: list[str] = []
    scanned_hex: list[str] = []
    vars_found: dict[str, str] = {}

    if args.soft_start:
        for fg_k, bg_k, role in SOFT_START_PAIRS:
            results.append(eval_pair(SOFT_START[fg_k], SOFT_START[bg_k], role))

    for raw in args.pair:
        fg, bg = parse_pair(raw)
        results.append(eval_pair(fg, bg, "cli-pair"))

    for path_s in args.html:
        path = Path(path_s).expanduser()
        if not path.is_file():
            print(f"MISSING: {path}", file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8", errors="replace")
        vars_found.update(extract_vars(text))
        scanned_hex.extend(extract_hexes(text))
        # if CSS vars look like soft-start, eval ink/paper style names
        def pick(*names: str) -> str | None:
            for n in names:
                key = n.lower().replace("-", "_")
                if key in vars_found:
                    return vars_found[key]
            return None

        ink = pick("ink", "color-ink", "text", "foreground")
        paper = pick("paper", "bg", "background", "color-paper")
        sand = pick("sand", "color-sand")
        sage = pick("sage", "color-sage")
        moss = pick("moss", "color-moss", "primary")
        if ink and paper:
            results.append(eval_pair(ink, paper, f"html-body:{path.name}"))
        if ink and sand:
            results.append(eval_pair(ink, sand, f"html-sand:{path.name}"))
        if sage and paper:
            results.append(eval_pair(sage, paper, f"html-sage:{path.name}"))
        if moss and paper:
            results.append(eval_pair(moss, paper, f"html-heading:{path.name}"))

    if not results and not args.html:
        print("Provide --soft-start and/or --pair and/or --html", file=sys.stderr)
        return 2

    for r in results:
        risks.extend(r["risks"])

    pair_tuples = [(r["fg"], r["bg"], r["role"], r["ratio"]) for r in results]
    nd = nd_notes(pair_tuples)

    # Sage-like pastels in file
    for h in scanned_hex:
        if is_reddish(h):
            for h2 in scanned_hex:
                if is_greenish(h2) and h != h2:
                    risks.append(f"PRINT_RISK file contains both reddish {h} and greenish {h2}")
                    break

    lines: list[str] = []
    lines.append("## Color contrast dual-export report")
    lines.append("")
    lines.append("### 1. WCAG AA 4.5:1 (screen)")
    if not results:
        lines.append("- (no pairs evaluated)")
    for r in results:
        mark = "PASS" if r["aa"] else "FAIL"
        aaa = " AAA" if r["aaa"] else ""
        lines.append(
            f"- [{mark}{aaa}] {r['role']}: {r['fg']} on {r['bg']} → **{r['ratio']:.2f}:1** ({r['grade']})"
        )
    lines.append("")
    lines.append("### 2. ND glare vs readability")
    if nd:
        for n in nd:
            lines.append(f"- {n}")
    else:
        lines.append("- No pure B/W body glare flags from evaluated pairs")
    lines.append(
        "- Screen comfort default example: Ink #2C2A28 on Paper #F7F3EE (high contrast, lower glare than pure B/W)"
    )
    lines.append("")
    lines.append("### 3. Mono print layer (≥7:1)")
    ink_guess = vars_found.get("ink", SOFT_START["ink"])
    for row in mono_spec(ink_guess):
        lines.append(f"- {row}")
    lines.append("")
    lines.append("### 4. Print pairing risks")
    uniq_risks = list(dict.fromkeys(risks))
    if uniq_risks:
        for rk in uniq_risks:
            lines.append(f"- {rk}")
    else:
        lines.append("- none flagged")
    lines.append("")
    lines.append("### 5. Dual-file export advice")
    for row in dual_export_advice():
        lines.append(f"- {row}")
    if args.html:
        lines.append(f"- Scanned files: {', '.join(args.html)}")
    if vars_found:
        lines.append(
            "- CSS vars: "
            + ", ".join(f"{k}={v}" for k, v in sorted(vars_found.items())[:12])
        )

    sys.stdout.write("\n".join(lines) + "\n")

    # exit codes
    require = set(args.require_aa) if args.require_aa else set()
    hard_fail = False
    for r in results:
        if require and r["role"] in require and not r["aa"]:
            hard_fail = True
        # soft-start sage-as-text expected fail shouldn't force exit 1 unless required
        if r["role"] in ("body", "body-on-sand", "body-on-sand-soft", "html-body") and not r["aa"]:
            hard_fail = True
    # If only evaluating soft-start preset, exit 1 when any *body* fails; sage fails are informational
    if args.soft_start and not args.html and not args.pair and not require:
        # preset self-check: ink body must pass
        body = [r for r in results if r["role"] == "body"]
        if body and body[0]["aa"]:
            return 0
        return 1
    return 1 if hard_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
