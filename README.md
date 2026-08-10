# Service for the unseen

**Agent skills and stdlib audit scripts for accessibility work that reaches people browsers often forget.**

Most a11y checklists optimize for a single surface: the interactive page in Chrome with a mouse nearby. That leaves out:

- People who **print** because screens are hostile, expensive, or shared
- People with **low vision** who need ≥7:1 on paper and cheap inkjet
- **Neurodivergent** readers for whom pure black-on-white is glare, not clarity
- Keyboard and screen-reader users when teams paste “pretty” HTML that dropped the semantics

This repo is a small, boring, useful toolkit: two agent skills + two Python scripts (stdlib only) that make those contracts **explicit and testable**.

> Framing: **service for the unseen** — not a product launch, not a storefront theme pack. Just tools that serve people who get skipped.

## What’s inside

| Skill | What it does |
|-------|----------------|
| [`color-contrast-dual-export`](skills/color-contrast-dual-export/) | WCAG contrast math, ND glare flags, mono print ≥7:1 layer, dual-file export advice |
| [`web-print-a11y-split`](skills/web-print-a11y-split/) | Split **web ARIA/focus** vs **print physics** so PDF kits don’t inherit cart widgets |

Each skill has:

- `SKILL.md` — procedure an AI agent (or human) can follow
- `scripts/*.py` — deterministic audit, exit codes for CI

```
skills/
  color-contrast-dual-export/
    SKILL.md
    scripts/contrast_dual_audit.py
  web-print-a11y-split/
    SKILL.md
    scripts/a11y_split_audit.py
examples/
  web-page.sample.html
  print-kit.sample.html
```

## Quick start

Requires Python 3. No pip packages.

```bash
git clone https://github.com/gabrieldcpaiva/service-for-the-unseen.git
cd service-for-the-unseen

# Contrast + dual-export (example ND-friendly palette pairs)
python3 skills/color-contrast-dual-export/scripts/contrast_dual_audit.py \
  --soft-start \
  --pair '#2C2A28:#F7F3EE' \
  --pair '#7A8F7A:#F7F3EE'

# Web vs print split on samples
python3 skills/web-print-a11y-split/scripts/a11y_split_audit.py \
  --web examples/web-page.sample.html \
  --print examples/print-kit.sample.html
```

Run the tiny smoke tests:

```bash
python3 tests/smoke_test.py
```

## Install as agent skills

### Hermes Agent

Copy (or symlink) the skill folders into your profile skills tree, e.g.:

```bash
cp -R skills/color-contrast-dual-export ~/.hermes/skills/productivity/
cp -R skills/web-print-a11y-split ~/.hermes/skills/productivity/
```

Then load with `skill_view(name='color-contrast-dual-export')` / `web-print-a11y-split`.

### Claude Code / Cursor / Codex / other skill hosts

Drop each skill directory where your host expects `SKILL.md` packages (often `.claude/skills/`, `.codex/skills/`, or a project `skills/` folder). Point the agent at this README + the skill docs.

Paths inside the public `SKILL.md` files are **repo-relative** so clones work without home-directory assumptions.

## Core ideas

### 1. Two surfaces, two contracts

| Surface | Optimize for |
|---------|----------------|
| **Web** | Landmarks, one `h1`, focus, named controls, live regions when status changes |
| **Print / PDF** | `@page` geometry, ≥12pt body, vector text, no interactive ARIA/`tabindex`/listeners |

`aria-hidden="true"` on decorative SVG is fine on print. `aria-live` on a letter kit is not.

### 2. AA is not enough for paper

A pair at **6.4:1** can pass WCAG AA on screen and still fail a **7:1** high-contrast print target. The contrast skill reports both.

### 3. Comfort ≠ pure mono on screens

For some ND readers, `#000` on `#fff` is worse than slightly softer ink on warm paper **at a still-excellent ratio**. Screen comfort and print HC are **different exports**, not a single compromised stylesheet.

## Example palette (`--soft-start`)

An optional warm palette ships as a worked example (not a brand pitch):

| Token | Hex | Notes |
|-------|-----|--------|
| Paper | `#F7F3EE` | Screen ground |
| Sand | `#E8D9C8` | Secondary ground |
| Sage | `#7A8F7A` | Accent — **not** body text (fails AA on Paper) |
| Moss | `#4A5D4E` | Headings / focus |
| Ink | `#2C2A28` | Body text |
| Muted | `#5C5854` | Chrome |

Bring your own tokens via CSS `:root` variables or `--pair fg:bg`.

## Who this is for

- Agent authors packaging accessibility procedures
- Designers shipping HTML that becomes PDF
- Engineers who want CI-friendly exit codes without a Node a11y stack
- Anyone tired of “we passed Lighthouse” while the print kit is unusable

## Non-goals

- Full axe-core / browser automation replacement
- Legal compliance certification
- Redesigning your brand or rewriting your copy
- Storefront, commerce, or product marketing tooling

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bugs and improvements that help overlooked readers are especially welcome.

## License

[MIT](LICENSE) © Gabriel Paiva

## Credits

Built with [Hermes Agent](https://github.com/NousResearch/hermes-agent) as a working partner. Named for the people who never appear in the happy-path demo video.
