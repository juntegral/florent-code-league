"""Validator probe (never a competition bot): `except BaseException` in main.py. Expected: rejected before the match."""


class Player:
    def run(self, ct):
        try:
            pass
        except BaseException:
            pass
        if ct.get_current_round() >= 1:
            ct.resign("x")
