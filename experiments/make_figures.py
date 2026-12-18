"""Draw the paper's figures from results/summary.csv into figures/*.pdf.

Run from the repository root:
    python experiments/make_figures.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"

DECKS = [1, 2, 6, 8, float("inf")]
DECK_LABELS = ["1", "2", "6", "8", "Infinite"]
X = range(len(DECKS))

# Categorical colors follow the entity, in a fixed order.
AGENT_COLOR = {"basic": "#257de0", "hi_lo": "#f47230", "learned": "#00b894"}
AGENT_NAME = {"basic": "Basic strategy", "hi_lo": "Hi-Lo", "learned": "Learner"}
AGENT_MARKER = {"basic": "o", "hi_lo": "s", "learned": "^"}
# Players are ordered, so they use one hue from light to dark.
PLAYER_COLOR = {1: "#0e3d7e", 4: "#2370cd", 7: "#6aabf1"}
BET_COLOR = {"flat": "#257de0", "hi_lo_spread": "#f47230", "martingale": "#00b894"}
BET_NAME = {"flat": "Flat", "hi_lo_spread": "Hi-Lo\nspread", "martingale": "Martingale"}

TEXT = "#333333"
GRID = "#e5e5e5"

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "axes.edgecolor": "#999999",
    "axes.labelcolor": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": False,
})


def style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.axhline(0, color="#999999", linewidth=0.8)


def ev_by_decks(data, ax, key, colors, names, markers=None):
    """One line per value of `key`: EV per dollar (%) with 95% bars over deck counts."""
    for value, color in colors.items():
        rows = data[data[key] == value].set_index("decks").loc[DECKS]
        ax.errorbar(
            X, rows["ev_per_dollar"] * 100, yerr=rows["ev_ci95"] * 100,
            color=color, marker=(markers or {}).get(value, "o"), markersize=5,
            linewidth=1.6, capsize=2.5, elinewidth=1, label=names[value],
        )
    ax.set_xticks(list(X), DECK_LABELS)
    ax.set_xlabel("Decks in the shoe")
    ax.set_ylabel("Average return per dollar bet (%)")
    style(ax)


def fig_agents(d):
    """Hi-Lo spread betting, one player: how each way of playing does by deck count."""
    data = d[(d.players == 1) & (d.betting == "hi_lo_spread") & (d.agent != "random")]
    fig, ax = plt.subplots(figsize=(5, 3))
    ev_by_decks(data, ax, "agent", AGENT_COLOR, AGENT_NAME, AGENT_MARKER)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT / "ev_by_decks_agents.pdf")


def fig_players(d):
    """Hi-Lo agent with spread betting: the effect of more players at the table."""
    data = d[(d.agent == "hi_lo") & (d.betting == "hi_lo_spread")]
    fig, ax = plt.subplots(figsize=(5, 3))
    names = {p: f"{p} player" + ("s" if p > 1 else "") for p in PLAYER_COLOR}
    markers = {1: "o", 4: "s", 7: "^"}
    ev_by_decks(data, ax, "players", PLAYER_COLOR, names, markers)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT / "ev_by_decks_players.pdf")


def fig_betting(d):
    """Basic strategy, 6 decks, one player: how each betting rule's sessions end."""
    data = d[(d.players == 1) & (d.decks == 6) & (d.agent == "basic")].set_index("betting")
    rules = ["flat", "hi_lo_spread", "martingale"]
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.6), sharey=True)
    for ax, column, title in zip(axes, ["p_profit", "p_ruin"],
                                 ["Sessions that finished ahead", "Sessions that went broke"]):
        values = data.loc[rules, column] * 100
        bars = ax.bar(range(3), values, width=0.6, edgecolor="white", linewidth=1,
                      color=[BET_COLOR[r] for r in rules])
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 1.5, f"{value:.0f}%",
                    ha="center", va="bottom", color=TEXT)
        ax.set_xticks(range(3), [BET_NAME[r] for r in rules])
        ax.set_title(title, color=TEXT, fontsize=9)
        ax.set_ylim(0, 100)
        ax.grid(axis="y", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Share of 400 sessions (%)")
    fig.tight_layout()
    fig.savefig(OUT / "betting_outcomes_6d.pdf")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    summary = pd.read_csv(ROOT / "results" / "summary.csv")
    fig_agents(summary)
    fig_players(summary)
    fig_betting(summary)
    print("Wrote", ", ".join(sorted(p.name for p in OUT.glob("*.pdf"))))
