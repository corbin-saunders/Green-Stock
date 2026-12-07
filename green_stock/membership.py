import io
import time

import pandas as pd
import sqlalchemy as sa

from green_stock.db import get_engine
from green_stock.wikipedia import revision_before, revision_html

TICKER_KEYWORDS = ("ticker", "epic")

MAX_FAILURES = 11
MIN_ROW_SHARE = 0.95


def constituents_table(title, revision_id):
    tables = pd.read_html(io.StringIO(revision_html(title, revision_id)))
    for table in tables:
        if any(keyword in str(col).lower() for col in table.columns for keyword in TICKER_KEYWORDS):
            return table
    raise ValueError(f"No table with a Ticker column found in revision {revision_id}")


def tidy_constituents(table):
    columns = {str(col).lower(): col for col in table.columns}

    company_col = next((original for lower, original in columns.items() if "company" in lower), None)
    ticker_col = next((original for lower, original in columns.items() if any(k in lower for k in TICKER_KEYWORDS)), None)

    if company_col is None or ticker_col is None:
        raise ValueError(f"Could not find company/ticker columns in: {list(table.columns)}")

    tidy = table[[company_col, ticker_col]].copy()
    tidy.columns = ["company", "ticker"]

    for col in ["company", "ticker"]:
        tidy[col] = (
            tidy[col]
            .astype("string")
            .str.replace(r"\[.*?\]", "", regex=True)
            .str.strip()
            .replace({"": pd.NA, "nan": pd.NA})
        )

    tidy = tidy[tidy["company"].notna()]
    return tidy.reset_index(drop=True)


def month_starts(start, end=None):
    end = end or pd.Timestamp.today()
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(start, end, freq="MS")]


def take_snapshot(index_name, date, revision_id, revision_timestamp, table):
    snapshot = table.copy()
    snapshot.insert(0, "index_name", index_name)
    snapshot.insert(1, "snapshot_date", pd.to_datetime(date).date())
    snapshot.insert(2, "revision_id", revision_id)
    snapshot.insert(3, "revision_timestamp", pd.to_datetime(revision_timestamp))
    return snapshot


def collect_snapshots(index_name, title, start):
    snapshots, failures = [], []
    last_revision_id, last_table = None, None

    for date in month_starts(start):
        try:
            revision_id, revision_timestamp = revision_before(title, date)
            if revision_id != last_revision_id:
                time.sleep(2)
                last_table = tidy_constituents(constituents_table(title, revision_id))
                last_revision_id = revision_id
            snapshots.append(
                take_snapshot(index_name, date, revision_id, revision_timestamp, last_table)
            )
            print(f"{index_name} {date}: {len(last_table)} rows (revision {revision_id})")
        except Exception as error:
            failures.append({"index_name": index_name, "date": date, "error": str(error)})
            print(f"{index_name} {date}: FAILED ({error})")
        time.sleep(3)

    combined = pd.concat(snapshots, ignore_index=True) if snapshots else pd.DataFrame()
    return combined, failures


def safe_to_save(snapshots, failures, engine):
    if len(failures) > MAX_FAILURES:
        return False, f"{len(failures)} failed dates (expected at most {MAX_FAILURES})"

    if sa.inspect(engine).has_table("index_snapshots_raw"):
        current = pd.read_sql("SELECT COUNT(*) AS n FROM index_snapshots_raw", engine)["n"].iloc[0]
        if len(snapshots) < MIN_ROW_SHARE * current:
            return False, f"only {len(snapshots)} rows, but {current} are currently saved"

    return True, ""


def main():
    start_time = time.perf_counter()

    ftse100, failures100 = collect_snapshots("FTSE 100", "FTSE 100 Index", "2015-01-01")
    print(f"FTSE 100 done in {(time.perf_counter() - start_time) / 60:.1f} minutes")

    ftse250, failures250 = collect_snapshots("FTSE 250", "FTSE 250 Index", "2018-01-01")

    snapshots = pd.concat([ftse100, ftse250], ignore_index=True)
    failures = failures100 + failures250

    print(f"{len(failures)} failed dates")
    for failure in failures:
        print(failure)

    engine = get_engine()
    ok, reason = safe_to_save(snapshots, failures, engine)
    if not ok:
        print(f"NOT SAVED: {reason}")
        return

    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM index_snapshots_raw")
        snapshots.to_sql("index_snapshots_raw", conn, if_exists="append", index=False)
    print(f"Saved {len(snapshots)} rows to index_snapshots_raw")
    print(f"Total time: {(time.perf_counter() - start_time) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
