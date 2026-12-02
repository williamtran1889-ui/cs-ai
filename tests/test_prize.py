"""Story #17: the bonus round prize is picked at random (wheel_of_fortune/prize.py)."""

import random
import unittest

from wheel_of_fortune.prize import Bonus_Prizes, pick_bonus_prize


class PickBonusPrizeTest(unittest.TestCase):
    def test_prize_is_one_of_the_listed_prizes(self):
        for seed in range(20):
            self.assertIn(pick_bonus_prize(random.Random(seed)), Bonus_Prizes)

    def test_every_prize_can_come_up(self):
        picked = {pick_bonus_prize(random.Random(seed)) for seed in range(100)}
        self.assertEqual(picked, set(Bonus_Prizes))

    def test_same_seed_gives_the_same_prize(self):
        self.assertEqual(pick_bonus_prize(random.Random(7)), pick_bonus_prize(random.Random(7)))

    def test_the_web_game_can_pass_its_own_cash_prizes(self):
        cash = (1000, 25000, 100000)
        for seed in range(20):
            self.assertIn(pick_bonus_prize(random.Random(seed), prizes=cash), cash)


if __name__ == "__main__":
    unittest.main()
