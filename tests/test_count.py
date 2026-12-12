"""Tests for the true count and for what a player knows when betting."""
from math import inf

import pytest
from helpers import shoe, stand
from py21.game import Game
from py21.player import Player

from blackjack.shoe import Shoe
from blackjack.table import RULES, Table, TablePlayer, hi_lo_true_count, hi_lo_value


def test_hi_lo_values():
    cards = shoe("2 6 7 9 10 J Q K A", size=9)
    assert [hi_lo_value(card) for card in cards] == [1, 1, 0, 0, -1, -1, -1, -1, -1]


def test_a_full_deck_counts_to_zero():
    deck = Shoe(1)
    assert sum(hi_lo_value(card) for card in deck.deck + deck.on_table) == 0


def test_unmodified_py21_does_not_count_aces():
    """Documents the py21 bug that Table corrects."""
    game = Game([Player(10_000)])
    game._count(shoe("A", size=1)[0])
    assert game.count == 0


@pytest.mark.parametrize(
    "running_count, decks_left, expected",
    [
        (9, 5, 1),     # 1.8 rounds down to 1
        (9, 4.5, 2),
        (-3, 6, -1),   # -0.5 rounds down to -1, not up to 0
        (50, inf, 0),  # infinite deck
        (-50, inf, 0),
    ],
)
def test_true_count(running_count, decks_left, expected):
    assert hi_lo_true_count(running_count, decks_left) == expected


@pytest.mark.parametrize(
    "cards_left, expected", [(312, 6), (240, 4.5), (160, 3), (5, 0.5), (0, 0.5)]
)
def test_decks_left_is_to_the_nearest_half(cards_left, expected):
    deck = Shoe(6)
    deck.deck = shoe("", size=cards_left)
    assert deck.decks_left == expected


def recording_player(player_class, seen):
    """A player who notes the true count offered each time they bet."""
    def bet_minimum(player, min_bet, max_bet, true_count, **_):
        seen.append(true_count)
        return min_bet

    return player_class(10_000, strategy_func=stand, wager_func=bet_minimum)


# Every player's first card is a 5, which would push the count up.
SEVEN_FIVES = "5 5 5 5 5 5 5"


def test_bets_ignore_cards_from_the_new_round():
    seen = []
    table = Table([recording_player(TablePlayer, seen) for _ in range(7)], num_decks=1)
    table.deck.deck = shoe(SEVEN_FIVES, size=52)
    table.play_round()
    assert seen == [0] * 7


def test_unmodified_py21_leaks_new_cards_into_the_bet():
    """Documents the py21 behaviour that TablePlayer corrects."""
    seen = []
    players = [recording_player(Player, seen) for _ in range(7)]
    game = Game(players, rules={**RULES, "num_decks": 1})
    game.deck.deck = shoe(SEVEN_FIVES, size=52)
    game.play_round()
    assert all(true_count > 0 for true_count in seen)
    assert seen[-1] > 8  # the last seat bets after seeing seven cards


def test_next_bet_uses_every_card_from_the_last_round():
    seen = []
    table = Table([recording_player(TablePlayer, seen)], num_decks=1)
    # Player 5 + 6. Dealer 5 + 6 + 6 = 17. Five low cards, and 52 cards left.
    table.deck.deck = shoe("5 5 6 6 6", size=57)
    table.play_round()
    table.play_round()
    assert seen == [0, 5]


def test_table_rejects_players_who_could_see_new_cards():
    with pytest.raises(TypeError):
        Table([Player(10_000)], num_decks=6)


def test_players_are_told_the_decks_left():
    told = []

    def bet(min_bet, decks_left, **_):
        told.append(("bet", decks_left))
        return min_bet

    def play(decks_left, **_):
        told.append(("play", decks_left))
        return "STAND"

    table = Table([TablePlayer(10_000, strategy_func=play, wager_func=bet)], num_decks=1)
    table.deck.deck = shoe("10 10 10 10", size=40)
    table.play_round()
    assert told == [("bet", 1.0), ("play", 0.5)]  # 40 cards, then 36
