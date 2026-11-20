#!/usr/bin/env python3
"""Does bots/v9/chainguard.flow (the bot's port) give the same cut weights as tools/replay/graphfeat.py on real states?
States: every 25th round of the off arm's kept replays (c_off.jsonl), our seat, with full knowledge of our own buildings
(the bot only knows what it has seen; this checks the computation, not the memory). Splitters are skipped by the port
(v9 builds none); rounds where we own a splitter are counted apart.
  python3 -I experiments/2026-11-20-v9-local/port_check.py > experiments/2026-11-20-v9-local/port_check.txt"""
import json
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402

# chainguard imports fcode (only for EntityType / Direction / Position) and spikes; give it light stand-ins
fc = types.ModuleType("fcode")


class _E:
    SPIKE, SENTINEL, GUNNER, CONVEYOR, HARVESTER, BUILDER_BOT = range(6)


class _D:
    NORTH, NORTHEAST, EAST, SOUTHEAST, SOUTH, SOUTHWEST, WEST, NORTHWEST = range(8)


fc.EntityType, fc.Direction, fc.Position = _E, _D, tuple
sys.modules["fcode"] = fc
sys.modules["spikes"] = types.ModuleType("spikes")
mm = types.ModuleType("mapmem")
mm.K_CORE, mm.K_CONV, mm.K_HARV = 1, 2, 4
sys.modules["mapmem"] = mm
sys.path.insert(0, os.path.join(ROOT, "bots", "v9"))
import chainguard  # noqa: E402

DIDX = {"north": 1, "east": 2, "south": 3, "west": 4}
DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)


class Mem:
    def __init__(self, st, us):
        W, H = st.w, st.h
        self.W, self.H, self.N = W, H, W * H
        self.bkind = [0] * self.N
        self.bteam = [0] * self.N
        self.bdir = [0] * self.N
        self.harv, self.conv = set(), set()
        self.split = False
        for (x, y), b in st.bld.items():
            i = y * W + x
            self.bteam[i] = 1 if b["team"] == us else 2
            k = b["kind"]
            if k == "core":
                self.bkind[i] = 1
            elif k == "conveyor":
                self.bkind[i] = 2
                self.bdir[i] = DIDX.get(b["dir"], 0)
                if b["team"] == us:
                    self.conv.add(i)
            elif k == "harvester":
                self.bkind[i] = 4
                if b["team"] == us:
                    self.harv.add(i)
            elif k == "splitter":
                self.bkind[i] = 3
                if b["team"] == us:
                    self.split = True
            else:
                self.bkind[i] = 6

    def step(self, i, d):
        x = i % self.W + DX[d]
        y = i // self.W + DY[d]
        if x < 0 or y < 0 or x >= self.W or y >= self.H:
            return -1
        return y * self.W + x

    def nbrs(self, i):
        return [(self.step(i, d), d) for d in range(4) if self.step(i, d) >= 0]


def main():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "c_off.jsonl"))][::4]
    n = same = split = 0
    worst = []
    for d in rows:
        us = "A" if d["a"] == "bots/v9/c_report_off.py" else "B"
        for st in G.iter_states(d["replay_path"]):
            if st.r % 25:
                continue
            mem = Mem(st, us)
            if mem.split:
                split += 1
                continue
            w, thru, _ = chainguard.flow(mem)
            ref = {(c["x"], c["y"]): c["weight"] for c in G.flow_features(st, us)[0]["cuts"]}
            got = {(t % mem.W, t // mem.W): v for t, v in w.items()}
            n += 1
            if got == ref:
                same += 1
            elif len(worst) < 5:
                worst.append((d["map"], st.r, sorted(set(ref.items()) ^ set(got.items()))[:6]))
    print("$ python3 -I experiments/2026-11-20-v9-local/port_check.py")
    print("states %d: cut weights identical to graphfeat in %d; skipped (we own a splitter) %d" % (n, same, split))
    for x in worst:
        print("  differs:", x)


if __name__ == "__main__":
    main()
