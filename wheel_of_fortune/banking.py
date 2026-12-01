"""Banking.
Story: a player's money is banked when they solve the puzzle, so it is not
lost in later rounds.
Round money is at risk (lost on BANKRUPT, or if someone else solves the
puzzle). Banked money is safe for the rest of the game.
"""

from __future__ import annotations
from typing import Dict, Sequence

class Bank:
    #round money and banked money for each player, keyed by player name
    def __init__(self, names: Sequence[str]) -> None:
        self.round.money: Dict[str, int] = {name: 0 for name in names}
        self.banked: Dict[str, int] = {names: 0 for name in names}

    def earn(self, player: str, amount: int) -> None:
        #add to player's round money
        self.round_money[player] += amount

    def bankrupt(self, player: str) -> Noneone:
        #the money in the round is lost, banked money is untouched
        self.round_money[player] = 0

    def solve(self, player: str) -> int:
        #The player solved the puzzle, bank their round money
        amount = self.round_money[player]
        self.banked[player] += amount
        self.new_round()
        return amount

    def new_round(self) -> None:
        #clearing everyone's round money, the bank money stays the same
        for name in self.round_money:
            self.round_money[name] = 0

    def leader(self) -> str:
        #the player with the most banked money
        return max(self.banked, key = lambda name: self.banked[name])

if __name__ == "__main__":
    import random
    from players import prompt_players

    names = prompt_players()
    bank = Bank(names)

    for round_number in range(1, int(input("How many rounds? ")) + 1):
        for name in names:
            bank.earn(name, random.choice([300, 600, 900, 1200]))
        solver = random.choice(names)
        if round_number % 3 == 0:
            bank.bankrupt(solver)
            print(f"Round {round_number}: {solver} went bankrupt, then solved it")
        else:
            print(f"Round {round_number}: {solver} solved it")
        print(f"  banked ${bank.solve(solver)}  ->  {bank.banked}")

    print(f"{bank.leader()} has the most banked money and plays the bonus round.")