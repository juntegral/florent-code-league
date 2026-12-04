"""First round where two server games of the same (opponent, map, seat) differ, per team.

  python3 -I experiments/2026-12-04-variance/diverge.py OUT.jsonl DIR:VER [DIR:VER ...]

Each turn is reduced per team to a multiset of id-free update signatures (place, move, remove, hp change, turret
fire, builder attack / heal / build, mine) plus the two players' numbers. Entity ids are left out (they need not
repeat between games); cooldowns, resource moves and bot output (exec time) are left out as derived or noisy.
For every pair of versions on the same file name: the first turn where our signatures differ, the first where
theirs differ, whether the first round-0 entity ids match (same id stream), and whether the games are identical."""
import hashlib
import json
import os
import sys
from itertools import combinations

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import DIRS, ENTITY_KINDS, read_replay, team_name  # noqa: E402


def _p(p):
    p = p or {}
    return p.get("x", 0), p.get("y", 0)


def sigs(path, raw=False):
    """[(sig_A, sig_B, sig_players)] per turn (hashes), and the first 5 entity ids."""
    rp = read_replay(path)
    ent = {}     # id -> [team, kind, x, y]
    at = {}      # (x, y) -> team of a non-builder entity
    for c in rp.get("map", {}).get("cores", []):
        x, y = _p(c.get("position"))
        t = team_name(c.get("team", 0))
        ent[c.get("id", 0)] = [t, "core", x, y]
        for a in (0, 1):
            for b in (0, 1):
                at[(x + a, y + b)] = t
    out, ids = [], []
    for turn in rp.get("turns", []):
        per = {"A": [], "B": [], None: []}
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = next((nm for f, nm in ENTITY_KINDS.items() if nm in e), None)
                if kind is None:
                    continue
                t = team_name(e.get("team", 0))
                x, y = _p(e.get("position"))
                sub = e.get(kind, {})
                d = DIRS[sub.get("direction", 0)] if "direction" in sub else None
                if len(ids) < 5:
                    ids.append(e.get("id", 0))
                ent[e.get("id", 0)] = [t, kind, x, y]
                if kind != "builder_bot":
                    at[(x, y)] = t
                per[t].append(("P", kind, x, y, d, e.get("hp", 0)))
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                e = ent.get(m.get("id", 0))
                if e:
                    e[2], e[3] = _p(m.get("to"))
                    per[e[0]].append(("M", e[2], e[3]))
            elif "remove_entity" in u:
                e = ent.pop(u["remove_entity"].get("id", 0), None)
                if e:
                    per[e[0]].append(("R", e[1], e[2], e[3]))
            elif "update_hp" in u:
                h = u["update_hp"]
                e = ent.get(h.get("id", 0))
                if e:
                    per[e[0]].append(("H", e[1], e[2], e[3], h.get("delta", 0)))
            elif "fire_turret" in u:
                ft = u["fire_turret"]
                fp = _p(ft.get("from"))
                per[at.get(fp)].append(("F", fp, _p(ft.get("to"))))
            elif "builder_attack" in u or "builder_heal" in u or "builder_build" in u:
                k = "builder_attack" if "builder_attack" in u else "builder_heal" if "builder_heal" in u else "builder_build"
                ba = u[k]
                e = ent.get(ba.get("id", 0))
                if e:
                    per[e[0]].append((k[8], e[2], e[3], _p(ba.get("target"))))
            elif "mine_triggered" in u:
                per[None].append(("X", _p(u["mine_triggered"].get("pos"))))
            elif "update_players" in u:
                pl = u["update_players"].get("players", {})
                for key, tm in (("a", "A"), ("b", "B")):
                    p = pl.get(key, {})
                    # store words left out: some carry entity ids (ours: slot 2 high bits differ at r1 between
                    # otherwise equal games, e.g. Clankers_aland_A v130/v136)
                    per[tm].append(("U", p.get("titanium", 0), p.get("titanium_collected", 0), p.get("ammo", 0)))
        if raw:
            out.append(tuple(sorted(per[k], key=repr) for k in ("A", "B", None)))
            continue
        out.append(tuple(hashlib.md5(repr(sorted(per[k], key=repr)).encode()).hexdigest()[:12] for k in ("A", "B", None)))
    return out, ids


def first_diff(a, b, k):
    n = min(len(a), len(b))
    for r in range(n):
        if a[r][k] != b[r][k]:
            return r
    return None if len(a) == len(b) else n


def main():
    out = sys.argv[1]
    games = {}
    for arg in sys.argv[2:]:
        dr, ver = arg.rsplit(":", 1)
        for f in sorted(os.listdir(dr)):
            if f.endswith(".r26"):
                games.setdefault(f[:-4], []).append((ver, os.path.join(dr, f)))
    with open(out, "w") as fh:
        for key, lst in sorted(games.items()):
            seat = key.split("_")[2]
            th = "B" if seat == "A" else "A"
            ix = {"A": 0, "B": 1}
            s = {v: sigs(p) for v, p in lst}
            for (v1, _), (v2, _) in combinations(lst, 2):
                a, ia = s[v1]
                b, ib = s[v2]
                row = {"key": key, "v1": v1, "v2": v2, "us_first": first_diff(a, b, ix[seat]),
                       "them_first": first_diff(a, b, ix[th]), "same_ids": ia == ib,
                       "identical": a == b, "len": [len(a), len(b)]}
                fh.write(json.dumps(row) + "\n")
    print("files", len(games))


if __name__ == "__main__":
    main()
