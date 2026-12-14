"""Basic strategy for this project's table: 4-8 decks, dealer stands on soft 17,
double after split allowed, no surrender.

The charts live in charts/*.csv so they can be read (and printed in the paper)
as grids. py21 ships a chart for a dealer who hits soft 17; ours differs in
three cells: hard 11 vs A (hit), soft 19 vs 6 (stand), soft 18 vs 2 (stand).

Chart codes:
    H  hit                 S  stand
    Dh double, else hit    Ds double, else stand
    Y  split the pair      N  do not split (play the total instead)
"""
import csv
from pathlib import Path

CHART_DIR = Path(__file__).resolve().parent / "charts"


def _load(name):
    """Read a chart into {(row, dealer_up): code}. An ace is stored as 11."""
    chart = {}
    with open(CHART_DIR / f"{name}.csv", newline="") as f:
        reader = csv.reader(f)
        dealer_ups = [11 if up == "A" else int(up) for up in next(reader)[1:]]
        for row, *codes in reader:
            row = 11 if row == "A" else int(row)
            for up, code in zip(dealer_ups, codes):
                chart[(row, up)] = code
    return chart


HARD = _load("hard")
SOFT = _load("soft")
PAIRS = _load("pairs")


def basic_action(hand, dealer_up, **_):
    """Return HIT, STAND, DOUBLE or SPLIT for a py21 hand.

    `dealer_up` is the dealer's up-card value, 2-11 (ace = 11), as py21 passes
    it. Works as a py21 `strategy_func`; extra keyword arguments are ignored.
    """
    actions = hand.valid_actions
    # A pair is looked up by its card value, so 10-J-Q-K all count as tens.
    if "SPLIT" in actions and PAIRS[(hand.cards[0].value, dealer_up)] == "Y":
        return "SPLIT"

    chart = SOFT if hand.soft else HARD
    code = chart[(hand.total, dealer_up)]
    if code.startswith("D"):
        # Doubling is only allowed on two cards (py21 also checks DAS here).
        if "DOUBLE" in actions:
            return "DOUBLE"
        return "HIT" if code == "Dh" else "STAND"
    return "HIT" if code == "H" else "STAND"
