"""Tests for the Hi-Lo agent: basic strategy plus Illustrious 18 changes."""
from math import inf

import pytest

from blackjack.agents import ILLUSTRIOUS_17, hi_lo_action
from blackjack.betting import hi_lo_spread
from blackjack.strategy import basic_action
from blackjack.table import Table, TablePlayer
from test_strategy import make_hand

# Two cards that are not a pair, for each hard total used in the table.
CARDS = {9: (5, 4), 10: (6, 4), 11: (6, 5), 12: (10, 2), 13: (10, 3),
         15: (10, 5), 16: (10, 6), "10,10": (10, "K")}


def hand_for(key):
    return make_hand(*CARDS[key[0]])


def act(hand, up, tc, decks_left=4):
    return hi_lo_action(hand=hand, dealer_up=up, true_count=tc, decks_left=decks_left)


def test_there_are_17_changes():
    assert len(ILLUSTRIOUS_17) == 17


@pytest.mark.parametrize("key", list(ILLUSTRIOUS_17))
def test_each_change_switches_at_its_count(key):
    move, direction, index = ILLUSTRIOUS_17[key]
    past = index - 1 if direction == ">=" else index + 1
    up = key[1]
    chart_move = basic_action(hand_for(key), up)
    # At the index the count changes the move, and the change is real.
    assert act(hand_for(key), up, index) == move != chart_move
    # One step the other way, it is basic strategy again.
    assert act(hand_for(key), up, past) == chart_move


def test_infinite_deck_is_plain_basic_strategy():
    assert act(make_hand(10, 6), 10, 0, decks_left=inf) == "HIT"
    assert act(make_hand(10, 6), 10, 0) == "STAND"


def test_changes_apply_to_hands_of_more_than_two_cards():
    assert act(make_hand(4, 5, 7), 10, 1) == "STAND"     # hard 16 vs 10


def test_doubling_change_hits_when_doubling_is_not_allowed():
    assert act(make_hand(2, 3, 5), 10, 6) == "HIT"       # hard 10 vs 10


def test_chart_splits_come_before_total_changes():
    assert act(make_hand(8, 8), 10, 3) == "SPLIT"        # not "stand on 16"


def test_soft_hands_are_not_changed():
    assert act(make_hand("A", 5), 10, 6) == "HIT"        # soft 16 vs 10


def test_runs_on_a_real_table_and_differs_from_basic():
    players = [TablePlayer(10**9, strategy_func=s, wager_func=hi_lo_spread)
               for s in (hi_lo_action, basic_action)]
    results = []
    for player in players:
        table = Table([player], num_decks=6, seed=5)
        for _ in range(3_000):
            table.play_round()
        results.append(player.bankroll)
    assert results[0] != results[1]
