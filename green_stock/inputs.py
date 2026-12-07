import pandas as pd

from green_stock.db import get_engine
from green_stock.prices import membership_days
from green_stock.returns import daily_returns, load_excluded


def load_inputs(engine=None):
    engine = engine or get_engine()
    prices = pd.read_sql("SELECT company_id, date, open, high, low, close, volume FROM prices",
                         engine, parse_dates=["date"])
    index_prices = pd.read_sql("SELECT index_name, date, close FROM index_prices", engine, parse_dates=["date"])
    membership = pd.read_sql(
        "SELECT company_id, index_name, start_date, end_date FROM index_membership",
        engine, parse_dates=["start_date", "end_date"],
    )
    calendar = pd.Series(sorted(index_prices["date"].unique()))

    return {
        "prices": prices,
        "index_prices": index_prices,
        "membership": membership,
        "returns": daily_returns(prices, calendar, excluded=load_excluded()),
        "members": membership_days(membership, index_prices),
        "index_returns": daily_returns(index_prices, calendar, key="index_name"),
    }
