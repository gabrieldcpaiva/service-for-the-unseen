# Contributing

Thank you for helping make accessibility tooling more useful to people who are easy to overlook.

## What we want

- Clearer skill procedures and examples
- Better heuristics that reduce false confidence (not just more green checks)
- Support for more page sizes, token naming conventions, or export patterns
- Bug fixes in the stdlib Python auditors
- Translations or plain-language rewrites of the skill docs

## What we do not want

- Storefront / commerce positioning bolted onto the project
- Heavy dependency stacks (keep scripts **stdlib-only** unless there is a very strong case)
- Drive-by renames or formatting-only PRs
- Generated “AI dump” docs with no verification

## Ground rules

1. **Serve the unseen.** Changes should make life better for print users, low-vision readers, ND readers, and keyboard/AT users — not just prettier README badges.
2. **Proof over prose.** If you change a script, add or update a case in `tests/smoke_test.py` or `examples/`.
3. **Keep skills agent-usable.** `SKILL.md` should stay loadable by coding agents: triggers, steps, pitfalls, verification.
4. **No secrets.** Never commit tokens, private brand ops paths, or personal data.

## Dev loop

```bash
python3 tests/smoke_test.py

python3 skills/color-contrast-dual-export/scripts/contrast_dual_audit.py \
  --soft-start --pair '#2C2A28:#F7F3EE'

python3 skills/web-print-a11y-split/scripts/a11y_split_audit.py \
  --web examples/web-page.sample.html \
  --print examples/print-kit.sample.html
```

## Pull requests

1. Fork and branch from `main`.
2. Keep the diff surgical.
3. Describe **who** the change helps and **how you verified** it.
4. Link an issue when one exists.

## Issues

Use the templates under `.github/ISSUE_TEMPLATE/`. For accessibility bugs in the *auditors themselves*, include:

- Input HTML or `--pair` values
- Full script stdout
- Exit code
- What you expected

## Code of conduct

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Be decent. Accessibility spaces attract people who have already been excluded elsewhere — do not add to that.
