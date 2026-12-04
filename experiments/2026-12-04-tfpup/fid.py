#!/usr/bin/env python3
"""Fidelity of the TF puppets in one run_tf.py OUTDIR: per game the puppet's Ti collected against TF's server Ti
collected (script "srvcurve") at r100 / r200 / r300 / r500 / r1000, only at rounds both games reached (the server game
and the local one: after the server game's last round the puppet's core is the base bot, not TF), as local/server and
the ratio at the last common checkpoint; plus the puppet's marks: builds skipped (eco = conveyor / harvester / splitter,
blocked tile), spawns late (rounds, sum), throws that found no builder ("nothrow").
  python3 -I experiments/2026-12-04-tfpup/fid.py OUTDIR [--pupdir DIR]"""
import gzip
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

CK = (100, 200, 300, 500, 1000)
out = sys.argv[1]
pd = sys.argv[sys.argv.index("--pupdir") + 1] if "--pupdir" in sys.argv else os.path.join(HERE, "puppets")
seen = {}
for l in open(os.path.join(out, "res.jsonl")):
    d = json.loads(l)
    seen[(d["bot"], d["pup"], d["seed"])] = d
for (bot, slug, seed), d in sorted(seen.items(), key=lambda kv: kv[0][1]):
    if d.get("fail"):
        continue
    sc = json.loads(gzip.open(os.path.join(pd, slug + ".json.gz")).read())
    rep = os.path.join(out, "rep", "%s_%s_%d.replay26" % (os.path.basename(bot.rstrip("/")), slug, seed))
    dd = decode.decode(rep)
    o = "B" if d["seat"] == "A" else "A"
    T = len(dd["rounds"])
    cur = sc["srvcurve"]
    S = (len(cur) - 1) * 10
    cells, last = [], None
    for r in CK:
        if r <= min(d["turns"], sc["server"]["turns"]):
            lv = dd["rounds"][min(r, T - 1)][o].get("titanium_collected")
            sv = cur[r // 10] if r <= S else sc["srvti"][str(r)][0] if str(r) in sc["srvti"] else cur[-1]
            cells.append("%d:%s/%s" % (r, lv, sv))
            last = (lv, sv)
        else:
            cells.append("%d:-" % r)
    m = {"skip": 0, "skipeco": 0, "late": 0, "latesum": 0, "nothrow": 0}
    for e in dd["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == o:
            for k in re.findall(r"pup skip r\d+ (\w+)", e[5]):
                m["skip"] += 1
                m["skipeco"] += k in ("conveyor", "harvester", "splitter")
            for k in re.findall(r"pup spawn r\d+ i=\d+ late (\d+)", e[5]):
                m["late"] += 1
                m["latesum"] += int(k)
            m["nothrow"] += e[5].count("pup nothrow")
    ratio = "%.2f" % (last[0] / last[1]) if last and last[1] else "-"
    print("%-17s %-6s %s ratio %s | skip %d (eco %d) late %d (%d r) nothrow %d | local %s r%s" % (
        slug, os.path.basename(bot.rstrip("/")), " ".join(cells), ratio, m["skip"], m["skipeco"], m["late"], m["latesum"],
        m["nothrow"], "W" if d["win"] else "L", d["turns"]))
