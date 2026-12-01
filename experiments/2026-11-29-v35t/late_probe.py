"""Late phase (r>=600) of the Ti-tiebreak losses of v32/v35 (same game set as tb_count.py): our pulses (harvester
destroyed and rebuilt on the same tile), alarm proxy (an enemy gunner/sentinel alive within the core's vision r2 36 of our
core, or our core losing HP), our idle stock. python3 -I late_probe.py > late_probe_log.txt"""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa
SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent"
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
rows = [r for r in rows if r.get("ver") in (32, 35) and r["cond"] == "titanium_collected" and r["result"] == 0]
seen = set()
for r in rows:
    assert r["map"] not in FORBID
    p = os.path.join(SCR, "replays", r["gid"] + ".replay26")
    if not os.path.exists(p) or r["gid"] in seen:
        continue
    seen.add(r["gid"])
    D = decode.decode(p, True)
    S = r["seat"]; E = "B" if S == "A" else "A"
    rd = D["rounds"]; N = len(rd)
    core = [l for l in D["lifetimes"] if l["kind"] == "core" and l["team"] == S][0]
    cx, cy = core["x"] + 0.5, core["y"] + 0.5
    tur = [l for l in D["lifetimes"] if l["team"] == E and l["kind"] in ("gunner", "sentinel")]
    def alarm_at(k):
        for l in tur:
            if l["born"] <= k and (l["died"] is None or l["died"] > k) and (l["x"] - cx) ** 2 + (l["y"] - cy) ** 2 <= 36:
                return True
        return rd[k][S]["dmg_taken"] > rd[k - 1][S]["dmg_taken"] if k > 0 else False
    al = [k for k in range(600, N) if alarm_at(k)]
    harv = [l for l in D["lifetimes"] if l["team"] == S and l["kind"] == "harvester"]
    hb = collections.Counter((l["x"], l["y"]) for l in harv if l["born"] >= 600)
    pulse_tiles = sum(1 for t, c in hb.items() if c >= 5)
    pulses = sum(c for t, c in hb.items() if c >= 5)
    first_p = min((l["born"] for l in harv if l["born"] >= 600 and hb[(l["x"], l["y"])] >= 5), default=None)
    gap6 = rd[min(600, N - 1)][E]["titanium_collected"] - rd[min(600, N - 1)][S]["titanium_collected"]
    gapE = rd[-1][E]["titanium_collected"] - rd[-1][S]["titanium_collected"]
    inc_us = (rd[-1][S]["titanium_collected"] - rd[min(600, N - 1)][S]["titanium_collected"]) / max(1, N - 600)
    inc_e = (rd[-1][E]["titanium_collected"] - rd[min(600, N - 1)][E]["titanium_collected"]) / max(1, N - 600)
    stock = [rd[k][S]["titanium"] for k in range(600, N, 50)]
    print("%s %-8s %-12s gap600=%5d gapEnd=%5d inc/rd us=%5.1f them=%5.1f alarm_rounds>=600=%3d first_alarm=%s pulse tiles=%d n=%d first=%s stock600..=%s" % (
        r["ver"], r["map"], r["opp"][:12], gap6, gapE, inc_us, inc_e, len(al), al[0] if al else None, pulse_tiles, pulses, first_p, stock))
