"""Story #12: money is banked when a player solves the puzzle (wheel_of_fortune/banking.py)."""

import unittest

from wheel_of_fortune.banking import Bank


class BankTest(unittest.TestCase):
    def setUp(self):
        self.bank = Bank(["Ada", "Grace", "Linus"])

    def test_everyone_starts_with_nothing(self):
        self.assertEqual(self.bank.round_money, {"Ada": 0, "Grace": 0, "Linus": 0})
        self.assertEqual(self.bank.banked, {"Ada": 0, "Grace": 0, "Linus": 0})

    def test_earning_and_buying_vowels_change_round_money_only(self):
        self.bank.earn("Ada", 900)
        self.bank.spend("Ada", 250)
        self.assertEqual(self.bank.round_money["Ada"], 650)
        self.assertEqual(self.bank.banked["Ada"], 0)

    def test_solving_banks_the_solvers_round_money_and_clears_the_round(self):
        self.bank.earn("Ada", 700)
        self.bank.earn("Grace", 400)
        self.assertEqual(self.bank.solve("Ada"), 700)
        self.assertEqual(self.bank.banked, {"Ada": 700, "Grace": 0, "Linus": 0})
        self.assertEqual(self.bank.round_money, {"Ada": 0, "Grace": 0, "Linus": 0})

    def test_bankrupt_loses_round_money_but_not_banked_money(self):
        self.bank.earn("Ada", 700)
        self.bank.solve("Ada")
        self.bank.earn("Ada", 500)
        self.bank.bankrupt("Ada")
        self.assertEqual(self.bank.round_money["Ada"], 0)
        self.assertEqual(self.bank.banked["Ada"], 700)

    def test_banked_money_adds_up_over_rounds(self):
        for amount in (300, 1200, 50):
            self.bank.earn("Grace", amount)
            self.bank.solve("Grace")
        self.assertEqual(self.bank.banked["Grace"], 1550)

    def test_a_prize_goes_straight_into_the_bank(self):
        self.bank.award("Linus", 25000)
        self.assertEqual(self.bank.banked["Linus"], 25000)
        self.assertEqual(self.bank.round_money["Linus"], 0)

    def test_leader_has_the_most_banked_money_and_a_tie_goes_to_the_first_player(self):
        self.bank.award("Grace", 500)
        self.bank.award("Linus", 500)
        self.assertEqual(self.bank.leader(), "Grace")
        self.bank.award("Linus", 1)
        self.assertEqual(self.bank.leader(), "Linus")

    def test_round_money_does_not_count_towards_the_lead(self):
        self.bank.award("Ada", 100)
        self.bank.earn("Grace", 5000)
        self.assertEqual(self.bank.leader(), "Ada")

    def test_seat_numbers_work_as_keys(self):
        """The web game keys the bank by seat number, so two players may share a name."""
        bank = Bank(range(3))
        bank.earn(2, 300)
        bank.solve(2)
        self.assertEqual(bank.leader(), 2)


if __name__ == "__main__":
    unittest.main()
