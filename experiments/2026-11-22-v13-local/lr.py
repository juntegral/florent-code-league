"""v13 copy of experiments/2026-11-21-v12-local/lr.py; one addition: builds [(r, bot_id, team, tx, ty)] (builder_build).
Local replay reading for the v12 checks (docs/selection-argument-3.md 5.5, 7, 11). Standard library only; the wire
parsing is tools/replay/decode.py (read_replay, _kind_of, _pos, team_name: used read only). Local games only: every path
comes from rungames.py rows of this folder (sealed maps are refused there and again here).

read(path) walks the turns once (decode.py's convention: the state of round r is after turns[0..r]) and returns
  W, H, cores {team: (x, y)} (top-left of the 2x2 core), ents {id: {kind, team, x, y, born, died, max_hp}} (x, y: where
  it was placed; builders move), hp {id: [(r, delta, hp_after)]} (every update_hp, heals included), fires
  [(r, team, shooter_kind, fx, fy, tx, ty)], heals [(r, bot_id, team, tx, ty)], attacks [(r, bot_id, team, tx, ty)],
  pos {bot_id: [(r, x, y)]} (placement and every move), play [{A: {ammo, voltium, titanium, voltium_collected}, B: ...}] per round,
  turns (number of rounds).
alive(e, r): born <= r and (died is None or r < died)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
TURRETS = ("gunner", "sentinel", "launcher", "spike")


def read(path):
    if any(s in os.path.basename(path) for s in SEALED):
        raise SystemExit("sealed map " + path)
    rp = decode.read_replay(path)
    mp = rp.get("map", {})
    W = mp.get("width", 0)
    H = mp.get("height", 0)
    pit = mp.get("pit")
    if pit and pit.get("axis", 0) == 0:
        W += pit.get("width", 0)          # the engine widens a pit map (schema.md Map.1/.2); axis 0 = east-west
    env = [list(r.get("tiles", [])) for r in mp.get("rows", [])]     # env[y][x]: 0 empty, 1 wall, 2 Ti, 4 V, 5 void
    cores = {}
    ents = {}
    for c in mp.get("cores", []):
        x, y = decode._pos(c.get("position"))
        t = decode.team_name(c.get("team", 0))
        cores[t] = (x, y)
        ents[c.get("id", 0)] = {"kind": "core", "team": t, "x": x, "y": y, "born": -1, "died": None, "max_hp": 500}
    hp = {}
    cur = {}
    fires = []
    heals = []
    attacks = []
    builds = []
    pos = {}
    play = []
    players = {"A": {"ammo": 0, "voltium": 0, "titanium": 500, "voltium_collected": 0},
               "B": {"ammo": 0, "voltium": 0, "titanium": 500, "voltium_collected": 0}}
    live_xy = {}
    turns = rp.get("turns", [])
    for r, turn in enumerate(turns):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = decode._kind_of(e)
                if kind is None:
                    continue
                i = e.get("id", 0)
                x, y = decode._pos(e.get("position"))
                if i not in ents:
                    ents[i] = {"kind": kind, "team": decode.team_name(e.get("team", 0)), "x": x, "y": y, "born": r,
                               "died": None, "max_hp": e.get("max_hp", 0)}
                    cur[i] = e.get("hp", 0)
                    if kind == "builder_bot":
                        pos[i] = [(r, x, y)]
                    else:
                        live_xy[(x, y)] = i
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                i = m.get("id", 0)
                if i in pos:
                    x, y = decode._pos(m.get("to"))
                    pos[i].append((r, x, y))
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                if i in ents and ents[i]["died"] is None:
                    ents[i]["died"] = r
                    e = ents[i]
                    if live_xy.get((e["x"], e["y"])) == i:
                        del live_xy[(e["x"], e["y"])]
            elif "update_hp" in u:
                h = u["update_hp"]
                i = h.get("id", 0)
                d = h.get("delta", 0)
                if i in cur:
                    cur[i] += d
                    hp.setdefault(i, []).append((r, d, cur[i]))
            elif "update_players" in u:
                pl = u["update_players"].get("players", {})
                for key, tm in (("a", "A"), ("b", "B")):
                    if key in pl:
                        p = pl[key]
                        players[tm] = {"ammo": p.get("ammo", 0), "voltium": p.get("voltium", 0),
                                       "titanium": p.get("titanium", 0),
                                       "voltium_collected": p.get("voltium_collected", 0)}
            elif "fire_turret" in u:
                ft = u["fire_turret"]
                fx, fy = decode._pos(ft.get("from"))
                tx, ty = decode._pos(ft.get("to"))
                sid = live_xy.get((fx, fy))
                s = ents.get(sid) if sid is not None else None
                fires.append((r, s["team"] if s else None, s["kind"] if s else None, fx, fy, tx, ty))
            elif "builder_heal" in u:
                ba = u["builder_heal"]
                i = ba.get("id", 0)
                tx, ty = decode._pos(ba.get("target"))
                if i in ents:
                    heals.append((r, i, ents[i]["team"], tx, ty))
            elif "builder_build" in u:
                ba = u["builder_build"]
                i = ba.get("id", 0)
                tx, ty = decode._pos(ba.get("target"))
                if i in ents:
                    builds.append((r, i, ents[i]["team"], tx, ty))
            elif "builder_attack" in u:
                ba = u["builder_attack"]
                i = ba.get("id", 0)
                tx, ty = decode._pos(ba.get("target"))
                if i in ents:
                    attacks.append((r, i, ents[i]["team"], tx, ty))
        play.append({"A": dict(players["A"]), "B": dict(players["B"])})
    return {"W": W, "H": H, "env": env, "cores": cores, "ents": ents, "hp": hp, "fires": fires, "heals": heals, "attacks": attacks, "builds": builds,
            "pos": pos, "play": play, "turns": len(turns), "winner": decode.team_name(rp["winner"]) if "winner" in rp else None,
            "win_condition": rp.get("win_condition")}


def alive(e, r):
    return e["born"] <= r and (e["died"] is None or r < e["died"])


def cheb1(a, b):
    return abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1 and a != b


def lined(g, t):
    """defend.py covered_by: t on a gunner line of g (3 straight, 2 diagonal), occupancy ignored."""
    dx = t[0] - g[0]
    dy = t[1] - g[1]
    return (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and 0 < max(abs(dx), abs(dy)) <= (3 if dx == 0 or dy == 0 else 2)


def cheb_block(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


def near_core(p, c, r2=50):
    """defend.threats 'near': (x - cx)^2 + (y - cy)^2 <= turret_r2 from the core position (bots/v11/defend.py:23)."""
    return (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 <= r2


def bot_at(G, i, r):
    """(x, y) of builder i in round r (last placement or move at or before r)."""
    last = None
    for rr, x, y in G["pos"].get(i, ()):
        if rr > r:
            break
        last = (x, y)
    return last


def hp_at(G, i, r):
    """HP of entity i at the end of round r."""
    h = None
    for rr, d, after in G["hp"].get(i, ()):
        if rr > r:
            break
        h = after
    if h is None:
        return G["ents"][i]["max_hp"]
    return h


def read_log(path):
    """V3LOG lines of the c_log entries: [(r, unit id, num, (x, y), [events])]."""
    out = []
    if not os.path.exists(path):
        return out
    for ln in open(path):
        if not ln.startswith("V3LOG "):
            continue
        try:
            head, rest = ln[6:].rstrip("\n").split(") ", 1)
            f = head.split()
            r = int(f[0][2:])
            uid = int(f[1][3:])
            num = f[2][4:]
            xy = tuple(int(v) for v in f[3][5:].split(","))
            out.append((r, uid, num, xy, rest.split("; ")))
        except Exception:
            continue
    return out
