"""Helpers for building rounds with known cards."""
from py21.card import Card

RANKS = {"J": 11, "Q": 12, "K": 13, "A": 14}


def shoe(cards, size=120):
    """Cards in dealing order, e.g. "A 10 5 K", padded with twos to `size`."""
    ranks = [int(RANKS.get(c, c)) for c in cards.split()]
    return [Card(rank, "S") for rank in ranks + [2] * (size - len(ranks))]


def stand(**_):
    return "STAND"
