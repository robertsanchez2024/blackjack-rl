"""Measure simulator speed, to check that the experiment plan is affordable.

Run from the repository root: python experiments/benchmark.py
"""
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from blackjack.table import Table, TablePlayer  # noqa: E402

PROCESSES = 10
ROUNDS = {1: 400_000, 4: 150_000, 7: 100_000}  # rounds per process


def play(job):
    num_players, rounds, seed = job
    table = Table([TablePlayer(10**12) for _ in range(num_players)], num_decks=6, seed=seed)
    for _ in range(rounds):
        table.play_round()


if __name__ == "__main__":
    with Pool(PROCESSES) as pool:
        pool.map(abs, range(1000))  # start the processes before timing
        for num_players, rounds in ROUNDS.items():
            jobs = [(num_players, rounds, seed) for seed in range(PROCESSES)]
            start = time.perf_counter()
            pool.map(play, jobs, chunksize=1)
            speed = PROCESSES * rounds / (time.perf_counter() - start)
            print(f"{num_players} players: {speed:,.0f} rounds/s", flush=True)
