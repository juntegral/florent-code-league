"""Validator probe (never a competition bot): a bare `except:` in main.py. Expected: rejected before the match."""


class Player:
    def run(self, ct):
        try:
            pass
        except:  # noqa: E722  (the point of the probe)
            pass
        if ct.get_current_round() >= 1:
            ct.resign("x")
