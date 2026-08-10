---
name: web-print-a11y-split
description: "Split web ARIA vs print PDF a11y checks."
version: 1.0.0
author: Gabriel Paiva + Hermes
license: MIT
metadata:
  hermes:
    tags:
      - Accessibility
      - Print
      - PDF
      - ARIA
      - WCAG
---

# Web / Print Accessibility Split

Separates accessibility work into **two workflows** so interactive HTML and printable/PDF assets never share the wrong contract.

Does **not** redesign brand tokens or rewrite product copy. Audit script is **Python stdlib only** (`scripts/a11y_split_audit.py`).

Companion color/contrast skill: `color-contrast-dual-export`.

## Why this exists

Teams often bolt cart ARIA, `tabindex`, and live regions into letter-size print kits “for completeness,” or ship PDFs with no physical page geometry. Both failures hurt people who never show up in a desktop browser QA pass:

- Screen-reader and keyboard users on the **web** surface
- Low-vision and print-dependent readers on the **paper** surface

One DOM can feed both — but the **contracts** must stay split.

## When to Use

- Split a11y / web vs print accessibility / dual-surface audit
- Landing or app HTML needs ARIA, focus, live regions
- Printable kit / PDF export needs type size, embedded fonts, physical page size
- Before shipping a kit: strip web-only markup from print assets

## Prerequisites

- Surfaces identified: **web** path(s) and/or **print** HTML path(s)
- Python 3 stdlib only for the audit script

## How to Run

```bash
/usr/bin/python3 skills/web-print-a11y-split/scripts/a11y_split_audit.py \
  --print path/to/kit.html \
  --web path/to/page.html
```

Exit `0` = no print web-only blockers and print physics present (when print files given). Exit `1` = FAIL items.

## Quick Reference

| Surface | Keep | Forbid |
|---------|------|--------|
| **Web** | landmarks, heading order, `:focus-visible`, `aria-live`, labeled controls, keyboard order | skipped heading levels; unlabeled controls |
| **Print** | `@page` physical size, `.page` width/height, ≥12pt body baseline, vector text, `print-color-adjust: exact` | interactive ARIA (`aria-live`, `aria-expanded`, widget roles), `tabindex`, listeners, `onclick`, SPA routers |
| **Print OK** | `aria-hidden="true"` on decorative SVG only | treating decorative `aria-hidden` as a failure (it is fine) |

### Example physical print defaults (US Letter)

```css
@page { size: letter; margin: 0; }
.page {
  width: 8.5in;
  height: 11in;
  padding: 0.78in 0.75in 1.15in;
  page-break-after: always;
  overflow: hidden;
}
```

### Web a11y defaults

- Focus: visible `:focus-visible` ring (≥3:1 against adjacent colors)
- Live status: `aria-live="polite"` when content updates without navigation
- Landmarks: `header` / `main` / `nav` / `footer`; one `h1`; no skipped levels
- Measure: body around `max-width: 65ch` when reading long prose

### Type floors

| Role | Web | Print |
|------|-----|-------|
| Body baseline | ≥16px preferred | **≥12pt** |
| Chrome (running/footer) | n/a | may be <12pt; **flag as chrome** |

## Procedure

### 0. Classify sources

Tag each file: `WEB` | `PRINT` | `SPEC-ONLY`. If one file tries to be both interactive UI and letter sheets, **split into two artifacts** before auditing.

### 1. Web components workflow

1. Landmarks & structure
2. ARIA only when native HTML is insufficient; name every control
3. Keyboard / focus — no positive `tabindex` > 0
4. Live regions update text content, not only CSS classes
5. Motion / sensory — respect `prefers-reduced-motion`; avoid pure white flash when avoidable

### 2. Static / print assets workflow

1. Physical page — `@page` + matching `.page` dimensions
2. Insets — content clears footer band
3. Vector / embedded text — real text nodes + fonts (not rasterized body copy)
4. Type size floor — body/lists/ledes ≥12pt
5. `print-color-adjust: exact` when retaining fills
6. Contrast — dark ink on light ground (see companion skill)

### 3. Compliance check (print)

| Pattern | Action on PRINT |
|---------|-----------------|
| `aria-live`, `aria-expanded`, widget `role`s | **Remove** |
| `tabindex` | **Remove** |
| `onclick`, listeners, interactive `<script>` | **Remove** |
| `href="javascript:…"` | **Remove** |
| `aria-hidden="true"` on decorative SVG | **Keep** |

### Report shape

```markdown
## A11y split report
- Web files: …
- Print files: …
### Workflow 1 — Web
### Workflow 2 — Print
### Compliance
- Web-only markup in print: NONE|LIST
- Chrome <12pt exceptions: LIST
- Ready for PDF export: YES|NO
```

## Pitfalls

- **One skill ≠ one DOM contract** — never bolt live regions into a letter kit “for completeness.”
- **`aria-hidden` panic** — decorative waves with `aria-hidden="true"` are correct on print kits.
- **Image-only PDF** — flattened scans fail vector-embedded text; regenerate from HTML/CSS.
- **Silent floor lowering** — if a kit ships 11pt body, **flag drift**; do not silently accept it.

## Verification

```bash
/usr/bin/python3 skills/web-print-a11y-split/scripts/a11y_split_audit.py \
  --print examples/print-kit.sample.html \
  --web examples/web-page.sample.html
echo exit:$?
```
