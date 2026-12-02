#As the host, I want the bonus round clue to be chosen so that the winner
#has something to guess (story #18), with R, S, T, L, N and E given (story #19).

from __future__ import annotations
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

GIVEN_LETTERS = "RSTLNE"

@dataclass(frozen = True)
class BonusClue:
    category: str
    phrase: str
    hint: str

    def display(self, shown: Iterable[str] = ()) -> str:
        #the phrase as blank with the letters in
        shown_letters = {letter.upper() for letter in shown}
        parts = []
        for letter in self.phrase:
            if letter == " ":
                parts.append(" ")
            elif letter in shown_letters:
                parts.append(letter + " ")
            else:
                parts.append("_ ")
        return "".join(parts)

    def is_correct(self, answer: str) -> bool:
        return answer.strip().upper() == self.phrase

def load_clues(folder: Path | None = None) -> List[BonusClue]:
    #Every category/phrase/hint combination from the json files
    folder = folder or Path(__file__).parent / "data"

    def read(filename: str, key: str) -> list:
        with open(folder / filename, "r", encoding = "utf-8") as file:
            return json.load(file)[key]

    categories = read("categories.json", "categories")
    phrases = read("phrases.json", "phrases")
    hints = read("hints.json", "hints")
    if not len(categories) == len(phrases) == len(hints):
        raise ValueError("categories, phrases and hints need the same number of groups")

    clues = []
    for category, group_phrases, group_hints in zip(categories, phrases, hints):
        if len(group_hints) < len(group_phrases):
            raise ValueError(f"{category}: every phrase needs a hint")
        for phrase, hint in zip(group_phrases, group_hints):
            clues.append(BonusClue(category, phrase.strip().upper(), hint))
    return clues

def pick_bonus_clue(clues: List[BonusClue],
                    used_phrases: Iterable[str] = (),
                    rng: random.Random | None = None) -> BonusClue:
    #a random clue whose phrase was not already used in the normal rounds
    used = {phrase.upper() for phrase in used_phrases}
    available = [clue for clue in clues if clue.phrase not in used]
    if not available:
        raise ValueError("No phrases left for the bonus round")
    return (rng or random).choice(available)

if __name__ == "__main__":
    # Run from the repo root: python -m wheel_of_fortune.clue
    from .players import prompt_players

    names = prompt_players()
    bonus_player = random.choice(names)  # in the game: bank.leader()
    clue = pick_bonus_clue(load_clues(), used_phrases=[])  # pass the round phrases here

    print(f"{bonus_player} plays the bonus round.")
    print(f"Category: {clue.category}")
    print(f"Hint: {clue.hint}")
    print(clue.display(GIVEN_LETTERS))

    print("RSTLNE are given. Choose 3 more consonants and 1 vowel.")
    chosen = input("3 consonants: ") + input("1 vowel: ")
    print(clue.display(GIVEN_LETTERS + chosen))

    if clue.is_correct(input("Your final answer: ")):
        print(f"Correct! {bonus_player} wins!")
    else:
        print(f"Wrong! The phrase was: {clue.phrase}")
