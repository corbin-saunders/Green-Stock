import time
from datetime import date

import numpy as np
import pandas as pd
import yfinance as yf

from green_stock.config import PROJECT_ROOT
from green_stock.db import get_engine
from green_stock.processing import RELIABLE_FROM

RAW_PRICES_DIR = PROJECT_ROOT / "data" / "raw" / "prices"
START_DATE = "2015-01-01"
INDEX_SYMBOLS = {"^FTSE": "FTSE 100", "^FTMC": "FTSE 250"}


def yahoo_symbol(ticker):
    return ticker.replace(".", "-") + ".L"


def current_symbols(engine):
    tickers = pd.read_sql(
        "SELECT company_id, ticker FROM company_tickers WHERE valid_to IS NULL", engine
    )
    tickers["symbol"] = tickers["ticker"].map(yahoo_symbol)
    return tickers


def download_prices(symbols, start=START_DATE, batch_size=50, pause=5):
    frames = []
    for i in range(0, len(symbols), batch_size):
        batch = symbols[i:i + batch_size]
        data = yf.download(
            batch, start=start, auto_adjust=True, group_by="ticker", progress=False
        )
        long = data.stack(level=0).rename_axis(["date", "symbol"]).reset_index()
        frames.append(long)
        time.sleep(pause)

    prices = pd.concat(frames, ignore_index=True)
    prices.columns = prices.columns.str.lower()
    return prices.dropna(subset=["close"])


def save_raw(prices, run_date=None):
    RAW_PRICES_DIR.mkdir(parents=True, exist_ok=True)
    run_date = run_date or date.today().isoformat()
    path = RAW_PRICES_DIR / f"prices_{run_date}.parquet"
    prices.to_parquet(path, index=False)
    return path


def download_all():
    companies = current_symbols(get_engine())
    symbols = companies["symbol"].tolist() + list(INDEX_SYMBOLS)
    prices = download_prices(symbols)
    path = save_raw(prices)
    print(len(prices), "rows for", prices["symbol"].nunique(), "of", len(symbols),
          "symbols saved to", path.name)
    return path


PRICE_COLUMNS = ["date", "open", "high", "low", "close", "volume"]


def split_prices(raw, companies):
    is_index = raw["symbol"].isin(INDEX_SYMBOLS)

    stocks = raw[~is_index].merge(companies[["company_id", "symbol"]], on="symbol", how="left")
    stocks = stocks[["company_id"] + PRICE_COLUMNS].assign(source="yfinance")

    indices = raw[is_index].assign(index_name=raw["symbol"].map(INDEX_SYMBOLS))
    indices = indices[["index_name"] + PRICE_COLUMNS].assign(source="yfinance")

    for table in (stocks, indices):
        table["date"] = pd.to_datetime(table["date"]).dt.date
    return stocks, indices


def check_prices(stocks, indices):
    problems = []
    if stocks["company_id"].isna().any():
        problems.append("some symbols did not match a company")

    for name, table, key in [("prices", stocks, "company_id"), ("index_prices", indices, "index_name")]:
        if table.duplicated([key, "date"]).any():
            problems.append(f"{name}: duplicate rows for the same date")
        if (table["close"] <= 0).any():
            problems.append(f"{name}: close at or below zero")
        if (table["high"] < table["low"]).any():
            problems.append(f"{name}: high below low")
    return problems


def big_moves(stocks, threshold=0.4):
    ordered = stocks.sort_values(["company_id", "date"])
    change = ordered.groupby("company_id")["close"].pct_change()
    return ordered[change.abs() > threshold].assign(change=change.round(3))


def drop_non_trading(prices):
    flat = (prices["volume"] == 0) & (prices["high"] == prices["low"])
    return prices[~flat].copy()


def fix_unit_jumps(stocks, low=95, high=105):
    stocks = stocks.sort_values(["company_id", "date"]).copy()
    ratio = stocks["close"] / stocks.groupby("company_id")["close"].shift()

    power = pd.Series(0, index=stocks.index)
    power[ratio.between(low, high)] = 2
    power[ratio.between(1 / high, 1 / low)] = -2

    by_company = power.groupby(stocks["company_id"])
    later = by_company.transform("sum") - by_company.cumsum()
    scale = 10.0 ** later

    for column in ["open", "high", "low", "close"]:
        stocks[column] = stocks[column] * scale
    return stocks


def save_prices(stocks, indices, engine=None):
    problems = check_prices(stocks, indices)
    if problems:
        raise ValueError("Not saved: " + "; ".join(problems))

    engine = engine or get_engine()
    with engine.begin() as conn:
        known = set(pd.read_sql("SELECT company_id FROM companies", conn)["company_id"])
        unknown = set(stocks["company_id"]) - known
        if unknown:
            raise ValueError(f"Not saved: {len(unknown)} company_ids not in companies")

        conn.exec_driver_sql("DELETE FROM prices")
        conn.exec_driver_sql("DELETE FROM index_prices")
        stocks.to_sql("prices", conn, if_exists="append", index=False, chunksize=10_000)
        indices.to_sql("index_prices", conn, if_exists="append", index=False, chunksize=10_000)


def membership_days(membership, indices):
    calendar = indices[["index_name", "date"]].assign(date=lambda df: pd.to_datetime(df["date"]))
    days = membership.merge(calendar, on="index_name")
    start = days["start_date"].fillna(days["index_name"].map(RELIABLE_FROM))
    end = days["end_date"].fillna(pd.Timestamp("2100-01-01"))
    return days.loc[(days["date"] >= start) & (days["date"] < end), ["company_id", "index_name", "date"]]


def add_price_flag(days, stocks):
    priced = stocks[["company_id", "date"]].assign(date=lambda df: pd.to_datetime(df["date"]))
    flagged = days.merge(priced, on=["company_id", "date"], how="left", indicator=True)
    flagged["has_price"] = flagged["_merge"] == "both"
    return flagged.drop(columns="_merge")
