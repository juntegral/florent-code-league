"""Probe bot for the replay decoder (not a competition bot; never submit): the core prints one line on stdout at round 2 and
resigns with a message at round 5. Checks Replay.resign_message / win_condition / BotOutput.stdout (tools/replay/schema.md)."""
from fcode import EntityType


class Player:
    def run(self, ct):
        if ct.get_entity_type() != EntityType.CORE:
            return
        r = ct.get_current_round()
        if r == 2:
            print("DPOUT hello from the core")
        if r == 5:
            ct.resign("probe resign")
