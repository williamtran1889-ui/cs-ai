import math
import os
import random
import secrets
import sys
from pathlib import Path
from string import ascii_uppercase

from flask import Flask, redirect, render_template, request, session, url_for

ROOT = Path(__file__).resolve().parent
# The game logic lives in the wheel_of_fortune package one folder up. Putting the
# repo root on the path lets `python app.py` work from inside this folder too.
if str(ROOT.parent) not in sys.path:
    sys.path.insert(0, str(ROOT.parent))

from wheel_of_fortune import (  # noqa: E402
    BOARD_ROWS,
    MAX_PLAYERS,
    MIN_PLAYERS,
    WedgeType,
    Wheel,
    arrange_words,
    clean_names,
    create_wheel,
    next_turn,
    play_order,
)
from wheel_of_fortune.banking import Bank  # noqa: E402
from wheel_of_fortune.puzzles import load_puzzles  # noqa: E402
from wheel_of_fortune.clue import load_clues, pick_bonus_clue  # noqa: E402
from wheel_of_fortune.prize import pick_bonus_prize  # noqa: E402

app = Flask(__name__)
# Set WOF_SECRET_KEY to keep sessions valid across restarts; otherwise each run gets a fresh key.
app.secret_key = os.environ.get("WOF_SECRET_KEY") or secrets.token_hex(32)

VOWEL_COST = 250
REGULAR_ROUNDS = 4
BONUS_LETTERS = "RSTLNE"
BONUS_CONSONANTS = [letter for letter in ascii_uppercase if letter not in "AEIOU" + BONUS_LETTERS]
BONUS_VOWELS = "AIOU"
BONUS_PRIZES = (
    1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000,
    12000, 15000, 18000, 20000, 25000, 30000, 35000, 40000,
    45000, 50000, 60000, 70000, 85000, 100000,
)


WEDGE_COLORS = ("#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa", "#ec407a", "#00acc1")


def wheel_graphic(wheel):
    """Shapes for drawing the wheel as SVG, centred on (0, 0) with radius 100.

    The pointer is at the top. Wedge ``i`` is drawn anticlockwise from the top, so
    turning the picture clockwise by ``wheel.angle`` puts the wedge the game
    landed on under the pointer.
    """
    size = wheel.degrees_per_wedge

    def point(degrees):
        radians = math.radians(degrees)
        return f"{100 * math.sin(radians):.3f},{-100 * math.cos(radians):.3f}"

    shapes = []
    for i, wedge in enumerate(wheel.wedges):
        start, end = -(i + 1) * size, -i * size
        fill, ink = WEDGE_COLORS[i % len(WEDGE_COLORS)], "#111"
        if wedge.kind is WedgeType.BANKRUPT:
            fill, ink = "#000", "#fff"
        elif wedge.kind is WedgeType.LOSE_A_TURN:
            fill = "#fff"
        shapes.append({
            "path": f"M0,0 L{point(start)} A100,100 0 0 1 {point(end)} Z",
            "label": wedge.label,
            "fill": fill,
            "ink": ink,
            "text_angle": (start + end) / 2 - 90,
        })
    return shapes


def current_player():
    return session["players"][session["turn"]]


def start_round(round_number):
    """New puzzle and a new wheel for the round. The starting player rotates each round."""
    # Never repeat a puzzle within a game (story #2), unless every puzzle has been played.
    used = session.get("used_answers", [])
    puzzles = load_puzzles()
    session["game"] = random.choice([puzzle for puzzle in puzzles if puzzle["answer"] not in used] or puzzles)
    session["used_answers"] = used + [session["game"]["answer"]]
    session["round_number"] = round_number
    session["wheel"] = create_wheel(round_number).to_dict()
    session["turn"] = (round_number - 1) % len(session["players"])
    session["guessed_letters"] = []
    session["winner"] = None
    session["current_spin"] = None
    session["can_guess"] = False
    session.pop("last_spin", None)


def pass_turn():
    """Hand play to the next player, dropping any unused spin. Returns their name."""
    session["turn"] = next_turn(session["turn"], len(session["players"]))
    session["current_spin"] = None
    session["can_guess"] = False
    return current_player()


def load_bank():
    """The players' money as a Bank (banking.py, story #12), keyed by seat number.

    session["money"] is each player's round money (at risk) and session["banked"]
    is the money they have banked by solving puzzles.
    """
    seats = range(len(session["players"]))
    bank = Bank(seats)
    bank.round_money.update(zip(seats, session["money"]))
    bank.banked.update(zip(seats, session["banked"]))
    return bank


def save_bank(bank):
    seats = range(len(session["players"]))
    session["money"] = [bank.round_money[seat] for seat in seats]
    session["banked"] = [bank.banked[seat] for seat in seats]


def add_money(amount):
    bank = load_bank()
    bank.earn(session["turn"], amount)
    save_bank(bank)


def round_active():
    return bool(session.get("game")) and session.get("winner") is None and not session.get("bonus_round")


def game_winner():
    """The player with the most banked money; a tie goes to the player earlier in turn order."""
    return load_bank().leader()


def start_bonus_round():
    # clue.py picks a bonus puzzle that was not played in the regular rounds;
    # skip any that R, S, T, L, N and E would give away completely.
    used = session.get("used_answers", []) + [session["game"]["answer"]]
    clues = [clue for clue in load_clues() if set(clue.phrase) - set(BONUS_LETTERS + " ")]
    clue = pick_bonus_clue(clues, used_phrases=used)
    session["game"] = {"category": clue.category, "answer": clue.phrase, "hint": clue.hint}
    session["turn"] = game_winner()
    session["bonus_round"] = True
    session["bonus_prize"] = pick_bonus_prize(prizes=BONUS_PRIZES)
    session["guessed_letters"] = list(BONUS_LETTERS)
    session["message"] = f"{current_player()}, choose three consonants and one vowel."


def win_round():
    """The current player wins the round and banks their round money. Returns the amount banked."""
    bank = load_bank()
    banked = bank.solve(session["turn"])
    save_bank(bank)
    session["winner"] = session["turn"]
    session["current_spin"] = None
    session["can_guess"] = False
    return banked


def puzzle_complete():
    letters = {c for c in session["game"]["answer"] if c.isalpha()}
    return letters.issubset(session.get("guessed_letters", []))


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "start":
            try:
                names = clean_names(request.form.getlist("player"))
            except ValueError as error:
                session["message"] = str(error)
                return redirect(url_for("index"))

            session["players"] = play_order(names)
            session["money"] = [0] * len(names)
            session["banked"] = [0] * len(names)
            session["used_answers"] = []
            session.pop("bonus_round", None)
            session.pop("bonus_solved", None)
            session.pop("bonus_guesses", None)
            session.pop("bonus_prize", None)
            start_round(1)
            session["message"] = f"Puzzle selected. {current_player()}, spin the wheel to begin!"
            return redirect(url_for("index"))

        if action == "spin" and round_active():
            if session.get("can_guess"):
                session["message"] = "You already spun. Guess a consonant before spinning again."
                return redirect(url_for("index"))

            # Spin the wheel built for this round, not a fresh one, and remember where it stopped.
            wheel = Wheel.from_dict(session["wheel"])
            result = wheel.spin()
            session["wheel"] = wheel.to_dict()
            # Lets the next page animate this spin, once.
            session["last_spin"] = {"start": result.start_angle, "rotation": result.rotation}

            message = result.message()

            if result.wedge.kind == WedgeType.BANKRUPT:
                bank = load_bank()
                bank.bankrupt(session["turn"])  # round money only; banked money is safe
                save_bank(bank)
                session["message"] = f"{message} {pass_turn()}, you're up."
            elif result.wedge.kind == WedgeType.LOSE_A_TURN:
                session["message"] = f"{message} {pass_turn()}, you're up."
            else:
                session["current_spin"] = result.value
                session["can_guess"] = True
                session["message"] = message

            return redirect(url_for("index"))

        if action == "guess" and round_active():
            letter = request.form.get("letter", "").strip().upper()
            spin_val = session.get("current_spin")

            if not spin_val or not session.get("can_guess"):
                session["message"] = "Please spin the wheel before guessing a consonant!"
            elif len(letter) != 1 or not letter.isalpha():
                session["message"] = "Enter one letter."
            elif letter in "AEIOU":
                session["message"] = "Please guess a consonant, not a vowel. Use 'Buy Vowel' for vowels."
            elif letter in session.get("guessed_letters", []):
                session["message"] = f"You already guessed {letter}."
            else:
                session["guessed_letters"] = session.get("guessed_letters", []) + [letter]

                answer = session["game"]["answer"]
                count = answer.count(letter)

                if count:
                    earned = count * spin_val
                    add_money(earned)
                    session["current_spin"] = None
                    session["can_guess"] = False
                    session["message"] = f"Correct! {letter} appears {count} time(s). You earned ${earned:,}."
                    if puzzle_complete():
                        banked = win_round()
                        session["message"] += (
                            f" {current_player()} revealed the last letter and wins the round!"
                            f" {current_player()} banks ${banked:,}."
                        )
                else:
                    session["message"] = f"There is no {letter} in the phrase. {pass_turn()}, you're up."

            return redirect(url_for("index"))

        if action == "buy_vowel" and round_active():
            letter = request.form.get("vowel", "").strip().upper()
            money = session["money"][session["turn"]]

            if money < VOWEL_COST:
                session["message"] = f"You need at least ${VOWEL_COST} to buy a vowel."
            elif letter not in "AEIOU" or len(letter) != 1:
                session["message"] = "Please enter a valid vowel (A, E, I, O, U)."
            elif letter in session.get("guessed_letters", []):
                session["message"] = f"The vowel '{letter}' has already been guessed."
            else:
                bank = load_bank()
                bank.spend(session["turn"], VOWEL_COST)
                save_bank(bank)
                session["guessed_letters"] = session.get("guessed_letters", []) + [letter]

                count = session["game"]["answer"].count(letter)

                if count:
                    session["message"] = f"Purchased '{letter}'! Revealed {count} occurrence(s)."
                    if puzzle_complete():
                        banked = win_round()
                        session["message"] += (
                            f" {current_player()} revealed the last letter and wins the round!"
                            f" {current_player()} banks ${banked:,}."
                        )
                else:
                    session["message"] = f"No '{letter}'s found in the puzzle. {pass_turn()}, you're up."

            return redirect(url_for("index"))

        if action == "solve" and round_active():
            solution = request.form.get("solution", "").strip().upper()
            answer = session["game"]["answer"]

            if not solution:
                session["message"] = "Type your solution first."
            elif solution == answer:
                banked = win_round()
                session["message"] = f"🎉 CORRECT! {current_player()} solved the puzzle and banks ${banked:,}!"
            else:
                session["message"] = f"'{solution}' is incorrect! {pass_turn()}, you're up."

            return redirect(url_for("index"))

        bonus_active = session.get("bonus_round") and "bonus_solved" not in session
        if action == "bonus_guess" and bonus_active and "bonus_guesses" not in session:
            consonants = [letter.strip().upper() for letter in request.form.getlist("consonant")]
            vowel = request.form.get("vowel", "").strip().upper()
            if (
                len(consonants) != 3
                or len(set(consonants)) != 3
                or any(letter not in BONUS_CONSONANTS for letter in consonants)
                or len(vowel) != 1
                or vowel not in BONUS_VOWELS
            ):
                session["message"] = "Choose three different consonants and one vowel from the available letters."
            else:
                session["bonus_guesses"] = consonants + [vowel]
                session["message"] = f"{current_player()}, solve the bonus puzzle!"
            return redirect(url_for("index"))

        if action == "solve" and bonus_active and "bonus_guesses" in session:
            solution = " ".join(request.form.get("solution", "").upper().split())
            if not solution:
                session["message"] = "Type your solution first."
            else:
                session["bonus_solved"] = solution == session["game"]["answer"]
                if session["bonus_solved"]:
                    if "bonus_prize" not in session:
                        session["bonus_prize"] = pick_bonus_prize(prizes=BONUS_PRIZES)
                    prize = session["bonus_prize"]
                    bank = load_bank()
                    bank.award(session["turn"], prize)
                    save_bank(bank)
                    session["message"] = f"{current_player()} solved the bonus puzzle and won ${prize:,}!"
                else:
                    session["message"] = f"The bonus puzzle answer was {session['game']['answer']}."
            return redirect(url_for("index"))

        if (
            action == "next_round"
            and session.get("game")
            and session.get("winner") is not None
            and not session.get("bonus_round")
        ):
            if session["round_number"] >= REGULAR_ROUNDS:
                start_bonus_round()
            else:
                start_round(session["round_number"] + 1)
                session["message"] = f"Round {session['round_number']}. {current_player()}, spin the wheel to begin!"
            return redirect(url_for("index"))

    game = session.get("game")
    board_letters = arrange_words(game["answer"], BOARD_ROWS) if game else []
    players = session.get("players", [])
    winner = session.get("winner")
    bonus_round = session.get("bonus_round", False)
    bonus_guesses = session.get("bonus_guesses", [])
    round_number = session.get("round_number", 1)
    game_winner_name = players[game_winner()] if winner is not None and round_number >= REGULAR_ROUNDS else None
    scoreboard = [
        {"name": name, "money": money, "banked": banked, "current": game is not None and i == session.get("turn")}
        for i, (name, money, banked) in enumerate(zip(players, session.get("money", []), session.get("banked", [])))
    ]

    wheel = Wheel.from_dict(session["wheel"]) if game and not bonus_round else None
    last_spin = session.pop("last_spin", None)

    return render_template(
        "index.html",
        wheel=wheel_graphic(wheel) if wheel else [],
        wheel_angle=wheel.angle if wheel else 0,
        last_spin=last_spin,
        game=game,
        board_rows=BOARD_ROWS,
        board_letters=board_letters,
        guessed_letters=session.get("guessed_letters", []) + bonus_guesses,
        scoreboard=scoreboard,
        player_names=players,
        min_players=MIN_PLAYERS,
        max_players=MAX_PLAYERS,
        round_number=round_number,
        bonus_round=bonus_round,
        bonus_consonants=BONUS_CONSONANTS,
        bonus_vowels=BONUS_VOWELS,
        bonus_results=[(letter, game["answer"].count(letter)) for letter in bonus_guesses],
        game_winner_name=game_winner_name,
        current_spin=session.get("current_spin"),
        can_guess=session.get("can_guess", False),
        message=session.get("message", ""),
        solved="bonus_solved" in session if bonus_round else winner is not None,
        winner_name=players[winner] if winner is not None else None,
        vowel_cost=VOWEL_COST,
    )


@app.route("/reset")
def reset():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
