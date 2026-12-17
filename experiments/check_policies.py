"""Sanity checks on the trained learners (run train_learners.py first).

1. Infinite deck: how often the learned move matches the basic strategy chart.
2. Six decks: the learned move for Illustrious 18 hands at each true count.
3. House edge (flat bet, same cards) for learned, basic and Hi-Lo play.

Run from the repository root: python experiments/check_policies.py [rounds]
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from blackjack.agents import hi_lo_action  # noqa: E402
from blackjack.learner import ACTIONS, MCLearner, state_index  # noqa: E402
from blackjack.shoe import InfiniteShoe, Shoe  # noqa: E402
from blackjack.strategy import HARD, SOFT, basic_action  # noqa: E402
from blackjack.table import RULES, Table, TablePlayer  # noqa: E402

POLICIES = ROOT / "results" / "policies"
CHART_MOVE = {"H": "HIT", "S": "STAND", "Dh": "DOUBLE", "Ds": "DOUBLE"}
SHORT = {"HIT": "H", "STAND": "S", "DOUBLE": "D"}


def best(learner, state):
    return ACTIONS[int(np.argmax(learner.q[state]))]


def chart_agreement(learner):
    deck = InfiniteShoe()
    agree = total = 0
    misses = []
    for soft, chart, totals in [(False, HARD, range(5, 21)), (True, SOFT, range(13, 21))]:
        for t in totals:
            for up in range(2, 12):
                state = state_index(t, up, soft, 0, deck)
                if (learner.n[state] == 0).any():
                    continue
                total += 1
                want = CHART_MOVE[chart[(t, up)]]
                if best(learner, state) == want:
                    agree += 1
                else:
                    gap = learner.q[state].max() - learner.q[state][ACTIONS.index(want)]
                    misses.append(f"{'soft' if soft else 'hard'} {t} vs {'A' if up == 11 else up}: "
                                  f"learned {best(learner, state)}, chart {want} (gap {gap:.3f} bets)")
    return agree, total, misses


def count_table(learner):
    """Learned move by true count, first shoe bin, for the I18 hard totals."""
    deck = Shoe(6, seed=0)   # full shoe: first shoe bin
    rows = []
    for t, up in [(16, 10), (15, 10), (16, 9), (12, 2), (12, 3), (12, 4), (13, 2), (10, 10), (11, 11), (9, 2)]:
        moves = []
        for tc in range(-3, 4):
            state = state_index(t, up, False, tc, deck)
            moves.append(SHORT[best(learner, state)] if learner.n[state].min() > 0 else ".")
        rows.append(f"{t:>2} vs {'A' if up == 11 else up:>2}:  " + "  ".join(moves))
    return rows


def house_edge(job):
    label, num_decks, rounds = job
    if label == "learned":
        learner = MCLearner.load(POLICIES / f"{num_decks}d_1p.npz")
        strategy = learner
    else:
        strategy = {"basic": basic_action, "hi_lo": hi_lo_action}[label]
    player = TablePlayer(10**15, strategy_func=strategy)
    table = Table([player], num_decks=num_decks, seed=2024)   # same cards for all
    if label == "learned":
        learner.table = table
    start = player.bankroll
    for _ in range(rounds):
        table.play_round()
    return label, -(player.bankroll - start) / RULES["min_bet"] / rounds


if __name__ == "__main__":
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000_000
    agree, total, misses = chart_agreement(MCLearner.load(POLICIES / "inf_1p.npz"))
    print(f"Infinite deck, 1 player: learned move matches the chart in {agree}/{total} = {agree / total:.1%}")
    for miss in misses:
        print("   ", miss)

    print("\nSix decks, 1 player: learned move by true count (H/S/D, '.' = untried)")
    print("           TC: -3 -2 -1  0 +1 +2 +3")
    for row in count_table(MCLearner.load(POLICIES / "6d_1p.npz")):
        print("   ", row)

    jobs = [(label, 6, rounds) for label in ("learned", "basic", "hi_lo")]
    with Pool(len(jobs)) as pool:
        results = pool.map(house_edge, jobs)
    print(f"\nSix decks, 1 player, flat bet, {rounds:,} rounds on the same cards:")
    for label, edge in results:
        print(f"    {label:8s} house edge {edge:.3%}")
