#!/usr/bin/env python3
"""Supplement to anatomy.py (same definitions of our half / spike reach). Per game:
  them harvesters placed in our half (count, first round); of them on a tile where OUR harvester stood earlier;
  them spikes in our half: Chebyshev distance to our core block at placement (<=3 counted);
  them builder-rounds in our half (end of round, summed);
  our titanium_collected: last round it rose (plateau start) and value; theirs at that round and at the end.
Counts only."""
import json, sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
import decode  # noqa: E402

def run(path, us):
    them = "B" if us == "A" else "A"
    d = decode.decode(path)
    cores = {c["team"]: c["pos"] for c in d["header"]["cores"]}
    cc = {t: (p[0] + 0.5, p[1] + 0.5) for t, p in cores.items()}
    def our_half(x, y):
        return abs(x-cc[us][0])+abs(y-cc[us][1]) < abs(x-cc[them][0])+abs(y-cc[them][1])
    def cheb_core(x, y):
        c = cores[us]; return max(max(c[0]-x, 0, x-(c[0]+1)), max(c[1]-y, 0, y-(c[1]+1)))
    our_harv_tiles = set(); th_harv = []; th_harv_on_ours = 0; sp_core = []
    for e in d["events"]:
        if e[1] != "place": continue
        r, _, i, t, k, x, y = e[:7]
        if t == us and k == "harvester": our_harv_tiles.add((x, y))
        if t == them and k == "harvester" and our_half(x, y):
            th_harv.append(r); th_harv_on_ours += (x, y) in our_harv_tiles
        if t == them and k == "spike" and our_half(x, y): sp_core.append(cheb_core(x, y))
    rows = d["rounds"]
    key = us; tk = them
    tc = [row[key]["titanium_collected"] for row in rows]
    last_rise = max((i for i in range(1, len(tc)) if tc[i] > tc[i-1]), default=None)
    return dict(them_harv_our_half=len(th_harv), them_harv_first=th_harv[0] if th_harv else None,
                them_harv_on_our_old_tile=th_harv_on_ours, them_spike_core_cheb=sorted(sp_core),
                them_spike_within3_of_core=sum(1 for v in sp_core if v <= 3),
                our_ti_last_rise=last_rise, our_ti_final=tc[-1],
                them_ti_at_our_last_rise=rows[last_rise][tk]["titanium_collected"] if last_rise else None,
                them_ti_final=rows[-1][tk]["titanium_collected"])

G = json.load(open("games.json")); res = {}
for g in G:
    k = f"{g['match_id'][:8]}_{g['game']}"; a = run(g["replay"], g["seat"]); res[k] = a
    print(k, g["map"], "WIN" if g["we_won"] else "loss", json.dumps(a))
json.dump(res, open("anatomy2.json", "w"), indent=1)
