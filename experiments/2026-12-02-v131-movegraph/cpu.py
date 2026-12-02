#!/usr/bin/env python3
"""v131: CPU cost of bots/v15/mgraph.py (docs/build-v131-movegraph-2026-12-02.md 4), in a fresh interpreter per map:
import of mgraph (+ mgraph_data), the first query (imports mgraph_d_<map> and decodes it), then 10,000 queries of
reach / reach_w / first and 1,000 reach_rt with an empty and a blocked memory. Times in microseconds (process time of
this machine; the server is not measured).
Usage: python3 -I cpu.py [MAP ...]"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BOT = os.path.join(ROOT, "bots", "v15")

CHILD = r'''
import sys, time
sys.path.insert(0, %r)
name = %r
t0 = time.process_time()
import mgraph
t1 = time.process_time()
W, H = mgraph._I.MAPS[name][0], mgraph._I.MAPS[name][1]
mgraph.reach(name, "c0", (0, 0), 0)
t2 = time.process_time()
tiles = [(x, y) for y in range(H) for x in range(W)]
n = 0
t3 = time.process_time()
for i in range(10000):
    t = tiles[(i * 37) %% len(tiles)]
    mgraph.reach(name, "c1", t, 4)
    n += 1
t4 = time.process_time()
for i in range(10000):
    mgraph.reach_w(name, "c1", tiles[(i * 37) %% len(tiles)], "mid")
t5 = time.process_time()
for i in range(10000):
    mgraph.first(name, tiles[(i * 37) %% len(tiles)], "c0", "c1")
t6 = time.process_time()
class Mem:
    pass
m = Mem()
m.W, m.H = W, H
m.env = [0] * (W * H)
m.bkind = [0] * (W * H)
for i in range(1000):
    mgraph.reach_rt(m, name, "c0", tiles[(i * 37) %% len(tiles)])
t7 = time.process_time()
# a blocked memory: a barrier (kind 5) on every third tile of row H // 2
for x in range(0, W, 3):
    m.bkind[(H // 2) * W + x] = 5
worst = 0.0
for i in range(1000):
    a = time.process_time()
    mgraph.reach_rt(m, name, "c0", tiles[(i * 37) %% len(tiles)])
    worst = max(worst, time.process_time() - a)
t8 = time.process_time()
print("%%-11s import %%6.0f  first-load %%6.0f  reach %%5.2f  reach_w %%5.2f  first %%5.2f  reach_rt free %%6.1f  blocked %%6.1f (worst %%6.0f)" %% (
    name, (t1 - t0) * 1e6, (t2 - t1) * 1e6, (t4 - t3) * 1e2, (t5 - t4) * 1e2, (t6 - t5) * 1e2, (t7 - t6) * 1e3,
    (t8 - t7) * 1e3, worst * 1e6))
'''


def main():
    names = sys.argv[1:] or ["aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "inari", "lofoten",
                             "oresund", "samso", "senja", "sognefjord", "tjorn", "varanger"]
    print("us per call (import / first-load once per unit; the rest the mean of the loop)")
    for nm in names:
        out = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD % (BOT, nm)], capture_output=True, text=True)
        sys.stdout.write(out.stdout or out.stderr)


if __name__ == "__main__":
    main()
