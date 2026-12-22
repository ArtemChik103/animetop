# Contributing to AnimeTop

Thank you for helping improve **AnimeTop (Honest CQI)**!

## Quick Start

```bash
# Python core & scripts
uv sync --dev  # or: pip install -e ".[dev]"

# Frontend (Astro + Svelte 5)
pnpm install
pnpm run dev
```

## Development Workflow

1. Create a focused branch from `master`.
2. Keep changes minimal, reproducible, and strictly grounded in real upstream data (never fabricate reviews or ratings).
3. Run the verification suite before opening a PR:

```bash
ruff check src tests scripts
mypy src
pnpm run check
pnpm run test:frontend
pnpm run astro:build
pytest -q --ignore=tests/test_extension_e2e.py
```

## Data Contributions & Bug Reports

- **Score or metadata mismatch** (wrong AniList/Bangumi/Filmarks/AniDB ID, missing poster, incorrect Russian title): open an issue using the **Data Mismatch** template.
- **Missing anime or donghua**: open an issue using the **Title Suggestion** template.
- **Math / ranking ideas**: include reproducible Python evidence and paired bootstrap CIs (check `/lab/` and `src/animetop/core/validation.py`).

## Code Style

- Python: typed functions, `ruff` clean, `mypy src` clean.
- Frontend: Svelte 5 runes (`$state`, `$derived`, `$effect`), preserve both `RU` and `EN` strings in `src/utils/i18n.js`.
- Commits: Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`).
