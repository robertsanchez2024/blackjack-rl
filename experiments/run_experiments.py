"""Main experiment: 4 playing agents x 3 betting rules x 15 table setups.

A session starts the agent at $10,000 and plays up to 5,000 rounds, stopping
early if the bankroll falls below the $25 minimum bet (ruin). The agent sits
in the first seat; any other seats play basic strategy with a flat bet, so
the agent sees their cards as a real player would.

Session k of a setup uses the same shoe seed for every agent and betting rule
(common random numbers), so they face the same shuffles.

One row per session goes to results/raw/sessions.csv (not in git); run
summarize_results.py afterwards for the tables that are committed.

Run from the repository root:
    python experiments/run_experiments.py [sessions] [rounds]
Defaults: 400 sessions of up to 5,000 rounds.
"""
import csv
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from blackjack.agents import RandomAgent, hi_lo_action  # noqa: E402
from blackjack.betting import Martingale, flat, hi_lo_spread  # noqa: E402
from blackjack.learner import MCLearner  # noqa: E402
from blackjack.strategy import basic_action  # noqa: E402
from blackjack.table import RULES, Table, TablePlayer  # noqa: E402

DECKS = (1, 2, 6, 8, 0)   # 0 means an infinite deck
PLAYERS = (1, 4, 7)
AGENTS = ("random", "basic", "hi_lo", "learned")
BETTING = ("flat", "martingale", "hi_lo_spread")
START = 10_000
CHUNK = 25                # sessions per job
PROCESSES = 10
POLICY_DIR = ROOT / "results" / "policies"
OUT = ROOT / "results" / "raw" / "sessions.csv"
FIELDS = ["decks", "players", "agent", "betting", "session", "rounds",
          "final_bankroll", "profit", "wagered", "ruined", "hands", "wins",
          "pushes", "losses", "martingale_busts"]


def setup_name(num_decks, num_players):
    return f"{'inf' if num_decks == 0 else f'{num_decks}d'}_{num_players}p"


def make_agent(name, num_decks, num_players, seed):
    if name == "random":
        return RandomAgent(seed=seed)
    if name == "basic":
        return basic_action
    if name == "hi_lo":
        return hi_lo_action
    return MCLearner.load(POLICY_DIR / f"{setup_name(num_decks, num_players)}.npz")


def make_bet(name):
    return {"flat": flat, "hi_lo_spread": hi_lo_spread}.get(name) or Martingale()


def play_session(num_decks, num_players, agent_name, bet_name, session, max_rounds):
    seed = 1_000_003 * session + 7_919 * num_decks + num_players   # same for every agent/bet
    agent = make_agent(agent_name, num_decks, num_players, seed)
    bet = make_bet(bet_name)
    player = TablePlayer(START, strategy_func=agent, wager_func=bet)
    others = [TablePlayer(10**12) for _ in range(num_players - 1)]
    for other in others:
        other.strategy_func = basic_action
    table = Table([player] + others, num_decks=num_decks, seed=seed)
    if isinstance(agent, MCLearner):
        agent.table = table

    rounds = wins = pushes = losses = 0
    while rounds < max_rounds and player.bankroll >= RULES["min_bet"]:
        table.play_round()
        rounds += 1
        for hand in player.history:
            result = hand["result"]
            wins += result == "win"
            pushes += result == "push"
            losses += result == "loss"
    return {
        "decks": num_decks or "inf", "players": num_players, "agent": agent_name,
        "betting": bet_name, "session": session, "rounds": rounds,
        "final_bankroll": player.bankroll, "profit": player.bankroll - START,
        "wagered": player.total_wagered, "ruined": int(player.bankroll < RULES["min_bet"]),
        "hands": wins + pushes + losses, "wins": wins, "pushes": pushes, "losses": losses,
        "martingale_busts": getattr(bet, "busts", 0),
    }


def run_chunk(job):
    num_decks, num_players, agent, bet, first, count, max_rounds = job
    return [play_session(num_decks, num_players, agent, bet, s, max_rounds)
            for s in range(first, first + count)]


def jobs(sessions, max_rounds):
    # Largest tables first, so the slowest jobs do not end up last.
    for num_players in sorted(PLAYERS, reverse=True):
        for num_decks in DECKS:
            for agent in AGENTS:
                for bet in BETTING:
                    for first in range(0, sessions, CHUNK):
                        yield (num_decks, num_players, agent, bet, first,
                               min(CHUNK, sessions - first), max_rounds)


if __name__ == "__main__":
    sessions = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    max_rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 5_000
    OUT.parent.mkdir(parents=True, exist_ok=True)
    work = list(jobs(sessions, max_rounds))
    start = time.perf_counter()
    with open(OUT, "w", newline="") as f, Pool(PROCESSES) as pool:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for done, rows in enumerate(pool.imap_unordered(run_chunk, work), start=1):
            writer.writerows(rows)
            f.flush()
            if done % 20 == 0 or done == len(work):
                minutes = (time.perf_counter() - start) / 60
                print(f"{done}/{len(work)} jobs, {minutes:.1f} min", flush=True)
    print(f"wrote {OUT}")
