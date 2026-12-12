# Learning Blackjack Across Decks and Tables

CSCI 4511W final project. Robert Sanchez Ortiz.

This project compares four blackjack-playing agents across different deck counts and table sizes:

| Agent | Play policy |
|---|---|
| Random | Uniform random legal action (baseline) |
| Basic strategy | Fixed lookup table (hard/soft/pair chart) |
| Hi-Lo counter | Basic strategy + Hi-Lo true count |
| Monte Carlo learner | Tabular on-policy MC control over (total, dealer up-card, usable ace, true-count bin, decks-remaining bin); learns hit/stand/double, splits from chart |

Each playing agent is crossed with three betting rules: flat, Martingale, and a Hi-Lo bet spread.

## Table rules

Dealer stands on soft 17, blackjack pays 3:2, double on any two cards, double after split, split up to 4 hands, split aces receive one card, no surrender, no insurance, reshuffle at 75% penetration.

## Experiment grid

- Decks: 1, 2, 6, 8, infinite
- Players at table: 1, 4, 7 (agent in seat 1; others play basic strategy)
- Side experiment: first vs. third base at 6 decks / 7 players

Metrics: expected value per 100 hands (95% CI), win/push/loss rate, and $10,000 bankroll sessions (P(profit), P(ruin)).

## Simulator

The simulator builds on [py21](https://github.com/andersonfrailey/blackjack) by Anderson Frailey (BSD-3). `src/blackjack/table.py` sets the house rules, and that file and `src/blackjack/shoe.py` correct problems found while validating it:

- A natural tied a dealer who drew to 21, instead of winning.
- Ace + ten after a split was treated as a natural, so the dealer did not draw.
- Bets were offered a true count that already included cards from the new round.
- The Hi-Lo count ignored aces.
- The game crashed when the shoe ran out mid-round. The discards are now shuffled and dealt.

The tests check every fix; for the first four they also reproduce the problem in unmodified py21.

## Repository layout

```
src/blackjack/   table (on top of py21), agents, betting rules
experiments/     scripts and configs that produce results
results/         summary CSVs (raw output is gitignored)
figures/         plots used in the paper
paper/           LaTeX source and compiled PDF
tests/           unit tests for the engine and agents
```

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate      # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt
pytest
```

## Reproducing results

_To be filled in as experiments are added._
