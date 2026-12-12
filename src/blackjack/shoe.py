"""The two sources of cards: a real shoe, and an infinite deck."""
import random
from math import floor, inf

from py21.card import Card
from py21.deck import Deck


class Shoe(Deck):
    """py21's deck, plus a record of where every dealt card is.

    A card is always in one of three places: `deck` (not dealt yet),
    `on_table` (dealt this round) or `discards` (dealt in earlier rounds).
    """

    def __init__(self, decks, seed=None, on_refill=None):
        # py21 shares one generator between all decks; each shoe needs its own.
        self.random = random.Random(seed)
        # Refills use a second generator, so they never change which full
        # shoes come later. Agents with the same seed keep facing the same ones.
        self._refill_random = random.Random(self.random.random())
        self._on_refill = on_refill
        super().__init__(decks)

    @property
    def decks_left(self):
        """Decks still in the shoe to the nearest half, as a person would guess."""
        return max(0.5, floor(len(self.deck) / 26 + 0.5) / 2)

    def create_deck(self):
        """Start a full, freshly shuffled shoe."""
        self.on_table = []
        self.discards = []
        self.refilled = False
        super().create_deck()

    def start_round(self):
        """Move the cards from the previous round to the discards."""
        self.discards += self.on_table
        self.on_table = []

    def deal(self):
        if not self.deck:
            self._refill()
        card = super().deal()
        self.on_table.append(card)
        return card

    def check_status(self, shuffle_freq):
        """After a round: reshuffle at the cut card or if the shoe ran out."""
        if self.refilled:
            self.create_deck()
            return True
        return super().check_status(shuffle_freq)

    def _refill(self):
        """Shuffle the discards back in. Cards on the table stay there."""
        self.deck = self.discards
        self.discards = []
        self._refill_random.shuffle(self.deck)
        self.refilled = True
        if self._on_refill:
            self._on_refill()


class InfiniteShoe:
    """Every card is drawn with the same odds, whatever was dealt before."""

    decks_left = inf
    hands_played = 0  # py21 updates this every round

    def __init__(self, seed=None):
        self.random = random.Random(seed)
        # One card of each rank is enough, because suits do not matter.
        self._cards = [Card(rank, "S") for rank in sorted(Card.RANKS)]

    def start_round(self):
        pass

    def deal(self):
        return self.random.choice(self._cards)

    def check_status(self, shuffle_freq):
        return False  # never needs a reshuffle
