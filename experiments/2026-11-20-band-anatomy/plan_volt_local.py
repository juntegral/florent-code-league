#!/usr/bin/env python3
"""plan.md 근거(행동 확인, 효과 거르기가 아님): 방해가 거의 없는 상대(bots/starter)와의 로컬 판에서 v4d가 볼티움을 처음 코어에
넣는 라운드와 사격 단계 시점을 맵마다 본다. 상대와 무관한 우리 쪽 시간표의 바닥값이다. 승패는 읽지 않는다.
Usage: python3 -I experiments/2026-11-20-band-anatomy/plan_volt_local.py   (fcode run ... --tle 10, seed 1, 자리 A·B)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
os.environ.setdefault("FLORENT_SCRATCH", "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/plan-local/")
import decode  # noqa: E402
import losstag  # noqa: E402
import matchrun  # noqa: E402

MAPS = ["senja", "fano", "tjorn", "heimaey", "samso", "dovre", "hallands", "lofoten"]
games = []
for m in MAPS:
    games.append({"a": "bots/v4d", "b": "bots/starter", "map": m, "seed": 1})
    games.append({"a": "bots/starter", "b": "bots/v4d", "map": m, "seed": 1})
fails = 0
for o in matchrun.run_games(games):
    g = o["game"]
    print("$ " + o["cmd"])
    if o["exit"] != 0 or o["result"] is None:
        print("EXIT %s" % o["exit"])
        fails += 1
        continue
    us = "A" if g["a"] == "bots/v4d" else "B"
    D = decode.decode(o["replay"], True)
    rows = D["rounds"]
    fv = next((r for r, row in enumerate(rows) if row[us].get("voltium_collected", 0) > 0), None)
    v140 = next((r for r, row in enumerate(rows) if row[us].get("voltium_collected", 0) >= 140), None)
    st = losstag.strike_series(losstag.read_comm(o["replay"], us), "v3")
    print("  map=%s us=%s rounds=%d first_voltium_collected=r%s voltium_collected>=140=r%s strike go=%s place=%s fire=%s" % (
        g["map"], us, len(rows), fv, v140, st["go"], st["place"], st["fire"]))
print("failed commands: %d" % fails)
