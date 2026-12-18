"""Playing agents. Each one is a py21 `strategy_func`: given a hand and the
dealer's up-card, it returns HIT, STAND, DOUBLE or SPLIT.
"""
import random
from math import inf

from blackjack.strategy import PAIRS, basic_action


class RandomAgent:
    """Picks uniformly among the moves allowed for the hand.

    It has its own random generator, so its choices never disturb the shoe's
    shuffles (agents with the same seed still face the same cards).
    """

    def __init__(self, seed=None):
        self.random = random.Random(seed)

    def __call__(self, hand, **_):
        return self.random.choice(hand.valid_actions)


# Illustrious 18 without insurance, for a dealer who stands on soft 17.
# (hand, dealer up-card) -> (move, "at or above" / "at or below", true count).
# Hands are hard totals, except "10,10" (a pair of tens). Ace = 11.
# Checked against the Wizard of Odds Hi-Lo page (Illustrious 18 table, from
# Schlesinger, Blackjack Attack, 2004, p. 62): all 17 non-insurance plays match.
ILLUSTRIOUS_17 = {
    (16, 10): ("STAND", ">=", 0),
    (15, 10): ("STAND", ">=", 4),
    ("10,10", 5): ("SPLIT", ">=", 5),
    ("10,10", 6): ("SPLIT", ">=", 4),
    (10, 10): ("DOUBLE", ">=", 4),
    (12, 3): ("STAND", ">=", 2),
    (12, 2): ("STAND", ">=", 3),
    (11, 11): ("DOUBLE", ">=", 1),
    (9, 2): ("DOUBLE", ">=", 1),
    (10, 11): ("DOUBLE", ">=", 4),
    (9, 7): ("DOUBLE", ">=", 3),
    (16, 9): ("STAND", ">=", 5),
    (13, 2): ("HIT", "<=", -2),
    (12, 4): ("HIT", "<=", -1),
    (12, 5): ("HIT", "<=", -3),
    (12, 6): ("HIT", "<=", -2),
    (13, 3): ("HIT", "<=", -3),
}


def _triggered(key, true_count):
    """The deviation's move if the count calls for it, else None."""
    if key not in ILLUSTRIOUS_17:
        return None
    move, direction, index = ILLUSTRIOUS_17[key]
    hit = true_count >= index if direction == ">=" else true_count <= index
    return move if hit else None


def hi_lo_action(hand, dealer_up, true_count=0, decks_left=0, **_):
    """Basic strategy, changed by the true count where Illustrious 18 says so.

    `true_count` is the current Hi-Lo true count, rounded down. On an infinite
    deck the count says nothing, so this is plain basic strategy there.
    """
    if decks_left == inf:
        return basic_action(hand, dealer_up)
    allowed = hand.valid_actions

    if "SPLIT" in allowed and hand.cards[0].value == 10:
        if _triggered(("10,10", dealer_up), true_count) == "SPLIT":
            return "SPLIT"
    if "SPLIT" in allowed and PAIRS[(hand.cards[0].value, dealer_up)] == "Y":
        return "SPLIT"

    if not hand.soft:
        move = _triggered((hand.total, dealer_up), true_count)
        if move == "DOUBLE":
            # Every doubling change is on 9, 10 or 11: hit if doubling is not allowed.
            return "DOUBLE" if "DOUBLE" in allowed else "HIT"
        if move:
            return move
    return basic_action(hand, dealer_up)
