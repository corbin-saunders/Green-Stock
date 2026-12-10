from datetime import date

import pandas as pd
import requests

from green_stock.config import PROJECT_ROOT, USER_AGENT

EA_URL = ("https://environment.data.gov.uk/api/file/download"
          "?fileDataSetId=e06036f5-7f41-46a3-93ff-fbd0fa1a83cc"
          "&fileName=Environment_Agency_Prosecutions.xlsx")
RAW_EA_DIR = PROJECT_ROOT / "data" / "raw" / "ea"
GREEN_REFS = PROJECT_ROOT / "references" / "green"
DEFENDANTS_PATH = GREEN_REFS / "ea_defendants.csv"
UNDERTAKINGS_PATH = GREEN_REFS / "ea_undertakings.csv"
SHEET = "Environment Agency Prosecutions"


def download_prosecutions(run_date=None):
    response = requests.get(EA_URL, headers={"User-Agent": USER_AGENT}, timeout=60)
    response.raise_for_status()
    RAW_EA_DIR.mkdir(parents=True, exist_ok=True)
    run_date = run_date or date.today().isoformat()
    path = RAW_EA_DIR / f"prosecutions_{run_date}.xlsx"
    path.write_bytes(response.content)
    return path


def load_prosecutions(path):
    charges = pd.read_excel(path, sheet_name=SHEET)
    return charges.rename(columns={"Defendant Name": "defendant",
                                   "Date of Action": "date", "Fine": "fine"})


def latest_saved_prosecutions():
    return max(RAW_EA_DIR.glob("prosecutions_*.xlsx"))


def prosecution_cases(charges, defendants):
    matched = charges.merge(defendants[["defendant", "company_id"]], on="defendant")
    cases = (matched.groupby(["company_id", "defendant", "date"], as_index=False)
             .agg(charges=("fine", "size"), fine=("fine", "sum")))
    cases["type"] = "conviction"
    return cases


def load_undertakings(path=UNDERTAKINGS_PATH):
    undertakings = pd.read_csv(path, parse_dates=["accepted_date"])
    undertakings = undertakings.rename(columns={"accepted_date": "date"})
    undertakings["type"] = "undertaking"
    return undertakings


def enforcement_events(cases, undertakings):
    columns = ["company_id", "date", "type"]
    events = pd.concat([cases[columns], undertakings[columns]], ignore_index=True)
    return events.sort_values(columns, ignore_index=True)


def main():
    path = download_prosecutions()
    charges = load_prosecutions(path)
    cases = prosecution_cases(charges, pd.read_csv(DEFENDANTS_PATH))
    events = enforcement_events(cases, load_undertakings())
    print(len(charges), "charges saved to", path.name)
    print(len(cases), "cases and", (events["type"] == "undertaking").sum(),
          "undertakings for", events["company_id"].nunique(), "companies")
    recent = events[events["date"] >= "2015-01-01"]
    print(recent.groupby(["company_id", "type"]).size().to_string())


if __name__ == "__main__":
    main()
