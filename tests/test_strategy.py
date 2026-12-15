"""Tests for the stand-on-soft-17 basic strategy chart."""
import pytest
from py21.card import Card
from py21.hand import Hand
from py21.strategies import BASIC_HARD, BASIC_SOFT, BASIC_SPLIT

from blackjack.strategy import HARD, PAIRS, SOFT, basic_action
from blackjack.table import Table, TablePlayer

RANK = {"A": 14, "K": 13}


def make_hand(*cards, from_split=False):
    """A real py21 hand on our table's rules, e.g. make_hand("A", 7)."""
    player = TablePlayer(10_000)
    params = Table([player], num_decks=6).game_params
    ranks = [RANK.get(c, c) for c in cards]
    hand = Hand(Card(ranks[0], "S"), from_split=from_split, game_params=params)
    hand.player, hand.wager = player, 25
    for rank in ranks[1:]:
        hand.add_card(Card(rank, "S"))
    return hand


# --- the chart against py21's hits-soft-17 chart ---------------------------

# py21's surrender codes, played as they are when surrender is not offered.
NO_SURRENDER = {"Rh": "H", "Rs": "S", "Rp": "P"}


def py21_cells(chart):
    return {(row, int(up)): NO_SURRENDER.get(code, code)
            for up, column in chart.items() for row, code in column.items()}


def test_hard_chart_differs_from_py21_only_at_11_vs_ace():
    theirs = py21_cells(BASIC_HARD)
    changed = {cell: (theirs[cell], HARD[cell])
               for cell in HARD if HARD[cell] != theirs[cell]}
    assert changed == {(11, 11): ("Dh", "H")}


def test_soft_chart_differs_from_py21_only_at_a8_v6_and_a7_v2():
    theirs = py21_cells(BASIC_SOFT)
    changed = {cell: (theirs[cell], SOFT[cell])
               for cell in SOFT if SOFT[cell] != theirs[cell]}
    assert changed == {(19, 6): ("Ds", "S"), (18, 2): ("Ds", "S")}


def test_pair_chart_splits_exactly_where_py21_does():
    # With double after split allowed, py21's "Ph" (split if DAS) means split.
    theirs = {cell: code in ("P", "Ph") for cell, code in py21_cells(BASIC_SPLIT).items()}
    ours = {cell: code == "Y" for cell, code in PAIRS.items()}
    assert ours == theirs


def test_charts_cover_every_reachable_cell():
    ups = range(2, 12)
    assert set(HARD) == {(t, u) for t in range(4, 22) for u in ups}
    assert set(SOFT) == {(t, u) for t in range(12, 22) for u in ups}
    assert set(PAIRS) == {(p, u) for p in range(2, 12) for u in ups}


# --- the function on real hands --------------------------------------------

@pytest.mark.parametrize("cards, dealer_up, expected", [
    # The three stand-on-soft-17 cells
    ((6, 5), 11, "HIT"),
    (("A", 8), 6, "STAND"),
    (("A", 7), 2, "STAND"),
    # Neighbours that do not change
    ((6, 5), 10, "DOUBLE"),
    (("A", 7), 3, "DOUBLE"),
    (("A", 7), 9, "HIT"),
    ((10, 6), 10, "HIT"),      # surrender is off, so hit 16 vs 10
    ((10, 2), 4, "STAND"),
    # Pairs
    (("A", "A"), 11, "SPLIT"),
    ((8, 8), 11, "SPLIT"),
    ((9, 9), 7, "STAND"),      # not split: hard 18 stands
    ((5, 5), 6, "DOUBLE"),     # not split: hard 10 doubles
    ((10, "K"), 6, "STAND"),   # a ten and a king are a pair of tens
])
def test_two_card_decisions(cards, dealer_up, expected):
    assert basic_action(make_hand(*cards), dealer_up) == expected


def test_double_falls_back_with_three_cards():
    assert basic_action(make_hand(2, 3, 6), 5) == "HIT"          # 11: Dh
    assert basic_action(make_hand("A", 2, 5), 4) == "STAND"      # soft 18: Ds


def test_double_after_split_is_allowed():
    assert basic_action(make_hand(6, 5, from_split=True), 6) == "DOUBLE"


def test_works_as_a_py21_strategy_func():
    """py21 calls strategy functions with extra keyword arguments."""
    hand = make_hand(10, 6)
    assert basic_action(player=hand.player, hand=hand, dealer_up=7,
                        game_params=hand.game_params, count=3) == "HIT"
