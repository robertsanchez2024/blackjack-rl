"""Summarize results/raw/sessions.csv into results/summary.csv (committed).

One row per (decks, players, agent, betting rule):
- ev_per_dollar: total profit / total wagered, with a 95% interval
  (delta method over sessions)
- p_profit, p_ruin: share of sessions that ended ahead / went broke
- win, push, loss: share of hands
- busts_per_1000_rounds: Martingale resets

Run from the repository root: python experiments/summarize_results.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "sessions.csv"
OUT = ROOT / "results" / "summary.csv"


def summarize(group):
    profit, wagered = group["profit"].to_numpy(float), group["wagered"].to_numpy(float)
    n = len(group)
    ev = profit.sum() / wagered.sum()
    # Delta-method standard error of a ratio of sums.
    se = np.std(profit - ev * wagered, ddof=1) / (wagered.mean() * np.sqrt(n))
    hands = group["hands"].sum()
    return pd.Series({
        "sessions": n,
        "rounds_mean": group["rounds"].mean(),
        "ev_per_dollar": ev,
        "ev_ci95": 1.96 * se,
        "profit_mean": profit.mean(),
        "profit_median": np.median(profit),
        "p_profit": (profit > 0).mean(),
        "p_ruin": group["ruined"].mean(),
        "win": group["wins"].sum() / hands,
        "push": group["pushes"].sum() / hands,
        "loss": group["losses"].sum() / hands,
        "busts_per_1000_rounds": 1000 * group["martingale_busts"].sum() / group["rounds"].sum(),
    })


if __name__ == "__main__":
    sessions = pd.read_csv(RAW)
    keys = ["decks", "players", "agent", "betting"]
    summary = sessions.groupby(keys).apply(summarize, include_groups=False).reset_index()
    summary.to_csv(OUT, index=False, float_format="%.5f")
    print(f"{len(sessions):,} sessions -> {len(summary)} rows in {OUT}")
