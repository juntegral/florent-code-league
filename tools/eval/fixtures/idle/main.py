"""Test fixture for the judge (tools/eval): a bot that does nothing. Every unit passes its turn.
Used by acceptance check b (DESIGN.md): any working bot should beat it on almost every map."""


class Player:
    def __init__(self):
        pass

    def run(self, ct) -> None:
        return None
