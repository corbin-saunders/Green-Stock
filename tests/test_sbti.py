import pandas as pd

from green_stock.sbti import current_status, target_points


def test_target_points_follow_d72():
    assert target_points("none", False) == 0
    assert target_points("none", True) == 0
    assert target_points("WB2C", True) == 50
    assert target_points("1.5C", False) == 75
    assert target_points("1.5C", True) == 100


def test_current_status_takes_best_near_term_level():
    targets = pd.DataFrame({
        "company_name": ["A plc", "A plc", "A plc", "B plc", "B plc"],
        "action": ["Commitment", "Target", "Target", "Target", "Target"],
        "status": ["Validated Targets", "Other", "Other", "Other", "Legacy"],
        "target": [None, "Near-term", "Near-term", "Near-term", "Net-zero"],
        "target_classification_short": [None, None, "1.5°C", "Well-below 2°C", "1.5°C"],
        "date_published": pd.to_datetime(["2020-01-01", "2023-05-01", "2023-05-01",
                                          "2021-03-01", "2022-01-01"]),
    })
    names = pd.DataFrame({"sbti_name": ["A plc", "B plc"], "company_id": ["a", "b"]})
    status = current_status(targets, names).set_index("company_id")
    assert status.loc["a", "sbti_near_term"] == "1.5C"
    assert status.loc["b", "sbti_near_term"] == "WB2C"
    assert not status.loc["b", "sbti_net_zero"]  # the Legacy net zero row is ignored
    assert status.loc["b", "points"] == 50
