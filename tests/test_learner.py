"""Tests for the Monte Carlo learner and the per-hand results it learns from."""
from types import SimpleNamespace

import numpy as np
from helpers import shoe

from blackjack.learner import (
    ACTIONS, NUM_STATES, MCLearner, shoe_bin, state_index, tc_bin, train,
)
from blackjack.shoe import InfiniteShoe, Shoe
from blackjack.table import Table, TablePlayer
from test_strategy import make_hand

HIT, STAND, DOUBLE = range(3)


# --- state encoding ---------------------------------------------------------

def test_true_count_bins_clip_at_plus_and_minus_three():
    assert [tc_bin(tc) for tc in (-9, -3, -2, -1, 0, 1, 2, 3, 9)] == [0, 0, 1, 2, 3, 4, 5, 6, 6]


def test_shoe_bins_use_the_share_of_the_shoe_left():
    shoe6 = Shoe(6, seed=0)
    assert shoe_bin(shoe6) == 0
    shoe6.deck = shoe6.deck[:150]      # 150 / 312 is about 48% left
    assert shoe_bin(shoe6) == 1
    shoe6.deck = shoe6.deck[:90]       # about 29% left
    assert shoe_bin(shoe6) == 2
    assert shoe_bin(InfiniteShoe()) == 0


def test_every_state_has_its_own_index():
    deck = Shoe(1, seed=0)
    seen = {state_index(total, up, soft, tc, deck)
            for total in range(4, 22) for up in range(2, 12)
            for soft in (False, True) for tc in range(-3, 4)}
    # 18 totals x 10 up-cards x 2 x 7 count bins, all in shoe bin 0
    assert len(seen) == 18 * 10 * 2 * 7
    assert min(seen) >= 0 and max(seen) < NUM_STATES == 7_560


# --- choosing moves ---------------------------------------------------------

def learner_at(table_deck=None, **kwargs):
    learner = MCLearner(**kwargs)
    learner.table = SimpleNamespace(deck=table_deck or InfiniteShoe())
    return learner


def test_epsilon_falls_from_one_to_five_percent_over_80_percent():
    learner = learner_at(train_hands=1_000)
    for seen, eps in [(0, 1.0), (400, 0.525), (800, 0.05), (1_000, 0.05)]:
        learner.hands_seen = seen
        assert abs(learner.epsilon - eps) < 1e-9


def test_explores_only_on_the_first_decision():
    learner = learner_at(seed=0)            # epsilon is 1.0 at the start
    hand = make_hand(10, 4)
    state = state_index(14, 10, False, 0, learner.table.deck)
    learner.q[state] = [-0.5, -0.4, -0.9]   # stand looks best
    first = {learner(hand=make_hand(10, 4), dealer_up=10) for _ in range(200)}
    assert first == {"HIT", "STAND", "DOUBLE"}
    hand.visits = [(0, HIT)]                # pretend a decision was already made
    later = {learner(hand=hand, dealer_up=10) for _ in range(200)}
    assert later == {"STAND"}


def test_splits_follow_the_chart():
    learner = learner_at()
    assert learner(hand=make_hand(8, 8), dealer_up=10) == "SPLIT"


def test_frozen_learner_falls_back_to_basic_strategy_for_untried_moves():
    learner = learner_at()
    learner.freeze()
    state = state_index(11, 11, False, 0, learner.table.deck)
    assert learner(hand=make_hand(6, 5), dealer_up=11) == "HIT"     # chart
    learner.n[state] = [5, 5, 5]
    learner.q[state] = [0.1, -0.5, 0.3]
    assert learner(hand=make_hand(6, 5), dealer_up=11) == "DOUBLE"  # learned


# --- learning ---------------------------------------------------------------

def test_every_visit_running_average():
    learner = learner_at()
    hands = [SimpleNamespace(profit=p, visits=[(7, HIT), (9, STAND)])
             for p in (25, -25, -25, 50)]
    learner.learn_from(hands)
    assert learner.hands_seen == 4
    assert learner.n[7, HIT] == learner.n[9, STAND] == 4
    assert np.isclose(learner.q[7, HIT], (1 - 1 - 1 + 2) / 4)
    assert learner.n.sum() == 8


def test_hands_without_decisions_still_count_toward_the_budget():
    learner = learner_at()
    learner.learn_from([SimpleNamespace(profit=37.5)])   # a natural
    assert learner.hands_seen == 1 and learner.n.sum() == 0


def test_table_records_a_won_double_as_two_bets():
    # Player 6 5, dealer 10 7; the double draws a 10 for 21 against 17.
    player = TablePlayer(10_000, strategy_func=lambda **_: "DOUBLE")
    table = Table([player], num_decks=6)
    table.deck.deck = shoe("6 10 5 7 10")
    table.play_round()
    assert [hand.profit for hand in table.settled_hands] == [50]


def test_short_training_run_learns_and_freezes():
    learner = train(6, 4, train_hands=20_000, seed=3)
    assert learner.frozen and learner.hands_seen >= 20_000
    states, pairs = learner.coverage()
    assert 0 < pairs <= states <= 1
    # Standing on 20 against a 6 should already look better than hitting.
    s = state_index(20, 6, False, 0, learner.table.deck)
    if learner.n[s, HIT] and learner.n[s, STAND]:
        assert learner.q[s, STAND] > learner.q[s, HIT]
    assert ACTIONS == ("HIT", "STAND", "DOUBLE")
