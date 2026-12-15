"""Monte Carlo learner: learns when to hit, stand or double from its own hands.

State (7,560 cells): player total 4-21 x dealer up-card 2-A x usable ace
x true-count bin (7) x shoe-left bin (3). Splits follow the basic strategy
chart: one split makes two hands from one decision, and pair states are too
rare to learn well in the training budget.

Learning is every-visit Monte Carlo with incremental averages: after a hand
ends, every (state, move) it passed through moves its average toward the
hand's result in units of the starting bet (a won double is +2).

Exploration happens only on a hand's first decision; every later decision in
the hand is the best one known so far (exploring starts, as in Sutton and
Barto's blackjack example). Exploring on every decision undervalued hitting,
since the moves after a hit were often random: on an infinite deck it learned
to stand on hard 12-16 against 7-10 and lost 3.1% per bet against basic
strategy's 0.48%. Exploring only first moves: 95% chart agreement, 0.65%.
"""
import random

import numpy as np

from blackjack.strategy import PAIRS, basic_action
from blackjack.table import RULES, Table, TablePlayer

ACTIONS = ("HIT", "STAND", "DOUBLE")
TC_BINS = 7          # <=-3, -2, -1, 0, +1, +2, >=+3
SHOE_BINS = 3        # more than 2/3 of the shoe left, 1/3 to 2/3, under 1/3
NUM_STATES = 18 * 10 * 2 * TC_BINS * SHOE_BINS
BET = RULES["min_bet"]


def tc_bin(true_count):
    return min(max(true_count, -3), 3) + 3


def shoe_bin(shoe):
    """Bin by the share of the shoe still to be dealt. An infinite deck is
    always in the first bin (its count never changes anyway)."""
    if not hasattr(shoe, "decks"):
        return 0
    left = len(shoe.deck) / (52 * shoe.decks)
    return 0 if left > 2 / 3 else 1 if left > 1 / 3 else 2


def state_index(total, dealer_up, soft, true_count, shoe):
    """Flatten (total, up-card, usable ace, count bin, shoe bin) to 0..7559."""
    index = (total - 4) * 10 + (dealer_up - 2)
    index = index * 2 + int(soft)
    index = index * TC_BINS + tc_bin(true_count)
    return index * SHOE_BINS + shoe_bin(shoe)


class MCLearner:
    """A py21 strategy function that learns while it plays.

    Training: a hand's first decision is a random move with probability
    epsilon, which falls linearly from 1.0 to 0.05 over the first 80% of
    `train_hands`, then stays at 0.05. Later decisions are greedy.
    After `freeze()`: always the best learned move; a state where any allowed
    move was never tried falls back to basic strategy.
    """

    def __init__(self, train_hands=50_000_000, seed=None):
        self.q = np.zeros((NUM_STATES, len(ACTIONS)))
        self.n = np.zeros((NUM_STATES, len(ACTIONS)), dtype=np.int64)
        self.train_hands = train_hands
        self.hands_seen = 0
        self.frozen = False
        self.random = random.Random(seed)   # separate from the shoe's
        self.table = None                    # the table it plays at; set by train()

    @property
    def epsilon(self):
        progress = self.hands_seen / (0.8 * self.train_hands)
        return max(0.05, 1.0 - 0.95 * progress)

    def freeze(self):
        self.frozen = True

    def __call__(self, hand, dealer_up, true_count=0, **_):
        allowed = hand.valid_actions
        if "SPLIT" in allowed and PAIRS[(hand.cards[0].value, dealer_up)] == "Y":
            return "SPLIT"
        moves = [a for a in range(3) if ACTIONS[a] in allowed]
        state = state_index(hand.total, dealer_up, hand.soft, true_count, self.table.deck)

        if self.frozen:
            if any(self.n[state, a] == 0 for a in moves):
                return basic_action(hand, dealer_up)
            return ACTIONS[max(moves, key=lambda a: self.q[state, a])]

        first_decision = not hasattr(hand, "visits")
        if first_decision and self.random.random() < self.epsilon:
            move = self.random.choice(moves)
        else:
            move = max(moves, key=lambda a: self.q[state, a])
        # Remember the visit on the hand itself; it is scored when it settles.
        if first_decision:
            hand.visits = []
        hand.visits.append((state, move))
        return ACTIONS[move]

    def learn_from(self, hands):
        """Update averages from this round's settled hands that it played."""
        for hand in hands:
            self.hands_seen += 1   # every hand counts, splits included
            reward = hand.profit / BET
            for state, move in getattr(hand, "visits", ()):
                self.n[state, move] += 1
                self.q[state, move] += (reward - self.q[state, move]) / self.n[state, move]

    def coverage(self):
        """Share of states, and of (state, move) pairs, tried at least once."""
        return (self.n.sum(axis=1) > 0).mean(), (self.n > 0).mean()

    def save(self, path):
        np.savez_compressed(path, q=self.q, n=self.n, hands_seen=self.hands_seen)

    @classmethod
    def load(cls, path):
        data = np.load(path)
        learner = cls()
        learner.q, learner.n = data["q"], data["n"]
        learner.hands_seen = int(data["hands_seen"])
        learner.freeze()
        return learner


def train(num_decks, num_players, train_hands=50_000_000, seed=0):
    """Every seat plays for one shared learner, flat bet, until it has seen
    `train_hands` hands. Returns the frozen learner."""
    learner = MCLearner(train_hands, seed=seed)
    players = [TablePlayer(10**15, strategy_func=learner) for _ in range(num_players)]
    table = Table(players, num_decks=num_decks, seed=seed)
    learner.table = table
    while learner.hands_seen < train_hands:
        table.play_round()
        learner.learn_from(table.settled_hands)
    learner.freeze()
    return learner
