"""Fit the offline Part D logistic model and write subscriber churn scores."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit


ROOT = Path(__file__).resolve().parent
FEATURES = ROOT / "outputs/subscriber_features.csv"
OUT = ROOT / "outputs/churn_scores.csv"
THRESHOLD = 0.30
HIGH_BAND_CUTOFF = 0.2718932789351384
MEDIUM_BAND_CUTOFF = 0.14363356134083483
NUMERIC = [
    "tenure_months",
    "monthly_charges_inr",
    "support_calls_30d",
    "autopay",
    "tickets_90d",
    "avg_resolution_hours",
    "high_priority_tickets",
    "usage_change_pct",
    "usage_3m_avg_gb",
]
MODEL_COLUMNS = NUMERIC + ["line", "contract"]


def score_subscribers(features):
    """Fit a regularized logistic regression without post-outcome fields."""
    inputs = features[MODEL_COLUMNS]
    matrix = pd.get_dummies(
        inputs, columns=["line", "contract"], drop_first=True, dtype=float
    )
    matrix = matrix.fillna(matrix.median())
    values = matrix.to_numpy(dtype=float)
    means = values.mean(axis=0)
    scales = values.std(axis=0)
    scales[scales == 0] = 1.0
    design = np.column_stack((np.ones(len(values)), (values - means) / scales))
    labels = features["churned"].to_numpy(dtype=float)
    penalty = 0.1

    def objective(weights):
        logits = design @ weights
        return (
            np.logaddexp(0, logits).sum()
            - labels @ logits
            + penalty * (weights[1:] @ weights[1:]) / 2
        )

    def gradient(weights):
        return design.T @ (expit(design @ weights) - labels) + np.r_[
            0, penalty * weights[1:]
        ]

    fit = minimize(
        objective,
        np.zeros(design.shape[1]),
        jac=gradient,
        method="L-BFGS-B",
    )
    if not fit.success:
        raise RuntimeError(f"logistic regression failed: {fit.message}")
    return expit(design @ fit.x)


def run():
    features = pd.read_csv(FEATURES)
    probabilities = score_subscribers(features)
    scores = pd.DataFrame({
        "subscriber_id": features["subscriber_id"],
        "churn_probability": np.round(probabilities, 2),
    })
    scores["risk_band"] = np.select(
        [
            probabilities >= HIGH_BAND_CUTOFF,
            probabilities >= MEDIUM_BAND_CUTOFF,
        ],
        ["High", "Medium"],
        default="Low",
    )
    scores["predicted_churn"] = (probabilities >= THRESHOLD).astype(int)
    scores.to_csv(OUT, index=False)
    return scores


if __name__ == "__main__":
    run()
