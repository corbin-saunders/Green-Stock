import re
import unicodedata

import pandas as pd

from green_stock.db import get_engine
from green_stock.config import PROJECT_ROOT

TICKER_CHANGES_PATH = PROJECT_ROOT / "references" / "ticker_changes.csv"

NAME_ALIASES_PATH = PROJECT_ROOT / "references" / "name_aliases.csv"

# Wikipedia's FTSE 100 table was not kept up to date before October 2017: it had no
# changes from Feb 2015 to Jan 2016 or from Jun 2016 to Jun 2017, then large catch-up
# edits (Feb-Mar 2016, Jul-Sep 2017). Membership is only built from these dates.
# The FTSE 250 table starts in November 2018.
RELIABLE_FROM = {
    "FTSE 100": pd.Timestamp("2017-10-01"),
    "FTSE 250": pd.Timestamp("2018-11-01"),
}

# Stand-ins for a missing start or end date in overlap checks. Fixed dates fit any
# datetime resolution, unlike pd.Timestamp.min/max, which pandas 4 will reject.
FAR_PAST = pd.Timestamp("1900-01-01")
FAR_FUTURE = pd.Timestamp("2100-01-01")

MEMBERSHIP_COLUMNS = [
    "company_id", "index_name", "start_date", "start_basis", "end_date", "end_basis",
    "first_seen", "last_seen", "snapshots_seen", "gap_filled",
]


def normalise_ticker(ticker):
    if pd.isna(ticker):
        return None
    ticker = str(ticker).strip().upper()
    if ticker.endswith(".L"):
        ticker = ticker[:-2]
    ticker = ticker.rstrip(".")
    return ticker.replace("-", ".")


def name_key(name):
    key = str(name).lower()
    key = key.replace("&", " & ")
    key = key.replace(".", "")
    key = re.sub(r"\s+", " ", key).strip()
    key = re.sub(r" plc$", "", key)
    return key


def slugify(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def load_raw_snapshots():
    return pd.read_sql("SELECT * FROM index_snapshots_raw", get_engine())


def add_normalised_columns(raw):
    has_company = raw["company"].notna() & (raw["company"].astype("string").str.strip() != "")
    snapshots = raw[has_company].copy()
    snapshots["ticker_norm"] = snapshots["ticker"].map(normalise_ticker)
    snapshots["name_key"] = snapshots["company"].map(name_key)
    return snapshots


def load_ticker_changes(path=TICKER_CHANGES_PATH):
    changes = pd.read_csv(
        path, parse_dates=["effective_date", "old_name_until", "new_name_from"]
    )
    changes["company_id"] = (
        changes["company_id"]
        .fillna(changes["new_company"].map(name_key))
        .map(slugify)
    )
    return changes


def load_name_aliases(path=NAME_ALIASES_PATH):
    aliases = pd.read_csv(path)
    return dict(zip(aliases["name"].map(name_key), aliases["company_id"]))


def protected_companies(path=TICKER_CHANGES_PATH):
    return set(load_ticker_changes(path)["company_id"])


def check_ticker_chains(changes):
    ordered = changes.sort_values(["company_id", "effective_date"])
    previous_new = ordered.groupby("company_id")["new_ticker"].shift()
    broken = previous_new.notna() & (previous_new != ordered["old_ticker"])
    return ordered[broken]


def match_companies(snapshots, changes, aliases):
    result = snapshots.copy()
    result["company_id"] = result["name_key"].map(slugify)
    alias_ids = result["name_key"].map(aliases)
    result["company_id"] = alias_ids.fillna(result["company_id"])
    dates = pd.to_datetime(result["snapshot_date"])

    for change in changes.itertuples():
        old_match = result["name_key"] == name_key(change.old_company)
        if pd.notna(change.old_name_until):
            old_match &= dates < change.old_name_until

        new_match = result["name_key"] == name_key(change.new_company)
        if pd.notna(change.new_name_from):
            new_match &= dates >= change.new_name_from

        result.loc[old_match | new_match, "company_id"] = change.company_id

    return result


def ticker_timeline(changes):
    ordered = changes.sort_values(["company_id", "effective_date"])
    first = ordered.groupby("company_id").head(1)

    starts = pd.DataFrame({
        "company_id": first["company_id"],
        "from_date": pd.Timestamp.min,
        "ticker": first["old_ticker"],
    })
    steps = pd.DataFrame({
        "company_id": ordered["company_id"],
        "from_date": ordered["effective_date"],
        "ticker": ordered["new_ticker"],
    })

    timeline = pd.concat([starts, steps])
    timeline["ticker"] = timeline["ticker"].map(normalise_ticker)
    return timeline.sort_values(["company_id", "from_date"])


def apply_ticker_timeline(snapshots, changes):
    result = snapshots.copy()
    result["ticker_clean"] = result["ticker_norm"]
    dates = pd.to_datetime(result["snapshot_date"])

    for company_id, steps in ticker_timeline(changes).groupby("company_id"):
        is_company = result["company_id"] == company_id
        for step in steps.itertuples():
            result.loc[is_company & (dates >= step.from_date), "ticker_clean"] = step.ticker

    return result


def apply_ticker_changes(snapshots, path=TICKER_CHANGES_PATH, aliases_path=NAME_ALIASES_PATH):
    changes = load_ticker_changes(path)
    aliases = load_name_aliases(aliases_path)
    companies = match_companies(snapshots, changes, aliases)
    return apply_ticker_timeline(companies, changes)


def apply_latest_ticker(snapshots, protected):
    result = snapshots.copy()
    result["ticker_flag"] = ""
    dates = pd.to_datetime(result["snapshot_date"])

    latest_date = dates.groupby(result["company_id"]).transform("max")
    on_latest = dates == latest_date
    latest = result[on_latest].groupby("company_id")["ticker_clean"]

    result["latest_ticker"] = result["company_id"].map(latest.first())
    ambiguous = result["company_id"].map(latest.nunique()) > 1

    unprotected = ~result["company_id"].isin(protected)
    differs = result["ticker_clean"] != result["latest_ticker"]
    fix = unprotected & differs & ~ambiguous
    review = unprotected & ambiguous

    result.loc[fix, "ticker_clean"] = result.loc[fix, "latest_ticker"]
    result.loc[fix, "ticker_flag"] = "latest_applied"
    result.loc[review, "ticker_flag"] = "needs_review"
    return result.drop(columns="latest_ticker")


def build_membership_periods(cleaned, max_gap=2):
    rows = cleaned[["company_id", "index_name", "snapshot_date"]].copy()
    rows["snapshot_date"] = pd.to_datetime(rows["snapshot_date"])

    unknown = set(rows["index_name"]) - set(RELIABLE_FROM)
    if unknown:
        raise ValueError(f"No RELIABLE_FROM date for: {unknown}")
    rows = rows[rows["snapshot_date"] >= rows["index_name"].map(RELIABLE_FROM)]

    index_dates = (
        rows[["index_name", "snapshot_date"]]
        .drop_duplicates()
        .sort_values(["index_name", "snapshot_date"])
    )
    index_dates["step"] = index_dates.groupby("index_name").cumcount()

    rows = rows.merge(index_dates, on=["index_name", "snapshot_date"])
    rows = rows.sort_values(["company_id", "index_name", "step"])

    by_stay = rows.groupby(["company_id", "index_name"])
    rows["prev_date"] = by_stay["snapshot_date"].shift()
    missed = by_stay["step"].diff() - 1

    gap = missed >= 1
    filled = (gap & (missed <= max_gap)).copy()

    for i in rows.index[filled]:
        row = rows.loc[i]
        elsewhere = rows[
            (rows["company_id"] == row["company_id"])
            & (rows["snapshot_date"] > row["prev_date"])
            & (rows["snapshot_date"] < row["snapshot_date"])
        ]
        if len(elsewhere) > 0:
            filled.loc[i] = False

    new_period = rows["prev_date"].isna() | (gap & ~filled)
    rows["period"] = new_period.cumsum()
    rows["filled"] = filled

    periods = rows.groupby("period").agg(
        company_id=("company_id", "first"),
        index_name=("index_name", "first"),
        first_seen=("snapshot_date", "min"),
        last_seen=("snapshot_date", "max"),
        snapshots_seen=("step", "size"),
        gap_filled=("filled", "any"),
    )

    index_first = index_dates.groupby("index_name")["snapshot_date"].min()
    index_last = index_dates.groupby("index_name")["snapshot_date"].max()
    periods["before_data"] = periods["first_seen"] == periods["index_name"].map(index_first)
    periods["ongoing"] = periods["last_seen"] == periods["index_name"].map(index_last)

    return periods.sort_values(["company_id", "first_seen"]).reset_index(drop=True)


def review_dates(start, end):
    dates = []
    for month in pd.date_range(start, end, freq="QS-MAR"):
        fridays = pd.date_range(month, month + pd.offsets.MonthEnd(0), freq="W-FRI")
        dates.append(fridays[2] + pd.Timedelta(days=3))
    return pd.DatetimeIndex(dates)


def index_snapshot_dates(cleaned):
    dates = cleaned[["index_name", "snapshot_date"]].drop_duplicates().copy()
    dates["snapshot_date"] = pd.to_datetime(dates["snapshot_date"])
    dates = dates[dates["snapshot_date"] >= dates["index_name"].map(RELIABLE_FROM)]
    return {
        name: pd.DatetimeIndex(sorted(group["snapshot_date"]))
        for name, group in dates.groupby("index_name")
    }


def add_period_dates(periods, cleaned):
    calendars = index_snapshot_dates(cleaned)
    first = min(snaps[0] for snaps in calendars.values())
    last = max(snaps[-1] for snaps in calendars.values())
    reviews = review_dates(first - pd.DateOffset(months=3), last + pd.DateOffset(months=3))

    start_date, start_basis, end_date, end_basis = [], [], [], []

    for period in periods.itertuples():
        snaps = calendars[period.index_name]
        first_pos = snaps.get_loc(period.first_seen)
        last_pos = snaps.get_loc(period.last_seen)

        if first_pos == 0:
            start_date.append(period.first_seen)
            start_basis.append("before_data")
        else:
            window = reviews[(reviews > snaps[first_pos - 1]) & (reviews <= period.first_seen)]
            if len(window) > 0:
                start_date.append(window[-1])
                start_basis.append("review")
            else:
                start_date.append(period.first_seen)
                start_basis.append("snapshot")

        if last_pos == len(snaps) - 1:
            end_date.append(pd.NaT)
            end_basis.append("ongoing")
        else:
            next_snap = snaps[last_pos + 1]
            window = reviews[(reviews > period.last_seen) & (reviews <= next_snap)]
            if len(window) > 0:
                end_date.append(window[-1])
                end_basis.append("review")
            else:
                end_date.append(next_snap)
                end_basis.append("snapshot")

    result = periods.copy()
    result["start_date"] = start_date
    result["start_basis"] = start_basis
    result["end_date"] = end_date
    result["end_basis"] = end_basis
    return result


def build_company_tables(cleaned, membership, changes):
    members = set(membership["company_id"])
    rows = cleaned[cleaned["company_id"].isin(members)].copy()
    rows["snapshot_date"] = pd.to_datetime(rows["snapshot_date"])

    latest = rows.sort_values("snapshot_date").groupby("company_id").last()
    companies = pd.DataFrame({"company_id": latest.index, "name": latest["company"].values})

    timeline = ticker_timeline(changes)
    timeline = timeline[timeline["company_id"].isin(members)].copy()
    repeat = timeline.groupby("company_id")["ticker"].shift() == timeline["ticker"]
    timeline = timeline[~repeat].copy()
    timeline["valid_to"] = timeline.groupby("company_id")["from_date"].shift(-1)
    timeline["valid_from"] = timeline["from_date"].where(timeline["from_date"] != pd.Timestamp.min)

    others = rows[~rows["company_id"].isin(timeline["company_id"])]
    single = others.groupby("company_id")["ticker_clean"].first().reset_index()
    single = single.rename(columns={"ticker_clean": "ticker"})
    single["valid_from"] = pd.NaT
    single["valid_to"] = pd.NaT

    columns = ["company_id", "ticker", "valid_from", "valid_to"]
    tickers = pd.concat([timeline[columns], single[columns]], ignore_index=True)
    return companies, tickers


def check_processed(companies, tickers, membership):
    problems = []
    ids = set(companies["company_id"])

    if not set(membership["company_id"]) <= ids:
        problems.append("membership mentions companies missing from companies")
    if set(tickers["company_id"]) != ids:
        problems.append("not every company has tickers (or tickers mention unknown companies)")

    current = tickers[tickers["valid_to"].isna()].groupby("company_id").size()
    if len(current) != len(ids) or (current != 1).any():
        problems.append("not every company has exactly one current ticker")

    ordered = tickers.sort_values(["company_id", "valid_from"], na_position="first")
    next_from = ordered.groupby("company_id")["valid_from"].shift(-1)
    if (next_from.notna() & (next_from != ordered["valid_to"])).any():
        problems.append("ticker ranges have gaps or overlaps")

    ordered = membership.sort_values(["company_id", "start_date"])
    next_start = ordered.groupby("company_id")["start_date"].shift(-1)
    end = ordered["end_date"].fillna(FAR_FUTURE)
    if (next_start < end).any():
        problems.append("membership periods overlap")

    pairs = tickers.merge(tickers, on="ticker")
    pairs = pairs[pairs["company_id_x"] < pairs["company_id_y"]]
    start_x = pairs["valid_from_x"].fillna(FAR_PAST)
    end_x = pairs["valid_to_x"].fillna(FAR_FUTURE)
    start_y = pairs["valid_from_y"].fillna(FAR_PAST)
    end_y = pairs["valid_to_y"].fillna(FAR_FUTURE)
    if ((start_x < end_y) & (start_y < end_x)).any():
        problems.append("two companies hold the same ticker at the same time")

    return problems


def save_processed(companies, tickers, membership):
    problems = check_processed(companies, tickers, membership)
    if problems:
        raise ValueError("Not saved: " + "; ".join(problems))

    with get_engine().begin() as conn:
        conn.exec_driver_sql("DELETE FROM index_membership")
        conn.exec_driver_sql("DELETE FROM company_tickers")
        conn.exec_driver_sql("DELETE FROM companies")
        companies.to_sql("companies", conn, if_exists="append", index=False)
        tickers.to_sql("company_tickers", conn, if_exists="append", index=False)
        membership[MEMBERSHIP_COLUMNS].to_sql("index_membership", conn, if_exists="append", index=False)
