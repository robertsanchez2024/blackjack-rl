"""Playing agents. Each one is a py21 `strategy_func`: given a hand and the
dealer's up-card, it returns HIT, STAND, DOUBLE or SPLIT.
"""
import random


class RandomAgent:
    """Picks uniformly among the moves allowed for the hand.

    It has its own random generator, so its choices never disturb the shoe's
    shuffles (agents with the same seed still face the same cards).
    """

    def __init__(self, seed=None):
        self.random = random.Random(seed)

    def __call__(self, hand, **_):
        return self.random.choice(hand.valid_actions)
