"""Join accepted extractions to churn scores and evaluate outreach queues."""
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
URGENCY_ORDER = {"urgent": 0, "normal": 1, "low": 2}
RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def run():
    tickets = pd.read_csv(ROOT / "data/clean/tickets.csv")
    extracted = pd.read_csv(OUT / "extraction_results.csv")
    accepted = extracted.loc[extracted["status"].eq("accepted")].copy()
    accepted = accepted.merge(
        tickets[["ticket_id", "subscriber_id", "created_at"]],
        on="ticket_id",
        how="left",
        validate="one_to_one",
    )
    scores = pd.read_csv(OUT / "churn_scores.csv")
    features = pd.read_csv(OUT / "subscriber_features.csv")
    accepted = accepted.merge(
        scores[["subscriber_id", "risk_band", "churn_probability"]],
        on="subscriber_id",
        how="left",
        validate="many_to_one",
    )
    accepted = accepted.merge(
        features[["subscriber_id", "churned"]],
        on="subscriber_id",
        how="left",
        validate="many_to_one",
    )
    if accepted[["risk_band", "churn_probability", "churned"]].isna().any().any():
        raise ValueError("accepted tickets are missing subscriber churn scores or labels")

    accepted["_urgency_order"] = accepted["urgency"].map(URGENCY_ORDER)
    accepted["_risk_order"] = accepted["risk_band"].map(RISK_ORDER)
    if accepted[["_urgency_order", "_risk_order"]].isna().any().any():
        raise ValueError("unknown urgency or risk band in queue inputs")

    urgency_only = accepted.sort_values(
        ["_urgency_order", "created_at", "ticket_id"], kind="stable"
    ).head(25)
    risk_aware = accepted.sort_values(
        ["_urgency_order", "_risk_order", "created_at", "ticket_id"],
        kind="stable",
    ).head(25)
    if len(risk_aware) != 25:
        raise ValueError("fewer than 25 accepted tickets are available")

    queue_fields = [
        "ticket_id",
        "subscriber_id",
        "urgency",
        "issue_type",
        "risk_band",
        "churn_probability",
    ]
    risk_aware[queue_fields].to_csv(OUT / "priority_queue.csv", index=False)

    labels = features.set_index("subscriber_id")["churned"]
    base_rate = float(features["churned"].mean())

    def distinct_churn_rate(queue):
        subscribers = queue["subscriber_id"].drop_duplicates()
        return len(subscribers), float(labels.loc[subscribers].mean())

    urgency_count, urgency_rate = distinct_churn_rate(urgency_only)
    aware_count, aware_rate = distinct_churn_rate(risk_aware)
    report = {
        "base_churn_rate": base_rate,
        "urgency_only_distinct_subscribers": urgency_count,
        "urgency_only_churn_rate": urgency_rate,
        "risk_aware_distinct_subscribers": aware_count,
        "risk_aware_churn_rate": aware_rate,
        "risk_aware_lift": aware_rate / base_rate,
        "urgency_only_low_band_tickets": int(urgency_only["risk_band"].eq("Low").sum()),
    }
    with (OUT / "queue_evaluation.json").open("w", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    return report


if __name__ == "__main__":
    run()
