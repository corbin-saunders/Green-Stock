# Green-Stock

A risk and sustainability screener for UK stocks (FTSE 350): volatility forecasts, VaR and
Expected Shortfall, a green score, a strategy backtest and a public dashboard. Portfolio
project by Corbin Saunders. Every decision, with its reason, is in `docs/decisions.md`
(D1 onwards). Read it before planning anything new.

## How we work

- **Plan first, code second.** For any new piece of work, explain the plan in plain language
  and wait for agreement before giving code. Use plan mode for new work.
- **The User writes the code.** Do not edit `.py`, `.ipynb`, `.sql` or `.csv` files yourself,
  except the collection files in `references/green/`: Claude adds the drafted rows there, and
  the User checks every figure against its page before committing (the `minutes` column in
  `collection_log.csv` stays the User's). Explain what to change and why, then give the code in
  chat for the User to type. Reading files, running read-only commands and checking outputs is fine.
- **You may edit docs directly** (README.md, docs/decisions.md, CLAUDE.md), after showing
  the change.
- **Explanation before code.** Plain language; explain any jargon. Make the reasoning behind
  each line clear, but don't re-explain basics the User already knows.
- **Concise but easy to follow.** Short answers, but not so terse that it's unclear what is
  going on.
- **Think ahead.** Put each piece of code in the right place first time (shared constants
  and functions in the package, a model's outputs saved in that model's own notebook).
- **Check before claiming.** Verify numbers and claims against the actual files, outputs or
  sources before stating them. Use up-to-date methods and package versions; check current
  docs when unsure.
- **Test what calculates.** Functions that calculate results, apply date rules or match
  records get a test in `tests/` on a small made-up table; charts, loading and download
  code do not. `pytest` passes before every pull request (GitHub Actions also runs it).
- **Log decisions.** When a decision is agreed, add it to `docs/decisions.md` as the next
  D-number (bold title, then the reason) and update the Status paragraph.

## Git

- GitHub Flow. Code, data and schema changes go on a branch with a pull request. Small docs
  changes (README, typos, decisions.md) go straight to main.
- Plain descriptive commit messages. **No Conventional Commits** (no `feat:`, `fix:`).
- The User commits and pushes. Suggest the message and the exact `git add` paths.
- The repo is **public**: everything pushed is visible immediately.

## Rules that must not be broken

- **Never read, print or commit `.env`** (it holds the Neon connection string with its
  password). Never print the connection string in notebook outputs.
- **No Yahoo prices in anything public** (D48): no price or return series in notebook
  outputs, charts or the README. Only our own calculations (scores, rates, shares,
  forecasts). Check notebook outputs before every commit, including for local file paths.
- `data/` is git-ignored and never committed. Raw data stays as downloaded; corrections live
  in `references/` with a source for every row.
- No automated access to londonstockexchange.com or LSEG sites; FTSE Russell files are not
  used (licence). Respect Wikipedia API rate limits.
- **No look-ahead.** Every forecast uses only data available before the day it is for.
- **Rules before results.** Selection rules and thresholds are fixed before looking at test
  results, and test years (2019 onwards) are never used to make choices.
- Model comparisons use the same rows for every model.
- New packages are pinned exactly in `requirements.txt` (`package==version`).

## Project layout

- `green_stock/`: the package. `config.py`, `db.py`, `inputs.py`, `wikipedia.py`, `membership.py`,
  `processing.py`, `prices.py`, `returns.py`, `features.py`, `volatility.py`, `risk.py`,
  `plots.py`, `sbti.py`, `enforcement.py`, `green.py`.
- `notebooks/`: numbered pipeline steps, named `N.N-cs-description.ipynb`.
- `sql/`: table definitions. `references/`: verified corrections, and hand-collected green score
  inputs in `references/green/`. `reports/figures/`: charts.
- `tests/`: pytest unit tests, one file per package module.
- `data/` (local only): `raw/`, `interim/` (forecasts and multipliers in
  `interim/forecasts/`, summary tables for charts in `interim/results/`, green scores in
  `interim/green/`), `external/`.

## Running the pipeline (in order)

1. `python -m green_stock.db` creates the tables.
2. `python -m green_stock.membership` collects monthly Wikipedia snapshots (about 50
   minutes), then notebook 3.0 cleans them into the membership tables. (1.0, 2.0 and 4.0
   are exploration and tests, not pipeline steps.)
3. Notebook 5.0: download, clean and save daily prices (about 3 minutes).
4. Notebook 6.0: daily returns.
5. Notebooks 7.0 to 7.4: volatility models and comparison. GARCH and GJR in 7.1 take about
   20 minutes on the laptop; run 7.0 before 7.1.
6. Notebook 8.0: VaR and ES. Multipliers are cached in `multipliers.parquet` (about 13
   minutes to rebuild with `REBUILD = True`).
7. `python -m green_stock.plots`: redraws the results charts from the tables 7.4 and 8.0
   save (seconds, no database).
8. `python -m green_stock.sbti` (weekly, to build the dated history, D67) and
   `python -m green_stock.enforcement` (after each quarterly EA update) download the green
   score's automatic inputs to `data/raw/` (seconds, no database).
9. Notebook 9.0: green score. Checks the collected inputs, builds monthly scores from
   January 2019, runs the D85 dating check and saves `interim/green/green_scores.parquet`
   (seconds, no database).

## Notebook format

Title and one-line description, a numbered list of sections, then `## N. Section` headings
with a short note under each. Restart and Run All before committing. Non-pipeline code
(such as charts) goes in a module with a `python -m` command, not a numbered notebook. Model
notebooks load their data with `green_stock.inputs.load_inputs()` rather than their own queries.

## Environment

Windows laptop (6-core Ryzen 5 5500U, 8 GB RAM), Python 3.14 in `.venv`, VS Code, Neon
PostgreSQL (free tier, 1 GB). Long runs should be parallel (joblib) and their results saved.

## Current state and next steps

Stages 1 (data) and 2 (risk engine, including results charts, D64) are done; see the Status
in `docs/decisions.md`. Stage 3 (green score) has started: source selection rules and a
fixed 25-company sample are set (D65). All four inputs have a source: emissions intensity (D66),
climate targets (D67), controversies (D68) and green revenue (D69); evidence in
`docs/green-data-sources.md`. The licence and FCA scope check is done (D70): the site stays free and
non-commercial, with a review in July 2027. The green score rules are fixed (D71 to D74), and the
automatic inputs are built (SBTi and EA modules). Hand collection for the 25-company sample is done
(194 company-years, latest year and back years). Spot check done. The green score is built
(`green.py`, notebook 9.0, D87), and the D85 dating check passed. Next: the greenwashing flag (D17). Neon is suspended until 1 January 2027 (transfer
limit), so no database work until then.
