# Green-Stock

A risk and sustainability screener for UK stocks. It forecasts how volatile each
company's share price will be and scores how environmentally friendly the company
is compared with others in its sector, so investors can find greener companies
without taking on hidden risk.

## What it will do

- Forecast volatility and risk (VaR and Expected Shortfall) for FTSE 100 companies,
  comparing GARCH with a machine learning model
- Score companies on environmental impact within their sector, with a flag for
  possible greenwashing
- Test whether greener, lower-risk companies hold up on returns
- Show it all in an interactive dashboard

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

## Status

Stage 1 of 7 (data foundation) in progress.

## Disclaimer

For educational and research purposes only. Not financial advice.
