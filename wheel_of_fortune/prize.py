#the prize for the bonus round is chosen randomly
#so that there is suspense

from __future__ import annotations
import random
from typing import Sequence, TypeVar

Prize = TypeVar("Prize")

Bonus_Prizes = (    "$25,000 cash",
    "A trip to Hawaii",
    "A new car",
    "$100,000 cash",
    "A home theater system",)

def pick_bonus_prize(rng: random.Random | None = None,
                     prizes: Sequence[Prize] = Bonus_Prizes,) -> Prize:
    return(rng or random).choice(prizes)
#a randomly chosen prize, keeps it hidden until final answer
#the web game passes its own list of cash prizes, so the prize can be added to the winner's total


if __name__ == "__main__":
    # Run from the repo root: python -m wheel_of_fortune.prize
    from .players import prompt_players

    names = prompt_players()
    bonus_player = random.choice(names)  # in the game: bank.leader()
    prize = pick_bonus_prize()

    print(f"{bonus_player} plays the bonus round.")
    print("The host has chosen a prize and sealed it in an envelope...")
    input("Press Enter to reveal the prize: ")
    print(f"{bonus_player} is playing for: {prize}")
