# Green-Stock

[![Tests](https://github.com/corbin-saunders/Green-Stock/actions/workflows/tests.yml/badge.svg)](https://github.com/corbin-saunders/Green-Stock/actions/workflows/tests.yml)

A risk and sustainability screener for UK stocks, built as a portfolio project. It
forecasts how volatile each company's share price will be and scores how
environmentally friendly the company is compared with others in its sector, to show
how far lower risk and better environmental performance go together.

## What it will do

- Forecast volatility and risk (VaR and Expected Shortfall) for FTSE 350 companies,
  comparing classic GARCH-family models with machine learning
- Score companies on environmental impact within their sector, with a flag for
  possible greenwashing
- Test whether greener, lower-risk companies hold up on returns
- Show it all in an interactive dashboard

## Status

Stage 1 (data foundation) is done: FTSE 100 membership from October 2017 and FTSE 250
from November 2018, with company renames and ticker changes tracked over time, cleaned
daily prices and daily returns. Stage 2 (risk engine) is done: volatility forecasting,
VaR/ES and results charts. The green score is next.

Price coverage of index membership rises from 67–77% in the earliest years to over
97% in 2026. The gaps are companies later taken over or delisted, which free price
sources no longer carry, so early-year backtest results will carry survivorship bias.

## Results so far

Next-day volatility for every FTSE 350 member was forecast out of sample from 2019 to
2026 with five models: EWMA (the industry standard), GARCH, GJR-GARCH, HAR and a pooled
LightGBM model. An equal-weight average of GJR-GARCH and LightGBM beat every alternative,
including EWMA, in every year and in both calm and stressed markets (Diebold–Mariano
p < 0.001; the only model in the 90% Model Confidence Set). LightGBM alone did well in
calm markets but worse than EWMA in the 2020 crash, while GJR-GARCH reacted quickly;
averaging them kept the strengths of both.

![QLIKE improvement over EWMA by year for each volatility model](reports/figures/improvement_by_year.png)

The combined volatility forecast was turned into one-day VaR and Expected Shortfall
and backtested from 2020. The industry-standard RiskMetrics VaR (EWMA with a Normal
distribution) breached its 99% level on 2.1% of days and failed the Kupiec test for
86% of companies. Using the combined forecast with a fat-tailed Student-t multiplier
cut the breach rate to 0.93% (target 1%), passed for 88% of companies, and put 91% of
company-years in the Basel green zone with none in red.

![99% VaR breach rate by method against the 1% target](reports/figures/breach_rates_99.png)

![Basel traffic light zones by method, share of company-years](reports/figures/traffic_light.png)

Charts show only aggregates of this project's own calculations. They are drawn by
`python -m green_stock.plots` from summary tables saved by notebooks 7.4 and 8.0; a fourth
chart, calm versus stressed days, is in `reports/figures/`.

## Data sources

- **Index membership** is rebuilt from the revision history of Wikipedia's
  [FTSE 100 Index](https://en.wikipedia.org/wiki/FTSE_100_Index) and
  [FTSE 250 Index](https://en.wikipedia.org/wiki/FTSE_250_Index) articles
  (CC BY-SA 4.0), taking one snapshot per month.
- **Daily prices** come from Yahoo Finance through
  [yfinance](https://github.com/ranaroussi/yfinance). Yahoo's data is for personal
  use, so prices are used for analysis only and never published or committed.
- **Climate targets** come from the
  [Science Based Targets initiative](https://sciencebasedtargets.org/) target dashboard,
  used for non-commercial purposes with credit.
- **Environmental enforcement** comes from Environment Agency prosecutions and
  enforcement undertakings. Contains public sector information licensed under the
  Open Government Licence v3.0.
- **Corrections** are in `references/`, each checked against a company announcement
  or news report and linked to its source: ticker changes and renames
  (`ticker_changes.csv`), Wikipedia name variants (`name_aliases.csv`) and returns
  distorted by corporate actions Yahoo did not adjust for (`excluded_returns.csv`),
  and, in `references/green/`, name mappings and hand-collected green score inputs.

Downloaded data stays in the local `data/` folder and the database, and is never
committed.

## Setup

Requires Python 3.14 (64-bit, from python.org) and a PostgreSQL database.

1. Clone the repo and create a virtual environment:
   `py -3.14 -m venv .venv`
2. Activate it and install the packages:
   `pip install -r requirements.txt`
   `pip install -e .`
3. Copy `.env.example` to `.env` and set `DATABASE_URL` to any PostgreSQL
   database (local install, Docker, or a free hosted one such as Neon).
4. Create the database tables:
   `python -m green_stock.db`

## Running the pipeline

1. Collect the monthly membership snapshots from Wikipedia (about 50 minutes,
   with pauses to respect Wikipedia's rate limits):
   `python -m green_stock.membership`
2. Run `notebooks/3.0-cs-membership-processing.ipynb` to clean the snapshots,
   check them and save the `companies`, `company_tickers` and `index_membership`
   tables.
3. Run `notebooks/5.0-cs-price-processing.ipynb` to download daily prices (about
   3 minutes), clean and check them, save the `prices` and `index_prices` tables
   and report price coverage.
4. Run `notebooks/6.0-cs-daily-returns.ipynb` to check the daily returns.
5. Run the volatility notebooks in order: `7.0` (EWMA), `7.1` (GARCH and GJR-GARCH,
   about 20 minutes), `7.2` (HAR), `7.3` (LightGBM) and `7.4` (model comparison).
   Forecasts are saved in `data/interim/forecasts/`.
6. Run `notebooks/8.0-cs-var-es.ipynb` for VaR, Expected Shortfall and their
   backtests. Tail multipliers are cached; set `REBUILD = True` to rebuild them
   (about 13 minutes).
7. Redraw the results charts from the summary tables saved by 7.4 and 8.0 (seconds,
   no database queries): `python -m green_stock.plots`
8. Download the green score's automatic inputs to `data/raw/` (seconds, no database):
   `python -m green_stock.sbti` (weekly, to build a dated history) and
   `python -m green_stock.enforcement` (after each quarterly Environment Agency update).

## Running the tests

`pytest` runs the unit tests in `tests/` (a few seconds, no database or downloads). They
use small made-up tables to check key steps, including that volatility forecasts use
only earlier returns. GitHub Actions runs them on every pull request and push to main.

## Project structure

```
green_stock/       Python package: Wikipedia access, membership collection,
                   processing, prices, returns, features, volatility models,
                   VaR/ES, charts, green score inputs and database helpers
notebooks/         Data checks, model development and backtests, numbered in order
references/        Verified corrections (renames, name variants, excluded
                   returns) and green score inputs (green/), with sources
sql/               Database schema for the processed and price tables
tests/             Unit tests (pytest)
reports/figures/   Results charts
data/              Local working files (not committed)
```

## Disclaimer

For educational and research purposes only. Not financial advice.

FTSE®, FTSE 100 and FTSE 250 are trademarks of the London Stock Exchange Group. This
project is not affiliated with or endorsed by LSEG or FTSE Russell.
