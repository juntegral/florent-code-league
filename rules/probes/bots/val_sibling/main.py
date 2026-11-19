"""Validator probe (never a competition bot): a valid main.py next to an unimported sibling file with `finally`.
Expected: rejected before the match, naming unused_sibling.py."""


class Player:
    def run(self, ct):
        try:
            pass
        except Exception:
            pass
        if ct.get_current_round() >= 1:
            ct.resign("x")
