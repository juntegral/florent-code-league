"""Strike timeline of one seat from a replay (bots/v3-layout store: slot 0 head with phase bits 18-20 and the
strike.budget lock bit 27, slot 11 squad with mask bits 0-6 and arrived count bits 16-18; bots/v6/comms.py).
  go, place, fire      first round with phase >= GO / PLACE / FIRE
  ready_short_max      longest run of rounds in GO with the squad arrived (arrived >= squad size), stock
                       (ammo // 2 + voltium, bots/v6/strike.py) >= 140 and titanium stored < 420 (plan.md change 1 symptom)
  ready_short_rounds   all such rounds
  lock_rounds          rounds with the lock bit 27 set (v6 only)
  first_sentinel       first round a sentinel of this seat was placed (replay place events)
Read only (tools/replay/decode.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402


def measure(path, us, D=None):
    rp = decode.read_replay(path)
    if D is None:
        D = decode.decode(path)
    key = "a" if us == "A" else "b"
    head = sq = 0
    first = {1: None, 2: None, 3: None}
    run = best = total = lock = 0
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication"):
                    c = p["communication"]
                    head = c[0] & 0xFFFFFFFF
                    sq = (c[11] & 0xFFFFFFFF) if len(c) > 11 else 0
        if not (head >> 24) & 1 or r >= len(D["rounds"]):
            continue
        ph = (head >> 18) & 7
        for k in (1, 2, 3):
            if ph >= k and first[k] is None:
                first[k] = r
        lock += (head >> 27) & 1
        row = D["rounds"][r][us]
        stock = row["ammo"] // 2 + row["voltium"]
        size = bin(sq & 127).count("1")
        arrived = (sq >> 16) & 7
        if ph == 1 and size and arrived >= size and stock >= 140 and row["titanium"] < 420:
            run += 1
            total += 1
            best = max(best, run)
        else:
            run = 0
    fs = next((e[0] for e in D["events"] if e[1] == "place" and e[3] == us and e[4] == "sentinel"), None)
    return {"go": first[1], "place": first[2], "fire": first[3], "ready_short_max": best, "ready_short_rounds": total,
            "lock_rounds": lock, "first_sentinel": fs}
