"""Scene fidelity of the C1 / C2 counts (docs/selection-argument-12.md 12.3, 13.3; docs/build-pkg3-2026-11-27.md): the tool
the counts after the server games use. Standard library + tools/replay (decode, branch). Nothing here plays a game.

A scene is the first spike of the part in the arm's log (C1: `DL pkg3 raid spike`, C2: `DL pkg3 pass spike`): round b,
tile t. K = the enemy chain buildings (harvester, conveyor, splitter) alive on t's 8 neighbours at b - 1 in the arm.
  F1 (the arm is the server game around the scene): `branch.fidelity(server, arm)` has no first divergence, or one later
     than b + 9.
  F2 (the counterfactual's puppet kept its record around the scene): in the counterfactual game (that part off, the same
     react puppet), no PUPPET_FAIL / PUPPET_REPATH / PUPPET_RETRY line in rounds [b - 1, b + 9] of an opponent unit that
     stood within Chebyshev 2 of t in that round or the one before; except a line whose recorded action's target tile is,
     in the arm, a building the part placed (its spikes) or the tile of a K building the arm's spikes killed by b + 9 (the
     record rebuilds there): by design that target does not exist in the counterfactual (12.3; 13.3: the exemption is
     read from the PUPPET lines, the puppet's script and the counterfactual's replay truth: the target tile must hold no
     building of ours in the counterfactual in that round, else the line counts).
     14.2 (argument 12): a line is also left out when its target was, in the arm in that round or the one before, the
     part's own builder's tile or one of its 8 neighbours (`exempt_unit`, counted per scene).
     A "retry pending" line names no tile: its tile is the recorded build of that unit in that round (script.json acts,
     through the PUPPET_MAP ids).
  python3 -I fid.py ARM_REPLAY ARM_ERR CF_REPLAY SCRIPT_JSON OPP_TEAM(A|B) PART(C1|C2) [--server SERVER_REPLAY]
Prints one JSON object: scene, K, killed, f1, f2 (counted lines, exempt lines)."""
import ast
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import branch  # noqa: E402
import decode  # noqa: E402

CHAIN = ("harvester", "conveyor", "splitter")
RX_PUP = re.compile(r"^(PUPPET_FAIL|PUPPET_REPATH|PUPPET_RETRY|PUPPET_MAP) r(\d+) (?:id)?(\d+) ?(.*)$")
FIRST = {"C1": "raid spike", "C2": "pass spike"}


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def part_spikes(err_path, part):
    """[(round, (x, y), unit id)] of the part's spikes in the arm's stderr (`DL pkg3 raid spike` / `pass spike`)."""
    out = []
    key = "DL pkg3 " + FIRST[part] + " r"
    for l in open(err_path):
        if l.startswith(key):
            p = l.split()
            x, y = p[7].split(",")
            out.append((int(p[4][1:]), (int(x), int(y)), int(p[6][1:])))
    return out


def ents_at(rows, r):
    return rows[r]["ents"] if 0 <= r < len(rows) else {}


def k_set(rows, b, t, opp):
    """K: id -> (kind, (x, y)) of the opponent's chain buildings on t's 8 neighbours at b - 1."""
    out = {}
    for i, s in ents_at(rows, b - 1).items():
        kind, xy, team = s[0], ast.literal_eval(s[1]), s[4]
        if team == opp and kind in CHAIN and xy != t and cheb(xy, t) <= 1:
            out[i] = (kind, xy)
    return out


def killed(rows, K, b):
    """K ids gone by b + 9 in these rows."""
    live = ents_at(rows, min(len(rows) - 1, b + 9))
    return {i: v for i, v in K.items() if i not in live}


def f1(server, arm, b):
    fid = branch.fidelity(server, arm)
    d = fid["first_divergence"]
    return {"first_divergence": d, "ok": d is None or d > b + 9}


def _tile_of(text):
    """The target tile of a PUPPET line's action, or None."""
    m = re.search(r"for \((-?\d+), (-?\d+)\)", text)
    if m:
        return (int(m.group(1)), int(m.group(2)))
    m = re.search(r"\[('[a-z_]+'(?:, '[a-z_]+')?), (-?\d+), (-?\d+)", text)
    if m:
        return (int(m.group(2)), int(m.group(3)))
    return None


def f2(cf_replay, script_json, b, t, opp, exempt_tiles, arm_rows=None, part_unit=None):
    """arm_rows, part_unit (argument 12 14.2): a line is also left out (`exempt_unit`, counted per scene) when the recorded
    action's target was, in the arm in that round or the round before, the tile of the part's own builder (part_unit: the
    unit of the scene's DL line) or one of its 8 neighbours: the part's builder is not there in the counterfactual (the
    part made that difference). The target is the line's tile; for a spike's `no legal target` (no tile: a spike hits its
    8 neighbours) it is the spike's own tile, so the part's builder stood on one of the spike's neighbours."""
    rows = branch.state_rows(cf_replay)[0]
    ov = decode.overlays(cf_replay)
    acts = json.load(open(script_json))["acts"]
    rid = {}
    counted, exempt, exempt_unit = [], [], []
    for r, uid, text in ov["stdout"]:
        for ln in text.splitlines():
            m = RX_PUP.match(ln.strip())
            if not m:
                continue
            kind, rr, i, rest = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
            if kind == "PUPPET_MAP":
                mm = re.match(r"-> (\S+)", rest)
                if mm:
                    rid[i] = mm.group(1)
                continue
            if not (b - 1 <= rr <= b + 9):
                continue
            pos = None
            for q in (rr, rr - 1):
                s = ents_at(rows, q).get(i)
                if s is not None and s[4] == opp:
                    pos = ast.literal_eval(s[1])
                    if cheb(pos, t) <= 2:
                        break
            if pos is None or cheb(pos, t) > 2:
                continue
            tile = _tile_of(rest)
            if tile is None and "retry pending" in rest:
                rec = rid.get(i, str(i))
                for a in acts.get(str(rr), {}).get(str(rec), []):
                    if a[0] == "build":
                        tile = (a[2], a[3])
            row = {"kind": kind, "r": rr, "id": i, "pos": pos, "text": rest[:100], "tile": tile}
            if tile is not None and tuple(tile) in exempt_tiles:
                # truth check: the target tile holds no building of ours in the counterfactual then
                ours = [s for s in ents_at(rows, rr).values() if ast.literal_eval(s[1]) == tuple(tile) and s[4] != opp
                        and s[0] != "builder_bot"]
                if not ours:
                    exempt.append(row)
                    continue
            if arm_rows is not None and part_unit is not None:
                tgt = tuple(tile) if tile is not None else (pos if "no legal target" in rest else None)
                if tgt is not None:
                    hit = False
                    for q in (rr, rr - 1):
                        pu = ents_at(arm_rows, q).get(part_unit)
                        if pu is not None and cheb(ast.literal_eval(pu[1]), tgt) <= 1:
                            hit = True
                    if hit:
                        exempt_unit.append(row)
                        continue
            counted.append(row)
    return {"ok": not counted, "counted": counted, "exempt": exempt, "exempt_unit": exempt_unit,
            "n_counted": len(counted), "n_exempt": len(exempt), "n_exempt_unit": len(exempt_unit)}


def scene_check(arm_replay, arm_err, cf_replay, script_json, opp, part, server=None):
    sp = part_spikes(arm_err, part)
    if not sp:
        return {"scene": None}
    b, t, pu = sp[0]
    rows = branch.state_rows(arm_replay)[0]
    K = k_set(rows, b, t, opp)
    kd = killed(rows, K, b)
    ex = set(xy for r, xy, u in sp if r <= b + 9) | set(v[1] for v in kd.values())
    out = {"scene": [b, list(t)], "K": {i: [v[0], list(v[1])] for i, v in K.items()},
           "killed": {i: [v[0], list(v[1])] for i, v in kd.items()}, "exempt_tiles": sorted(list(x) for x in ex)}
    if server is not None:
        out["f1"] = f1(server, arm_replay, b)
    out["f2"] = f2(cf_replay, script_json, b, t, opp, ex, rows, pu)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    srv = None
    if "--server" in a:
        srv = a[a.index("--server") + 1]
        a = [x for x in a if x not in ("--server", srv)]
    print(json.dumps(scene_check(a[0], a[1], a[2], a[3], a[4], a[5], srv), indent=1))
