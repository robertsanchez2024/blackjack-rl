"""Payout tests. Each one stacks the shoe so the outcome is known by hand.

Deal order: one card to each player, dealer up card, second card to each
player, dealer hole card, then any drawn cards.
"""
import pytest
from helpers import shoe, stand
from py21.game import Game
from py21.player import Player

from blackjack.table import RULES, Table, TablePlayer

BET = 25


def play(cards, *strategies, engine="ours"):
    """Play one round from a stacked shoe; return each player's profit."""
    player_class = TablePlayer if engine == "ours" else Player
    players = [player_class(10_000, strategy_func=s) for s in strategies]
    if engine == "ours":
        table = Table(players, num_decks=6)
    else:
        table = Game(players, rules={**RULES, "num_decks": 6})
    table.deck.deck = shoe(cards)
    table.play_round()
    return [p.bankroll - 10_000 for p in players]


# Player 1 has A K. Player 2 stands on 17, so the dealer plays 5 + 10 + 6 = 21.
NATURAL_VS_DRAWN_21 = "A 10 5 K 7 10 6"


def test_natural_beats_dealer_drawn_21():
    assert play(NATURAL_VS_DRAWN_21, stand, stand) == [1.5 * BET, -BET]


def test_unmodified_py21_wrongly_pushes_that_natural():
    """Documents the py21 bug that Table corrects."""
    assert play(NATURAL_VS_DRAWN_21, stand, stand, engine="py21") == [0, -BET]


@pytest.mark.parametrize(
    "cards, profit",
    [
        ("A 10 K A", 0),              # natural vs dealer natural: push
        ("10 10 10 A", -BET),         # 20 vs dealer natural: loss
        ("A 9 K 10", 1.5 * BET),      # natural vs 19: pays 3:2
        ("10 10 9 8", BET),           # 19 vs 18: win
        ("10 10 8 9", -BET),          # 18 vs 19: loss
        ("10 10 9 9", 0),             # 19 vs 19: push
        ("10 6 3 10 K", BET),         # dealer 16 draws a king and busts: win
    ],
)
def test_single_player_outcomes(cards, profit):
    assert play(cards, stand) == [profit]


def test_player_bust_loses_even_when_dealer_busts():
    def hit_to_17(hand, **_):
        return "HIT" if hand.total < 17 else "STAND"

    # Player 1: 10 + 6 + K busts. Player 2 stands. Dealer: 6 + 10 + Q busts.
    assert play("10 10 6 6 9 10 K Q", hit_to_17, stand) == [-BET, BET]


def test_double_wins_twice_the_bet():
    def double(hand, **_):
        return "DOUBLE" if "DOUBLE" in hand.valid_actions else "STAND"

    assert play("6 10 5 8 10", double) == [2 * BET]  # 11 + 10 = 21 vs 18


def test_split_ace_ten_is_not_a_natural():
    def split_once(hand, **_):
        return "SPLIT" if not hand.from_split else "STAND"

    # Both split aces get a king. Dealer 5 + 10 + 6 = 21, so both hands push.
    assert play("A 5 A 10 K K 6", split_once) == [0]
    # Against a dealer 18 each 21 wins 1:1, not 3:2.
    assert play("A 10 A 8 K K", split_once) == [2 * BET]


def test_unmodified_py21_skips_the_dealer_after_split_ace_ten():
    """Documents the second py21 bug: the dealer stops on 15 and loses."""
    def split_once(hand, **_):
        return "SPLIT" if not hand.from_split else "STAND"

    assert play("A 5 A 10 K K 6", split_once, engine="py21") == [2 * BET]


def test_history_holds_only_the_latest_round():
    player = TablePlayer(10_000, strategy_func=stand)
    table = Table([player], num_decks=6)
    table.play_round()
    table.play_round()
    assert [hand["round_id"] for hand in player.history] == [2]
