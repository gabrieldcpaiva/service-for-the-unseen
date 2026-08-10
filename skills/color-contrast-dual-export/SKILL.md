---
name: color-contrast-dual-export
description: "Audit color contrast and dual-file print export."
version: 1.0.0
author: Gabriel Paiva + Hermes
license: MIT
metadata:
  hermes:
    tags:
      - Accessibility
      - Contrast
      - WCAG
      - Print
      - Neurodiversity
---

# Color Contrast & Dual-File Export

Evaluates page/palette color accessibility for **screen (WCAG 2.1 AA 4.5:1)**, flags **neurodivergent (ND) glare vs readability** risks, specs a **high-contrast monochrome print layer (≥7:1)**, and defines a **Dual-File Export** (On-Screen Comfort + High-Contrast Print).

Does **not** redesign brand identity or rewrite copy. Contrast math is **Python stdlib only** (`scripts/contrast_dual_audit.py`).

Companion structural a11y (ARIA vs print markup): `web-print-a11y-split`.

## Why this exists

Contrast audits often stop at “does it pass AA?” That misses two groups of people who still get hurt:

1. **Readers who need high contrast on paper** (low vision, cheap home inkjet, photocopies).
2. **Readers for whom pure black-on-white is a sensory assault** even when the ratio is “perfect.”

This skill forces both contracts into the open: comfort on screen, maximum legibility on print.

## When to Use

- Color accessibility / WCAG contrast / palette audit
- ND glare vs readability / sensory-safe screen colors
- High-contrast print layer / mono inkjet / 7:1 print
- Red-green or pastel print legibility flags
- Dual-file export: screen comfort + print HC versions

## Prerequisites

- HTML/CSS or explicit hex pairs (`--pair fg:bg`)
- `/usr/bin/python3` or any Python 3 (stdlib only)

Optional example palette (warm ND-friendly tokens used by `--soft-start`):

| Token | Hex |
|-------|-----|
| Paper | `#F7F3EE` |
| Sand | `#E8D9C8` |
| Sage | `#7A8F7A` |
| Moss | `#4A5D4E` |
| Ink | `#2C2A28` |
| Muted | `#5C5854` |

## How to Run

From this repo root:

```bash
/usr/bin/python3 skills/color-contrast-dual-export/scripts/contrast_dual_audit.py \
  --html path/to/page.html

/usr/bin/python3 skills/color-contrast-dual-export/scripts/contrast_dual_audit.py \
  --soft-start --pair '#2C2A28:#F7F3EE' --pair '#7A8F7A:#F7F3EE'
```

With a Hermes-style agent skill install, load `color-contrast-dual-export` then run the script from the skill directory.

## Thresholds

| Check | Ratio | Scope |
|-------|------:|-------|
| WCAG 2.1 AA normal text | **4.5:1** | Screen body / UI labels |
| WCAG 2.1 AA large text (≥18pt/14pt bold) | **3:1** | Screen display only |
| WCAG AAA / print HC target | **7:1+** | High-contrast print layer |
| Non-text UI (icons, focus rings) | **3:1** | Screen controls |

## Procedure

### 1. Screen palette vs WCAG AA 4.5:1

1. Extract hex roles from CSS/` :root`.
2. Run the audit script.
3. Classify each text pair: **PASS AA** / **FAIL AA** / **PASS AAA**.

### 2. Neurodivergent glare vs readability

Do **not** “fix” AA failures by jumping to pure black/white on screen:

| Risk | Pattern | Guidance |
|------|---------|----------|
| Glare / harsh flash | `#FFFFFF` full-bleed, `#000000` body | Prefer warm off-white + dark ink |
| Low contrast wash | Pastel on pastel body | FAIL — body needs strong ink |
| Vibration | Saturated red/green adjacent | Avoid color-only meaning |
| Busy fills | Photos/shadows under text | Text on flat grounds |
| Focus strain | Low-contrast focus rings | Aim ≥3:1 non-text |

### 3. High-contrast monochrome print layer (≥7:1)

1. Clone styles into a **second export** (file or `@media print` + `hc-print` class).
2. Map backgrounds → white (or warm paper if still ≥7 with ink); text/rules → black or dark ink.
3. Verify body/heading pairs ≥ **7:1** via `--pair`.
4. Prefer vector text, not photo-of-page.

### 4. Flag bad print pairings

Always flag:

- Red/green as sole meaning (CVD)
- Low-saturation pastels as body text
- Pairs under 7:1 when the role is body copy for print HC

### 5. Dual-File Export

| File | Purpose | Color contract |
|------|---------|----------------|
| `*-screen.html` | On-Screen Comfort | Brand palette; ink body; AA 4.5:1+; avoid pure white flash |
| `*-print-hc.html` or print CSS | High-Contrast Print | Mono/near-mono; **≥7:1**; inkjet-safe |

Prefer **one content DOM** + `data-export="screen|print-hc"` rather than divergent content trees.

### Report shape

```markdown
## Color contrast dual-export report
### 1. WCAG AA 4.5:1 (screen)
### 2. ND glare vs readability
### 3. Mono print layer (≥7:1)
### 4. Print pairing risks
### 5. Dual-file export advice
```

## Pitfalls

- **AA ≠ print HC** — a 6.4:1 pair can pass screen and still fail print HC.
- **Pure B/W on screen “for a11y”** — can increase glare for ND users; reserve for print-HC.
- **Pastel borders only** — disappear on cheap inkjet; HC layer uses solid black rules.
- **Gradients/images** — script checks solid hex pairs; judge photo-under-text manually.

## Verification

```bash
/usr/bin/python3 skills/color-contrast-dual-export/scripts/contrast_dual_audit.py \
  --soft-start --pair '#2C2A28:#F7F3EE' --pair '#7A8F7A:#F7F3EE'
echo exit:$?
```

Expect Ink/Paper PASS AAA, Sage/Paper FAIL AA.
