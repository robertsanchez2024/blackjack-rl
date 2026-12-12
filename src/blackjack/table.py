"""Blackjack table used by every experiment.

Built on top of py21 (https://github.com/andersonfrailey/blackjack, BSD-3).
py21 deals the cards and plays the hands; this module sets the house rules and
corrects the places where py21 does not follow them.
"""
from math import floor

from py21.game import Game
from py21.player import Player

from blackjack.shoe import Shoe

RULES = {
    "soft_stand": True,            # dealer stands on soft 17
    "blackjack_payout": 1.5,       # a natural pays 3:2
    "double_after_split": True,
    "max_split_hands": 3,          # 3 splits, so at most 4 hands
    "hit_split_aces": False,       # split aces receive one card each
    "insurance_allowed": False,
    "surrender_allowed": False,
    "shuffle_freq": 0.25,          # reshuffle when 25% of the shoe remains
    "min_bet": 25,
    "max_bet": 1000,
}


def hand_result(hand, dealer):
    """Return "win", "loss" or "push" for a finished player hand.

    `blackjack` means a natural: a two-card 21 that did not come from a split.
    """
    # A busted player loses even if the dealer busts later.
    if hand.bust:
        return "loss"
    # A natural beats every hand except another natural.
    if hand.blackjack != dealer.blackjack:
        return "win" if hand.blackjack else "loss"
    if dealer.bust or hand.total > dealer.total:
        return "win"
    if hand.total < dealer.total:
        return "loss"
    return "push"


def hi_lo_value(card):
    """Hi-Lo value of a card: 2-6 is +1, 7-9 is 0, tens and aces are -1."""
    if card.value <= 6:
        return 1
    return 0 if card.value <= 9 else -1


def hi_lo_true_count(running_count, cards_left):
    """Running count per deck left, rounded down.

    Decks left are estimated to the nearest half deck, as a person would.
    """
    decks_left = max(0.5, floor(cards_left / 26 + 0.5) / 2)
    return floor(running_count / decks_left)


class TablePlayer(Player):
    """A py21 player who bets using only the count from before the deal."""

    true_count_before_deal = 0  # set by Table at the start of every round

    def wager(self, min_bet, max_bet, split_wager=None, **kwargs):
        # py21 passes a count that already includes cards from the new round.
        kwargs["true_count"] = self.true_count_before_deal
        return super().wager(min_bet, max_bet, split_wager, **kwargs)


class Table(Game):
    """A py21 game with this project's rules, settlement and true count."""

    def __init__(self, players, num_decks, seed=None):
        if not all(isinstance(player, TablePlayer) for player in players):
            raise TypeError("every player must be a TablePlayer")
        super().__init__(players, rules={**RULES, "num_decks": num_decks})
        self.deck = Shoe(num_decks, seed=seed, on_refill=self._recount)
        self._face_up = []  # cards visible on the table this round

    def play_round(self):
        """Save the count for betting, then let py21 deal and play the round."""
        self.deck.start_round()
        self._face_up = []
        before_deal = hi_lo_true_count(self.count, len(self.deck))
        for player in self.player_list:
            player.true_count_before_deal = before_deal
        return super().play_round()

    def _count(self, card):
        """Count a card that was just turned face up (replaces the py21 method).

        py21 leaves aces out of the count and fails when the shoe is empty.
        """
        self._face_up.append(card)
        self.count += hi_lo_value(card)
        self.true_count = hi_lo_true_count(self.count, len(self.deck))

    def _recount(self):
        """After a refill, only the face-up cards are known to be gone."""
        self.count = sum(hi_lo_value(card) for card in self._face_up)

    def _play_hand(self, hand, *args):
        """Play one hand, treating ace + ten after a split as an ordinary 21.

        py21 flags it as a natural, so the dealer stops drawing and the player
        wins automatically.
        """
        if hand.from_split:
            hand.blackjack = False
        super()._play_hand(hand, *args)

    def _compare(self, dealer, payout, blackjack_payout, split_bj_payout):
        """Settle every finished hand (replaces the py21 method).

        py21 compares totals only, so a natural ties a dealer who draws to 21.
        """
        for hand_id, hand in enumerate(self._completed_hands, start=1):
            hand_data = {
                **hand.summary_data(),
                "round_id": self.round_id,
                "hand_id": hand_id,
                "dealer_blackjack": int(dealer.blackjack),
                "dealer_up": dealer.card_one.value,
            }
            hand.player.settle_up(
                hand_data,
                dealer.total,
                hand_result(hand, dealer),
                payout,
                blackjack_payout,
                dealer.blackjack,
                split_bj_payout,
                self.game_params.surrender_pct,
            )
