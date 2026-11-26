"""Field-level first divergence (docs/selection-argument-9.md 16.2 / 16.3 item 1): the first round where two replays differ in an entity, a team
value (titanium, collected, voltium, ammo, units, buildings, core hp) or the store, IGNORING only these store fields (nothing else):
  ring   S_NEWNUM (slot 3) bits 26-29
  fold   S_REP (slots 12, 13) of a heartbeat report (typ R_HB 0 or R_IDLE 13): sender bits 4-5 (word bits 20-21) and stamp bits 6-8 (word bits 28-30)
  relay  S_REP (slots 12, 13) of an R_REOPEN report (typ 14): the whole stamp field (word bits 22-30; `r & 255` vs `r & 511`, hold stamp 256 | W)
A report word is compared masked only when both words have the same typ in the arm's family; otherwise raw. Report word layout: comms.pack_report
(x 0-5, y 6-11, typ 12-15, sender 16-21, stamp 22-30, valid 31)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common10 as common
import branch

R_HB, R_IDLE, R_REOPEN = 0, 13, 14
S_NEWNUM = 3
S_REP = (12, 13)


def _typ(v):
    return (v >> 12) & 15


def _mask_word(arm, slot, a, b):
    """return (a', b') masked for the arm's ignorable field."""
    if a is None or b is None:
        return a, b
    if arm == "ring" and slot == S_NEWNUM:
        m = ~(0xF << 26) & 0xFFFFFFFF
        return a & m, b & m
    if arm == "fold" and slot in S_REP and _typ(a) == _typ(b) and _typ(a) in (R_HB, R_IDLE):
        m = ~((3 << 20) | (7 << 28)) & 0xFFFFFFFF
        return a & m, b & m
    if arm == "relay" and slot in S_REP and _typ(a) == _typ(b) == R_REOPEN:
        m = ~(511 << 22) & 0xFFFFFFFF
        return a & m, b & m
    return a, b


def store_slots_differ(ca, cb, arm):
    """slots whose masked values differ (None stores compared raw)."""
    if ca == cb:
        return []
    if ca is None or cb is None:
        return ["all"]
    out = []
    for i in range(max(len(ca), len(cb))):
        x = ca[i] if i < len(ca) else None
        y = cb[i] if i < len(cb) else None
        x2, y2 = _mask_word(arm, i, x, y)
        if x2 != y2:
            out.append(i)
    return out


def first_div(rows_a, rows_b, arm):
    """first round with a difference after the masks; returns dict(r, kinds, diff, slots) or None. kinds subset of team/ents/store."""
    for r in range(min(len(rows_a), len(rows_b))):
        x, y = rows_a[r], rows_b[r]
        kinds, d = [], []
        for t in "AB":
            for k in branch.ROW_KEYS:
                if x[t][k] != y[t][k]:
                    kinds.append("team"); d.append("%s.%s %s != %s" % (t, k, x[t][k], y[t][k]))
        if x["ents"] != y["ents"]:
            kinds.append("ents")
        slots = {}
        for t in "AB":
            s = store_slots_differ(x["comm"][t], y["comm"][t], arm)
            if s:
                slots[t] = s
        if slots:
            kinds.append("store")
        if kinds:
            return {"r": r, "kinds": sorted(set(kinds)), "diff": d[:3], "slots": slots}
    return None


def raw_first_div(rows_a, rows_b):
    for r in range(min(len(rows_a), len(rows_b))):
        x, y = rows_a[r], rows_b[r]
        if x["ents"] != y["ents"] or x["comm"] != y["comm"] or any(x[t][k] != y[t][k] for t in "AB" for k in branch.ROW_KEYS):
            return r
    return None
