"""Check the simulator: basic strategy should lose about 0.4-0.5% of each bet.

One player, flat minimum bet, stand-on-soft-17 basic strategy. The rounds are
split across processes, each with its own seed. Prints the house edge (average
loss per round, as a share of the starting bet) with a 95% confidence interval.

Run from the repository root:
    python experiments/validate_house_edge.py [rounds] [decks]
Defaults: 40,000,000 rounds, 6 decks (0 means an infinite deck).
"""
import sys
import time
from math import sqrt
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from blackjack.strategy import basic_action  # noqa: E402
from blackjack.table import RULES, Table, TablePlayer  # noqa: E402

PROCESSES = 10
BET = RULES["min_bet"]


def play(job):
    """Play `rounds` rounds; return (rounds, sum, sum of squares) of profit in bets."""
    rounds, num_decks, seed = job
    player = TablePlayer(10**12, strategy_func=basic_action)
    table = Table([player], num_decks=num_decks, seed=seed)
    total = total_sq = 0.0
    for _ in range(rounds):
        before = player.bankroll
        table.play_round()
        profit = (player.bankroll - before) / BET
        total += profit
        total_sq += profit * profit
    return rounds, total, total_sq


if __name__ == "__main__":
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 40_000_000
    num_decks = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    per_process = rounds // PROCESSES
    jobs = [(per_process, num_decks, seed) for seed in range(PROCESSES)]

    start = time.perf_counter()
    with Pool(PROCESSES) as pool:
        results = pool.map(play, jobs, chunksize=1)
    seconds = time.perf_counter() - start

    n = sum(r[0] for r in results)
    mean = sum(r[1] for r in results) / n
    sd = sqrt(sum(r[2] for r in results) / n - mean**2)
    half_width = 1.96 * sd / sqrt(n)
    decks = "infinite deck" if num_decks == 0 else f"{num_decks} decks"
    print(f"{decks}, {n:,} rounds in {seconds:.0f} s")
    print(f"house edge: {-mean:.3%} +/- {half_width:.3%} (95% CI)")
    print(f"standard deviation per round: {sd:.3f} bets")
