from datetime import date

import pandas as pd
import requests

from green_stock.config import PROJECT_ROOT, USER_AGENT

SBTI_URL = "https://files.sciencebasedtargets.org/production/files/targets-excel.xlsx"
RAW_SBTI_DIR = PROJECT_ROOT / "data" / "raw" / "sbti"
SBTI_NAMES_PATH = PROJECT_ROOT / "references" / "green" / "sbti_names.csv"

# Points for the climate targets sub-score (D72).
TARGET_POINTS = {"none": 0, "WB2C": 50, "1.5C": 75}
NET_ZERO_BONUS = 25


def download_targets(run_date=None):
    response = requests.get(SBTI_URL, headers={"User-Agent": USER_AGENT}, timeout=60)
    response.raise_for_status()
    RAW_SBTI_DIR.mkdir(parents=True, exist_ok=True)
    run_date = run_date or date.today().isoformat()
    path = RAW_SBTI_DIR / f"targets_{run_date}.xlsx"
    path.write_bytes(response.content)
    return path


def near_term_level(classification):
    if pd.isna(classification):
        return "none"
    if classification.startswith("1.5"):
        return "1.5C"
    if classification.startswith("Well-below"):
        return "WB2C"
    return "none"


def target_points(near_term, net_zero):
    points = TARGET_POINTS[near_term]
    if near_term == "1.5C" and net_zero:
        points += NET_ZERO_BONUS
    return points


def current_status(targets, names):
    rows = targets.merge(names[["sbti_name", "company_id"]],
                         left_on="company_name", right_on="sbti_name")
    rows = rows[(rows["action"] == "Target") & (rows["status"] == "Other")].copy()
    rows["level"] = rows["target_classification_short"].map(near_term_level)

    near = rows[rows["target"] == "Near-term"]
    best = near.groupby("company_id")["level"].agg(
        lambda levels: max(levels, key=TARGET_POINTS.get)
    )
    net_zero = rows.groupby("company_id")["target"].agg(lambda t: (t == "Net-zero").any())
    published = rows.groupby("company_id")["date_published"].max()

    status = pd.DataFrame({"company_id": names["company_id"].unique()})
    status["sbti_near_term"] = status["company_id"].map(best).fillna("none")
    status["sbti_net_zero"] = status["company_id"].map(net_zero).fillna(False).astype(bool)
    status["date_published"] = status["company_id"].map(published)
    status["points"] = [target_points(n, z) for n, z in
                        zip(status["sbti_near_term"], status["sbti_net_zero"])]
    return status


def main():
    path = download_targets()
    targets = pd.read_excel(path)
    names = pd.read_csv(SBTI_NAMES_PATH)
    print(len(targets), "rows saved to", path.name)
    print(current_status(targets, names).to_string(index=False))


if __name__ == "__main__":
    main()
