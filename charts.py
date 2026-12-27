"""Charts required for Part C. Functions return figures and never save files."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


METRO = ["Bengaluru", "Delhi", "Hyderabad", "Mumbai"]


def chart_city_bar(tickets):
    closed = tickets.loc[tickets.resolution_hours.notna()]
    means = closed.loc[closed.city.isin(METRO)].groupby("city").resolution_hours.mean().reindex(METRO)
    fig, ax = plt.subplots(figsize=(8, 5))
    means.plot(kind="bar", ax=ax, color="#3274a1")
    ax.set_title(f"Mean resolution time ranges from {means.min():.1f} to {means.max():.1f} hours")
    ax.set_xlabel("Metro city")
    ax.set_ylabel("Mean resolution hours")
    ax.set_ylim(bottom=0)
    return fig


def chart_resolution_hist(tickets):
    values = tickets.loc[tickets.resolution_hours.notna(), "resolution_hours"]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(values, bins=30, color="#4c956c", edgecolor="white")
    ax.set_title(f"Closed-ticket resolution time: median {values.median():.1f} hours")
    ax.set_xlabel("Resolution hours")
    ax.set_ylabel("Ticket count")
    return fig


def chart_corr_heatmap(features):
    numeric = features.select_dtypes(include="number")
    corr = numeric.corr()
    fig, ax = plt.subplots(figsize=(8, 6))
    image = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr.columns)), labels=corr.columns, rotation=45, ha="right")
    ax.set_yticks(range(len(corr.index)), labels=corr.index)
    ax.set_title(f"Subscriber feature correlations across {len(corr.columns)} measures")
    fig.colorbar(image, ax=ax, label="Correlation")
    fig.tight_layout()
    return fig
