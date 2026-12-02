# Wheel of Fortune Project

[![Tests](https://github.com/williamtran1889-ui/cs-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/williamtran1889-ui/cs-ai/actions/workflows/tests.yml)

A Wheel of Fortune game built by the Athletes group. Sprint 1 pieces from three people now share one package and one set of puzzle data.

## How it fits together

```
wheel_of_fortune/            shared game code (Python 3.8+, standard library only)
  wheel.py                   create + spin the wheel                        (stories #3, #5)
  players.py                 2-5 players, random order, turn rotation       (story #4)
  toss_up.py                 letter-by-letter toss-up in the terminal       (story #14)
  puzzles.py                 loads + validates the puzzle data, board layout
  banking.py                 round money vs banked money                    (story #12)
  clue.py                    picks a bonus puzzle nobody has played yet     (stories #18, #19)
  prize.py                   picks the bonus prize at random                (story #17)
  data/                      categories.json, phrases.json, hints.json - the only copy
stories_rz/                  Flask web game: puzzle board, guess, vowels, solve, rounds, bonus round
tests/                       unittest suite for all of the above
```

The web game (`stories_rz/app.py`) is where the pieces meet:

- **puzzles.py** picks the puzzle and lays it out on the 52-tile board.
- **players.py** orders the players and passes the turn.
- **wheel.py** builds one wheel per round (values climb each round) and every spin uses that wheel. A cash spin sets what each consonant is worth; BANKRUPT and LOSE A TURN pass the turn.
- **banking.py** keeps each player's round money and banked money. Solving banks the solver's round money; BANKRUPT only takes round money; the player with the most banked money wins.
- **clue.py** picks the bonus puzzle from the ones not played yet, and **prize.py** draws the bonus prize, which goes into the winner's bank.
- **toss_up.py** reads the same phrases through `puzzles.py`.

## Run it

```bash
# Web game (needs Flask)
pip install -r stories_rz/requirements.txt
python stories_rz/app.py                # then open http://127.0.0.1:5000

# Terminal pieces (no extra installs)
python -m wheel_of_fortune              # try the wheel: Enter = spin, n = next round, q = quit
python -m wheel_of_fortune.toss_up      # players + turn order, then a toss-up (Ctrl+C to buzz in)
python -m wheel_of_fortune.banking      # banking over a few made-up rounds
python -m wheel_of_fortune.clue         # a bonus puzzle in the terminal
python -m wheel_of_fortune.prize        # draw a bonus prize
```

## Test it

```bash
python -m unittest discover -v          # from the repo root
```

The web tests need Flask and are skipped when it is not installed.

GitHub Actions also runs every test on Python 3.10 and 3.12 for each push and pull request ([.github/workflows/tests.yml](.github/workflows/tests.yml)). The badge at the top shows whether the latest run on `main` passed.

## Not built yet

- The toss-up only runs in the terminal; the web game does not offer it yet.
- Visual wheel (story #6): the web game draws and spins the wheel; the terminal pieces do not.results already carry `start_angle` / `end_angle` for it.
- The web game keeps its state in the browser session, so it is one game per browser.
