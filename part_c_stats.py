"""Part C statistical analysis for the Airtel Care capstone."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy import stats


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
METRO = ["Bengaluru", "Delhi", "Hyderabad", "Mumbai"]


def main():
    OUT.mkdir(exist_ok=True)
    tickets = pd.read_csv(ROOT / "data/clean/tickets.csv", parse_dates=["created_at"])
    closed = tickets.loc[tickets.resolution_hours.notna()].copy()
    values = closed.resolution_hours.to_numpy(dtype=float)
    n = len(values)
    mean = values.mean()
    pop_sd = values.std(ddof=0)
    s = pd.Series(values)

    pd.DataFrame([
        ("n", n), ("mean", mean), ("median", s.median()),
        ("std_sample", s.std(ddof=1)), ("std_population", pop_sd),
        ("skew", s.skew()), ("q1", s.quantile(.25)), ("q3", s.quantile(.75)),
    ], columns=["metric", "value"]).to_csv(OUT / "descriptives.csv", index=False)
    q1, q3 = s.quantile(.25), s.quantile(.75)
    iqr = q3 - q1
    outliers = [("IQR", k, int((values > q3 + k * iqr).sum())) for k in (1., 1.5, 3.)]
    outliers.append(("z-score", 3, int((np.abs((values - mean) / pop_sd) > 3).sum())))
    pd.DataFrame(outliers, columns=["method", "parameter", "count"]).to_csv(OUT / "outliers.csv", index=False)

    pop_shares = closed.city.value_counts(normalize=True)
    samples = {
        "srs": closed.sample(400, random_state=7),
        "stratified": closed.groupby("city", group_keys=False).sample(frac=400 / len(closed), random_state=7),
        "convenience": closed.sort_values(["city", "ticket_id"]).head(400),
    }
    sample_rows = []
    for method, sample in samples.items():
        shares = sample.city.value_counts(normalize=True).reindex(pop_shares.index, fill_value=0)
        tvd = .5 * (shares - pop_shares).abs().sum()
        sample_rows.append((method, len(sample), abs(sample.resolution_hours.mean() - mean), tvd))
    pd.DataFrame(sample_rows, columns=["method", "n", "mean_error", "city_tvd"]).to_csv(OUT / "sampling.csv", index=False)

    rng = np.random.default_rng(42)
    means = np.array([rng.choice(values, size=50, replace=True).mean() for _ in range(500)])
    empirical_sd = means.std(ddof=1)
    theoretical_se = pop_sd / np.sqrt(50)
    with (OUT / "clt.json").open("w", encoding="utf-8") as f:
        json.dump({"empirical_sd_of_means": empirical_sd, "theoretical_se": theoretical_se,
                   "ratio": empirical_sd / theoretical_se, "skew_of_means": stats.skew(means),
                   "skew_of_population": s.skew()}, f, indent=2)
        f.write("\n")

    weekday_mask = closed.created_at.dt.day_of_week < 5
    weekday, weekend = closed.loc[weekday_mask, "resolution_hours"], closed.loc[~weekday_mask, "resolution_hours"]
    t2 = (weekday.mean() - weekend.mean()) / np.sqrt(weekday.var(ddof=1)/len(weekday) + weekend.var(ddof=1)/len(weekend))
    agents = pd.read_csv(ROOT / "data/agents.csv")
    differences = agents.hours_before - agents.hours_after
    t3 = differences.mean() / (differences.std(ddof=1) / np.sqrt(len(differences)))
    groups = [closed.loc[closed.city.eq(city), "resolution_hours"].to_numpy() for city in METRO]
    fstat = sum(len(g) * (g.mean() - np.concatenate(groups).mean())**2 for g in groups) / 3
    fstat /= sum(((g - g.mean())**2).sum() for g in groups) / (sum(map(len, groups)) - 4)
    contingency = pd.crosstab(closed.loc[closed.city.isin(METRO), "city"], closed.loc[closed.city.isin(METRO), "channel"]).reindex(METRO)
    chi2, p5, df5, _ = stats.chi2_contingency(contingency, correction=False)
    t1 = (mean - 24) / (s.std(ddof=1) / np.sqrt(n))
    test_rows = [
        ("T1", "One-sample t test: closed-ticket mean versus 24 hours", t1, n-1, stats.t.sf(abs(t1), n-1)*2),
        ("T2", "Weekday versus weekend resolution mean (pooled df per specification)", t2, len(weekday)+len(weekend)-2, stats.t.sf(abs(t2), len(weekday)+len(weekend)-2)*2),
        ("T3", "Paired t test: agents hours_before minus hours_after", t3, len(differences)-1, stats.t.sf(abs(t3), len(differences)-1)*2),
        ("T4", "One-way ANOVA across four metro cities", fstat, 3, stats.f.sf(fstat, 3, sum(map(len, groups))-4)),
        ("T5", "Chi-square independence: metro city and channel", chi2, df5, p5),
    ]
    pd.DataFrame([(i,d,st,df,p,"reject_H0" if p < .05 else "fail_to_reject_H0") for i,d,st,df,p in test_rows],
                 columns=["test_id","description","statistic","df","p_value","decision"]).to_csv(OUT / "hypothesis_tests.csv", index=False)

    ci_rows = []
    for city in METRO:
        x = closed.loc[closed.city.eq(city), "resolution_hours"]
        margin = stats.t.ppf(.975, len(x)-1) * x.std(ddof=1) / np.sqrt(len(x))
        ci_rows.append((city, len(x), x.mean(), x.mean()-margin, x.mean()+margin))
    pd.DataFrame(ci_rows, columns=["city","n","mean","ci_low","ci_high"]).to_csv(OUT / "confidence_intervals.csv", index=False)

    rates = []
    for true_mean, size in ((24,40),(28,40),(24,160),(28,160)):
        gen = np.random.default_rng(11)
        shifted = values + (true_mean - mean)
        critical = stats.t.ppf(.975, size-1)
        reject = 0
        for _ in range(2000):
            draw = gen.choice(shifted, size=size, replace=True)
            t = (draw.mean() - 24) / (draw.std(ddof=1) / np.sqrt(size))
            reject += abs(t) > critical
        rates.append((true_mean, size, reject/2000))
    pd.DataFrame(rates, columns=["true_mean","sample_size","rejection_rate"]).to_csv(OUT / "error_rates.csv", index=False)


if __name__ == "__main__":
    main()
