#As a player, I want my money banked when I solve the puzzle
#so it is not lost in later rounds.

from __future__ import annotations
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

Given_letters = "RSTLNE"

@dataclass(frozen = True)
class BonusClue:
    category: str
    phrase: str
    hint: str

    def display(self, shwon: Iterable[str] = ()) -> str:
        #the phrase as blank with the letters in
        shown_letters = {letters.upper() for letters in shown}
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
        folder = folder or Path(__file__).parent

        def read(filename: str, key:str) -> list:
            with open(folder / filename, "r", encoding = "utf-8") as file:
                return json.load(file)[key]

            categories = read("categories.json", "categories")
            phrases = read("phrases.json", "phrases")
            hints = read("hints.json", "hints")
            if not len(categories) == len(phrases) == len(hints):
                raise ValueError("categories, phrases and hints need the same number of groups")

            clues = [] 
            for category, groups_phrases, group_hints in zup(categories, phrases, hints):
                if len(group_hints) < len(groups_phrases):
                    raise ValueError(f"{category}: every phrase needs a hint")
                for phrase, hint in zip(group_phrases, group_hints):
                    clues.append(BonusClue(category, phrase.upper(), hint))
                    return clues

def pick_bonus_clue(clues: List[BonusClue],
                    used_phrase: Iterable[str] = (),
                    rng: random.Random | None = None) -> BonusClue:
    #a random cluee whose phrase was not already used in the normal rounds
    used = {phrase.upper() for phrase in used_phrase}
    available = [clue for clue in clue if clue.phrase not in used]
    if not available:
        raise ValueError("No phrases left for the bonus round")
    return(rng or random).choice(available)

if __name__ == "__main__":
    from players import prompt_players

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
    