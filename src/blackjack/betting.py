"""Betting rules. Each one is a py21 `wager_func`: called before every round
with the player and, from TablePlayer, the true count before the deal.

py21 skips a player whose bankroll is below the minimum bet, so every rule may
assume at least one unit is affordable.
"""
from blackjack.table import RULES

UNIT = RULES["min_bet"]   # $25
CAP = RULES["max_bet"]    # $1,000


def flat(player, **_):
    """Always one unit."""
    return UNIT


def hi_lo_units(true_count):
    """Units to bet at a true count: <=1 -> 1, 2 -> 2, 3 -> 4, 4 -> 6, >=5 -> 8."""
    if true_count <= 1:
        return 1
    return {2: 2, 3: 4, 4: 6}.get(true_count, 8)


def hi_lo_spread(player, true_count=0, **_):
    """Bet more when the count before the deal favours the player."""
    return min(hi_lo_units(true_count) * UNIT, player.bankroll)


class Martingale:
    """Double after a losing round, back to one unit after a winning round,
    same bet after a push.

    A round is judged by its net result, so a split that wins one hand and
    loses the other is a push. If the doubled bet would pass the table cap or
    the bankroll, the bet goes back to one unit and the streak counts as a
    Martingale bust (`self.busts`).

    Use one instance per player: it remembers that player's last bet.
    """

    def __init__(self):
        self.busts = 0
        self._last_bet = None
        self._bankroll_before = None

    def __call__(self, player, **_):
        bet = UNIT
        if self._last_bet is not None:
            profit = player.bankroll - self._bankroll_before
            if profit < 0:
                bet = 2 * self._last_bet
            elif profit == 0:
                bet = self._last_bet
            if bet > CAP or bet > player.bankroll:
                bet = UNIT
                self.busts += 1
        self._last_bet = bet
        self._bankroll_before = player.bankroll
        return bet
