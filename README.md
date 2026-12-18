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
- 4 agents x 3 betting rules = 180 combinations, 400 sessions each (72,000 sessions)
- Each session starts at $10,000 and plays up to 5,000 rounds, ending early if the bankroll falls below the $25 minimum
- Session k of a setup uses the same shoe seed for every agent and betting rule

Metrics: return per dollar bet (95% CI), share of sessions that finish ahead or go broke, median profit, win/push/loss rate, Martingale busts per 1,000 rounds.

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

Run every command from the repository root, with the virtual environment active. The scripts use 10 worker processes; change `PROCESSES` at the top of a script to match your machine.

1. **Check the simulator** against the published house edge (Wizard of Odds: 0.42622% for these rules at 6 decks). The paper's run gave 0.426% +/- 0.036%.
   ```bash
   python experiments/validate_house_edge.py            # 40,000,000 rounds, 6 decks
   ```
2. **Train the 15 Monte Carlo learners** (50,000,000 hands each, about 10-18 minutes per setup on 10 processes). Writes `results/policies/*.npz` (gitignored) and `results/training_log.csv`.
   ```bash
   python experiments/train_learners.py
   ```
3. **Sanity-check the learners**: agreement with the basic strategy chart on an infinite deck (98.3% in the paper), learned moves for the Illustrious 18 hands, and flat-bet house edge.
   ```bash
   python experiments/check_policies.py
   ```
4. **Run the main experiment**: 4 agents x 3 betting rules x 15 setups x 400 sessions. Writes one row per session to `results/raw/sessions.csv` (gitignored).
   ```bash
   python experiments/run_experiments.py                # optional: [sessions] [rounds]
   ```
5. **Summarize** into `results/summary.csv` (committed), one row per decks/players/agent/betting rule.
   ```bash
   python experiments/summarize_results.py
   ```
6. **Draw the figures** into `figures/` from `results/summary.csv`.
   ```bash
   python experiments/make_figures.py
   ```
7. **Build the paper** (needs a LaTeX install with `latexmk`).
   ```bash
   cd paper && latexmk -pdf main.tex
   ```

Steps 1-5 use fixed seeds, so rerunning them with the default settings gives the same numbers. (`validate_house_edge.py` gives each process its own seed, so changing `PROCESSES` there changes its result slightly.) Steps 6 and 7 only need `results/summary.csv`, which is in the repository, so the figures and paper can be rebuilt without rerunning the experiments.

`experiments/benchmark.py` times the simulator and is not needed for the results.
