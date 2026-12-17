"""Train one Monte Carlo learner per table setup: decks {1, 2, 6, 8, infinite}
x players {1, 4, 7}. Each setup runs in its own process with its own seed.

Learned tables go to results/policies/<decks>d_<players>p.npz (not in git,
rebuild with this script); a summary goes to results/training_log.csv.

Run from the repository root:
    python experiments/train_learners.py [hands_per_setup]
Default: 50,000,000 hands per setup.
"""
import csv
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from blackjack.learner import train  # noqa: E402

DECKS = (1, 2, 6, 8, 0)   # 0 means an infinite deck
PLAYERS = (1, 4, 7)
PROCESSES = 10
POLICY_DIR = ROOT / "results" / "policies"
LOG = ROOT / "results" / "training_log.csv"


def name(num_decks, num_players):
    return f"{'inf' if num_decks == 0 else f'{num_decks}d'}_{num_players}p"


def run(job):
    num_decks, num_players, hands, seed = job
    start = time.perf_counter()
    learner = train(num_decks, num_players, train_hands=hands, seed=seed)
    minutes = (time.perf_counter() - start) / 60
    learner.save(POLICY_DIR / f"{name(num_decks, num_players)}.npz")
    states, pairs = learner.coverage()
    row = {"setup": name(num_decks, num_players), "decks": num_decks or "inf",
           "players": num_players, "hands": learner.hands_seen, "seed": seed,
           "minutes": round(minutes, 1), "states_visited": round(states, 4),
           "state_moves_visited": round(pairs, 4)}
    print(", ".join(f"{k}={v}" for k, v in row.items()), flush=True)
    return row


if __name__ == "__main__":
    hands = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000_000
    POLICY_DIR.mkdir(parents=True, exist_ok=True)
    jobs = [(d, p, hands, 1_000 + i)
            for i, (d, p) in enumerate((d, p) for d in DECKS for p in PLAYERS)]
    with Pool(PROCESSES) as pool:
        rows = pool.map(run, jobs, chunksize=1)
    with open(LOG, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {LOG}")
