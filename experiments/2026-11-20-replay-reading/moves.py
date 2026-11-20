#!/usr/bin/env python3
"""Step 4: the opponent's moves in order over a window of one selected game, with what our units did in the same rounds.

  python3 -I experiments/2026-11-20-replay-reading/moves.py G1 [--from A --to B] [--near N]
Default window: [T - 30, T + 5] with T the turning round of games/<label>/summary.json (rule.py B).

For each round of the window, in the order of the replay's events:
  THEM  every action of an enemy unit: build (kind, tile), builder attack (tile and what of ours stands there), turret
        fire (tile hit), heal; the unit's alias (e1, e2, ...: enemy builders by birth), where it stands, the tile
        relative to our core's top-left tile ("core+dx,dy") and its Chebyshev distance to our core block, the distance
        to our nearest line tile (a belt of ours from which our core is reachable, graphfeat.flow_graph/_reach_core)
        and harvester, and what of ours is inside its vision (r^2 <= 20 for a builder, docs/florent-docs.md:958).
        Movement is printed only for enemy builders within --near (default 8) of our core block or of our line.
  US    our placements, heals, attacks, turret fire; our losses (removed after damage in that or the previous round),
        and the change of our connected harvesters.
Before the window a roster lists every enemy builder alive at its start: born where and when, where it is now."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rr  # noqa: E402
import rule  # noqa: E402

G = rr.G
decode = rr.decode
BUILDER_VIS2 = 20


def cheb_block(p, core):
    dx = max(core[0] - p[0], 0, p[0] - (core[0] + 1))
    dy = max(core[1] - p[1], 0, p[1] - (core[1] + 1))
    return max(dx, dy)


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Reader:
    def __init__(self, g):
        self.g = g
        self.us = g["us"]
        self.them = rr.other(self.us)
        path = rr.open_game(g)
        self.D = decode.decode(path, True)
        self.cores = {c["team"]: tuple(c["pos"]) for c in self.D["header"]["cores"]}
        self.life = {lf["id"]: lf for lf in self.D["lifetimes"]}
        self.states = {st.r: st for st in G.iter_states(path)}
        self.ev = {}
        for e in self.D["events"]:
            self.ev.setdefault(e[0], []).append(e)
        eb = sorted((lf for lf in self.D["lifetimes"] if lf["team"] == self.them and lf["kind"] == "builder_bot"),
                    key=lambda lf: (lf["born"], lf["id"]))
        self.alias = {lf["id"]: "e%d" % (k + 1) for k, lf in enumerate(eb)}
        ob = sorted((lf for lf in self.D["lifetimes"] if lf["team"] == self.us and lf["kind"] == "builder_bot"),
                    key=lambda lf: (lf["born"], lf["id"]))
        self.alias.update({lf["id"]: "u%d" % (k + 1) for k, lf in enumerate(ob)})
        self._line = {}

    def rel(self, p, team=None):
        c = self.cores[team or self.us]
        return "core%+d,%+d" % (p[0] - c[0], p[1] - c[1])

    def line(self, r, team=None):
        """(line belts, harvesters, cut weights) of `team` (default us) after round r."""
        team = team or self.us
        if (r, team) not in self._line:
            st = self.states[max(r, 0)]
            g = G.flow_graph(st, team)
            reach = G._reach_core(g)
            belts = set(p for p, k in g["nodes"].items() if k in G.BELTS and p in reach)
            harv = set(p for p, k in g["nodes"].items() if k == "harvester")
            ff = G.flow_features(st, team)[0]
            cuts = {(c["x"], c["y"]): c["weight"] for c in ff["cuts"]}
            self._line[(r, team)] = (belts, harv, cuts, ff["connected"])
        return self._line[(r, team)]

    def what(self, st, p, team):
        b = st.bld.get(p)
        out = []
        if b is not None and b["team"] == team:
            out.append(b["kind"])
        for e in st.bots[team]:
            if (e["x"], e["y"]) == p:
                out.append("builder " + self.alias.get(e["id"], "?"))
        return "+".join(out) or "nothing of that side"

    def where(self, p, r):
        belts, harv, cuts, _ = self.line(r - 1)
        dl = min((cheb(p, q) for q in belts), default=None)
        dh = min((cheb(p, q) for q in harv), default=None)
        return "%s (%s, d_core %d, d_line %s, d_harv %s)" % (p, self.rel(p), cheb_block(p, self.cores[self.us]),
                                                             "-" if dl is None else dl, "-" if dh is None else dh)

    def sees(self, st, p, r2=BUILDER_VIS2):
        cnt = {}
        for e in st.ents:
            if e["team"] != self.us:
                continue
            tiles = [(e["x"] + dx, e["y"] + dy) for dx in (0, 1) for dy in (0, 1)] if e["kind"] == "core" else [(e["x"], e["y"])]
            if any((t[0] - p[0]) ** 2 + (t[1] - p[1]) ** 2 <= r2 for t in tiles):
                cnt[e["kind"]] = cnt.get(e["kind"], 0) + 1
        return ", ".join("%s %d" % kv for kv in sorted(cnt.items())) or "nothing of ours"

    def near_us(self, p, r, near):
        belts, harv, _, _ = self.line(r - 1)
        if cheb_block(p, self.cores[self.us]) <= near:
            return True
        return any(cheb(p, q) <= near for q in belts | harv)

    def roster(self, r, out):
        st = self.states[max(r - 1, 0)]
        out.append("ROSTER of enemy builders alive before r%d (alias: born round at tile -> now):" % r)
        for e in sorted(st.bots[self.them], key=lambda e: self.alias.get(e["id"], "")):
            lf = self.life[e["id"]]
            out.append("  %s born r%d at %s -> now %s; sees: %s" % (self.alias[e["id"]], lf["born"], (lf["x"], lf["y"]),
                                                                   self.where((e["x"], e["y"]), r), self.sees(st, (e["x"], e["y"]))))
        tur = [e for e in st.ents if e["team"] == self.them and e["kind"] in rr.TURRETS]
        if tur:
            out.append("  enemy turrets standing: " + "; ".join("%s %s" % (e["kind"], self.where((e["x"], e["y"]), r)) for e in tur))
        ours = sorted(st.bots[self.us], key=lambda e: self.alias.get(e["id"], ""))
        out.append("OUR builders: " + "; ".join("%s at %s (%s)" % (self.alias[e["id"]], (e["x"], e["y"]), self.rel((e["x"], e["y"]))) for e in ours))
        belts, harv, cuts, conn = self.line(r - 1)
        out.append("OUR line before r%d: %d belts leading to the core, %d harvesters (%d connected); cut tiles %s" % (
            r, len(belts), len(harv), conn, sorted(cuts.items(), key=lambda kv: -kv[1])[:6]))
        out.append("OUR core top-left %s; ENEMY core top-left %s" % (self.cores[self.us], self.cores[self.them]))

    def window(self, a, b, near=8, ours_every=0):
        out = []
        self.roster(a, out)
        prevpos = {}
        st0 = self.states[max(a - 1, 0)]
        for e in st0.bots[self.them]:
            prevpos[e["id"]] = (e["x"], e["y"])
        dmg_prev = set()
        for r in range(a, b + 1):
            if r not in self.states:
                break
            st = self.states[r]
            stp = self.states[max(r - 1, 0)]
            lines = []
            evs = self.ev.get(r, [])
            dmg = set(e[2] for e in evs if e[1] == "damage")
            # enemy movement near us
            for e in sorted(st.bots[self.them], key=lambda e: self.alias.get(e["id"], "")):
                p = (e["x"], e["y"])
                q = prevpos.get(e["id"])
                if q is not None and q != p and (self.near_us(p, r, near) or self.near_us(q, r, near)):
                    lines.append("  THEM %s moves %s -> %s" % (self.alias[e["id"]], q, self.where(p, r)))
                prevpos[e["id"]] = p
            fires = {}
            for e in evs:
                k = e[1]
                if k == "place" and e[4] != "builder_bot":
                    side = "US  " if e[3] == self.us else "THEM"
                    p = (e[5], e[6])
                    extra = ""
                    if e[3] == self.them:
                        belts, harv, cuts, _ = self.line(r - 1)
                        adj = [q for q in belts | harv if cheb(p, q) <= 1]
                        if e[4] == "spike" and adj:
                            extra = " | in its reach: %s" % ", ".join("%s%s%s" % (stp.bld[q]["kind"] if q in stp.bld else "?", q,
                                                                                  " cut w%d" % cuts[q] if q in cuts else "") for q in sorted(adj))
                        if e[4] in ("sentinel", "gunner"):
                            ent = st.bld.get(p)
                            extra = " | facing %s" % (ent["dir"] if ent else "?")
                        lines.append("  THEM builds %s at %s%s" % (e[4], self.where(p, r), extra))
                    else:
                        lines.append("  US   builds %s at %s (%s)" % (e[4], p, self.rel(p)))
                elif k == "place" and e[4] == "builder_bot":
                    lines.append("  %s core spawns builder %s at %s" % ("US  " if e[3] == self.us else "THEM", self.alias.get(e[2], "?"), (e[5], e[6])))
                elif k == "build_action":
                    if e[3] == self.them:
                        st_b = stp
                        lines.append("       (by %s standing at %s; sees: %s)" % (self.alias.get(e[2], "?"), self.where((e[4], e[5]), r),
                                                                                self.sees(st_b, (e[4], e[5]))))
                elif k == "attack":
                    tgt = (e[6], e[7])
                    if e[3] == self.them:
                        lines.append("  THEM %s at %s attacks %s: %s" % (self.alias.get(e[2], "?"), (e[4], e[5]), self.where(tgt, r),
                                                                         self.what(stp, tgt, self.us)))
                    else:
                        lines.append("  US   %s at %s attacks %s (%s): %s" % (self.alias.get(e[2], "?"), (e[4], e[5]), tgt, self.rel(tgt),
                                                                             self.what(stp, tgt, self.them)))
                elif k == "heal":
                    tgt = (e[6], e[7])
                    side = "US  " if e[3] == self.us else "THEM"
                    lines.append("  %s %s at %s heals %s: %s" % (side, self.alias.get(e[2], "?"), (e[4], e[5]), tgt, self.what(stp, tgt, e[3])))
                elif k == "fire":
                    fires.setdefault((e[2], e[3], e[4], e[5]), []).append((e[6], e[7]))
                elif k == "remove":
                    hit = e[2] in dmg or e[2] in dmg_prev
                    side = "US  " if e[3] == self.us else "THEM"
                    nm = self.alias.get(e[2], "")
                    lines.append("  %s loses %s %s at %s (%s)%s" % (side, e[4], nm, (e[5], e[6]), self.rel((e[5], e[6])),
                                                                   "" if hit else " [no damage: self-removed/deconstructed]"))
                elif k == "mine":
                    lines.append("  MINE triggered at %s" % ((e[4], e[5]),))
            for (tm, kind, fx, fy), tg in fires.items():
                side = "US  " if tm == self.us else "THEM"
                victim = self.us if tm == self.them else self.them
                hits = [t for t in tg if t != (fx, fy)]
                desc = "; ".join("%s %s" % (t, self.what(stp, t, victim)) for t in hits) or "no target (miss)"
                lines.append("  %s %s at %s fires: %s" % (side, kind, (fx, fy) if tm == self.us else self.where((fx, fy), r), desc))
            dcore = [e for e in evs if e[1] == "damage" and e[4] == "core"]
            for e in dcore:
                lines.append("  %s core takes %d (hp %d)" % ("OUR" if e[3] == self.us else "ENEMY", -e[7], e[8]))
            c0 = self.line(r - 1)[3]
            c1 = self.line(r)[3]
            if c0 != c1:
                lines.append("  -> our connected harvesters %d -> %d" % (c0, c1))
            e0 = self.line(r - 1, self.them)[3]
            e1 = self.line(r, self.them)[3]
            if e0 != e1:
                lines.append("  -> their connected harvesters %d -> %d" % (e0, e1))
            dmg_prev = dmg
            if ours_every and r % ours_every == 0:
                ec = self.cores[self.them]
                lines.append("  [our builders: %s]" % "; ".join("%s %s d_ecore %d" % (self.alias[e["id"]], (e["x"], e["y"]), cheb_block((e["x"], e["y"]), ec))
                                                               for e in sorted(st.bots[self.us], key=lambda e: self.alias.get(e["id"], ""))))
            if lines:
                out.append("r%d" % r)
                out.extend(lines)
        return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("label")
    ap.add_argument("--from", dest="a", type=int)
    ap.add_argument("--to", dest="b", type=int)
    ap.add_argument("--near", type=int, default=8)
    ap.add_argument("--ours-every", type=int, default=0, help="print our builders' positions every N rounds")
    ap.add_argument("--quiet-moves", action="store_true", help="do not print enemy movement lines")
    a = ap.parse_args()
    g = next(x for x in rr.selection() if x["label"] == a.label)
    d = os.path.join(rr.HERE, "games", a.label)
    summ = json.load(open(os.path.join(d, "summary.json")))
    T = summ["turning"]
    lo = a.a if a.a is not None else max(0, (T or 0) - rule.LOOKBACK)
    hi = a.b if a.b is not None else (T or 0) + 5
    R = Reader(g)
    hi = min(hi, len(R.states) - 1)
    out = ["%s %s %s seat %s: moves r%d..r%d (turning round %s, flags %s)" % (a.label, g["opponent"], g["map"], g["us"], lo, hi, T, summ["flags"])]
    out += R.window(lo, hi, -1 if a.quiet_moves else a.near, a.ours_every)
    p = os.path.join(d, "moves_r%d-%d.txt" % (lo, hi))
    with open(p, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("\n".join(out))
    print("wrote %s" % p, file=sys.stderr)


if __name__ == "__main__":
    main()
