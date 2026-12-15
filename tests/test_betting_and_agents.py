"""Tests for the betting rules and the random agent."""
from types import SimpleNamespace

import pytest

from blackjack.agents import RandomAgent
from blackjack.betting import CAP, UNIT, Martingale, flat, hi_lo_spread, hi_lo_units
from blackjack.strategy import basic_action
from blackjack.table import Table, TablePlayer


def bet_round(rule, player, result, **kwargs):
    """Bet like py21 does (take the bet, then pay out); return the bet."""
    bet = rule(player=player, **kwargs)
    player.bankroll -= bet
    player.bankroll += {"loss": 0, "push": bet, "win": 2 * bet}[result]
    return bet


# --- flat and Hi-Lo spread --------------------------------------------------

def test_flat_bets_one_unit():
    assert flat(SimpleNamespace(bankroll=10_000)) == UNIT


@pytest.mark.parametrize("true_count, units", [
    (-4, 1), (0, 1), (1, 1), (2, 2), (3, 4), (4, 6), (5, 8), (9, 8),
])
def test_hi_lo_units(true_count, units):
    assert hi_lo_units(true_count) == units


def test_hi_lo_spread_never_bets_more_than_the_bankroll():
    assert hi_lo_spread(SimpleNamespace(bankroll=10_000), true_count=5) == 8 * UNIT
    assert hi_lo_spread(SimpleNamespace(bankroll=60), true_count=5) == 60


# --- Martingale -------------------------------------------------------------

def test_martingale_doubles_on_loss_keeps_on_push_resets_on_win():
    player, rule = SimpleNamespace(bankroll=10_000), Martingale()
    results = ["loss", "loss", "push", "loss", "win", "loss"]
    bets = [bet_round(rule, player, r) for r in results] + [rule(player=player)]
    assert bets == [UNIT, 2 * UNIT, 4 * UNIT, 4 * UNIT, 8 * UNIT, UNIT, 2 * UNIT]
    assert rule.busts == 0


def test_martingale_resets_at_the_table_cap():
    player, rule = SimpleNamespace(bankroll=100_000), Martingale()
    # 25, 50, 100, 200, 400, 800 all lose; 1,600 would pass the $1,000 cap.
    bets = [bet_round(rule, player, "loss") for _ in range(7)]
    assert bets == [25, 50, 100, 200, 400, 800, 25]
    assert CAP < 1_600
    assert rule.busts == 1


def test_martingale_resets_when_bankroll_is_short():
    player, rule = SimpleNamespace(bankroll=200), Martingale()
    bets = [bet_round(rule, player, "loss") for _ in range(3)]
    # Left with 125 after losing 25 and 50, so 100 is fine; then 25 left.
    assert bets == [25, 50, 100]
    assert rule(player=player) == UNIT    # 200 would pass the bankroll
    assert rule.busts == 1


# --- the random agent -------------------------------------------------------

def play(rounds, strategy, wager=flat, seed=0):
    player = TablePlayer(10**9, strategy_func=strategy, wager_func=wager)
    table = Table([player], num_decks=6, seed=seed)
    for _ in range(rounds):
        table.play_round()
    return player


def test_random_agent_uses_every_move_and_is_reproducible():
    agent = RandomAgent(seed=1)
    moves = []

    def recording(hand, **kwargs):
        move = agent(hand=hand, **kwargs)
        moves.append(move)
        return move

    first = play(2_000, recording)
    assert set(moves) == {"HIT", "STAND", "DOUBLE", "SPLIT"}
    again = play(2_000, RandomAgent(seed=1))
    assert again.bankroll == first.bankroll


def test_random_agent_loses_far_more_than_basic_strategy():
    random_loss = 10**9 - play(20_000, RandomAgent(seed=2)).bankroll
    basic_loss = 10**9 - play(20_000, basic_action).bankroll
    assert random_loss > 5 * max(basic_loss, UNIT * 100)


# --- betting rules on a real table -----------------------------------------

def test_each_betting_rule_runs_on_the_table():
    """Same cards for each rule; only flat should wager exactly 1 unit a round
    (plus doubles and splits, which basic strategy plays the same each time)."""
    wagered = {name: play(5_000, basic_action, wager=rule).total_wagered
               for name, rule in [("flat", flat), ("hi_lo", hi_lo_spread),
                                  ("martingale", Martingale())]}
    # The table passes the true count to the bet, so the spread raises bets.
    assert wagered["hi_lo"] > 1.2 * wagered["flat"]
    assert wagered["martingale"] > 1.2 * wagered["flat"]
