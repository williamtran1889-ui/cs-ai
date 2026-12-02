"""Stories #18 and #19: choosing the bonus round clue (wheel_of_fortune/clue.py)."""

import json
import random
import tempfile
import unittest
from pathlib import Path

from wheel_of_fortune.clue import GIVEN_LETTERS, BonusClue, load_clues, pick_bonus_clue
from wheel_of_fortune.puzzles import load_puzzles

CLUES = [
    BonusClue("SPORTS", "GOLD MEDAL", "Awarded for first place"),
    BonusClue("MUSIC", "LOVE SONG", "A song about romance"),
    BonusClue("PLACES", "CAPE TOWN", "A coastal city in South Africa"),
]


def write_data(folder, categories, phrases, hints):
    for filename, key, value in (
        ("categories.json", "categories", categories),
        ("phrases.json", "phrases", phrases),
        ("hints.json", "hints", hints),
    ):
        (folder / filename).write_text(json.dumps({key: value}), encoding="utf-8")


class LoadCluesTest(unittest.TestCase):
    def test_loads_every_phrase_from_the_shared_data(self):
        self.assertEqual(
            [(clue.category, clue.phrase, clue.hint) for clue in load_clues()],
            [(puzzle["category"], puzzle["answer"], puzzle["hint"]) for puzzle in load_puzzles()],
        )

    def test_reads_another_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            write_data(Path(folder), ["SPORTS"], [["gold medal"]], [["Awarded for first place"]])
            self.assertEqual(load_clues(Path(folder)), [CLUES[0]])

    def test_category_counts_must_match(self):
        with tempfile.TemporaryDirectory() as folder:
            write_data(Path(folder), ["SPORTS", "MUSIC"], [["GOLD MEDAL"]], [["a hint"]])
            with self.assertRaises(ValueError):
                load_clues(Path(folder))

    def test_every_phrase_needs_a_hint(self):
        with tempfile.TemporaryDirectory() as folder:
            write_data(Path(folder), ["SPORTS"], [["GOLD MEDAL", "WORLD CUP"]], [["a hint"]])
            with self.assertRaises(ValueError):
                load_clues(Path(folder))


class PickBonusClueTest(unittest.TestCase):
    def test_never_picks_a_phrase_already_played(self):
        for seed in range(30):
            clue = pick_bonus_clue(CLUES, used_phrases=["gold medal", "LOVE SONG"], rng=random.Random(seed))
            self.assertEqual(clue.phrase, "CAPE TOWN")

    def test_any_unused_clue_can_come_up(self):
        picked = {pick_bonus_clue(CLUES, rng=random.Random(seed)).phrase for seed in range(50)}
        self.assertEqual(picked, {clue.phrase for clue in CLUES})

    def test_no_clues_left_is_an_error(self):
        with self.assertRaises(ValueError):
            pick_bonus_clue(CLUES, used_phrases=[clue.phrase for clue in CLUES])


class BonusClueTest(unittest.TestCase):
    def test_display_shows_the_given_letters_and_blanks(self):
        self.assertEqual(CLUES[0].display(GIVEN_LETTERS), "_ _ L _  _ E _ _ L ")

    def test_display_accepts_lower_case_picks(self):
        self.assertEqual(CLUES[0].display("gm"), "G _ _ _  M _ _ _ _ ")

    def test_answers_ignore_case_and_surrounding_spaces(self):
        self.assertTrue(CLUES[0].is_correct("  gold medal "))
        self.assertFalse(CLUES[0].is_correct("gold medals"))


if __name__ == "__main__":
    unittest.main()
