"""A shoe that can keep dealing when it runs out in the middle of a round."""
import random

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
