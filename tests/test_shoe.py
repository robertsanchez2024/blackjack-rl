"""Tests for running out of cards mid-round, and for the infinite deck."""
from collections import Counter

from helpers import shoe, stand

from blackjack.shoe import InfiniteShoe, Shoe
from blackjack.table import Table, TablePlayer


def values(cards):
    return Counter(card.value for card in cards)


def test_no_card_is_lost_or_copied_when_the_shoe_runs_out():
    table = Table([TablePlayer(10**9) for _ in range(7)], num_decks=1, seed=1)
    deck = table.deck
    full_deck = values(deck.deck + deck.on_table)
    refills = 0
    original_refill = deck._refill

    def checked_refill():
        nonlocal refills
        refills += 1
        original_refill()
        assert values(deck.deck + deck.discards + deck.on_table) == full_deck

    deck._refill = checked_refill
    for _ in range(3000):
        table.play_round()
        assert values(deck.deck + deck.discards + deck.on_table) == full_deck
    assert refills > 50


def test_count_after_a_refill_uses_only_face_up_cards():
    counts = []

    def hit_once(hand, count, **_):
        counts.append(count)
        return "HIT" if len(hand) == 2 else "STAND"

    table = Table([TablePlayer(10_000, strategy_func=hit_once)], num_decks=1)
    # Player 5 + 6, dealer shows 10 with a 10 face down, and the shoe is empty.
    table.deck.deck = shoe("5 10 6 10", size=4)
    table.deck.discards = shoe("8 8 8", size=3)
    table.deck.on_table = []
    table.count = 7  # left over from earlier rounds
    table.play_round()
    # Before: 7 + 1 - 1 + 1. After: 5, 10, 6 and the new 8. The hidden 10 is
    # not counted, because the players have not seen it.
    assert counts == [8, 1]


def test_full_reshuffle_after_a_round_with_a_refill():
    table = Table([TablePlayer(10_000, strategy_func=stand)], num_decks=1)
    table.deck.deck = shoe("10 10 10", size=3)
    table.deck.discards = shoe("8", size=20)
    table.play_round()
    assert len(table.deck) == 51  # full deck minus the burned card
    assert table.count == 0


def test_refills_do_not_change_later_shoes():
    used, untouched = Shoe(1, seed=5), Shoe(1, seed=5)
    for _ in range(40):
        used.deal()
    used.start_round()
    for _ in range(20):
        used.deal()
    assert used.refilled
    used.create_deck()
    untouched.create_deck()
    assert [c.value for c in used.deck] == [c.value for c in untouched.deck]


def test_infinite_deck_deals_normal_odds():
    deck = InfiniteShoe(seed=1)
    dealt = values(deck.deal() for _ in range(130_000))
    assert abs(dealt[10] - 40_000) < 1_000  # 4 ranks out of 13
    for value in (2, 3, 4, 5, 6, 7, 8, 9, 11):
        assert abs(dealt[value] - 10_000) < 500


def test_infinite_deck_true_count_is_always_zero():
    counts = []

    def bet(min_bet, true_count, **_):
        counts.append(true_count)
        return min_bet

    def play(hand, true_count, **_):
        counts.append(true_count)
        return "HIT" if hand.total < 17 else "STAND"

    table = Table(
        [TablePlayer(10**9, strategy_func=play, wager_func=bet) for _ in range(7)],
        num_decks=0,
        seed=1,
    )
    for _ in range(500):
        table.play_round()
    assert set(counts) == {0}
