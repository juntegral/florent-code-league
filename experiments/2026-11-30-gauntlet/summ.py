"""Cell summary of a gauntlet run (run.py's SCRATCH/res.jsonl): per cell the server game, the fidelity grade per seed (the
losing version against the puppet), BOT's results per seed, and the ranked list of cells BOT loses.
  python3 -I summ.py RES.jsonl BOT [--md OUT.md]"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
res, bot = sys.argv[1], sys.argv[2]
md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
G = {}
for line in open(res):
    g = json.loads(line)
    G[(g["cell"], g["bot"], g["seed"])] = g  # the last run of a (cell, bot, seed) counts


def grade(srv, loc):
    if loc["winner"] != srv["winner"]:
        return "miss"
    if srv["cond"] == "core_destroyed":
        ok = loc["cond"] == "core_destroyed" and abs(loc["turns"] - srv["turns"]) <= max(30, 0.2 * srv["turns"])
    else:
        ms, ml = srv["ti_them"] - srv["ti_us"], (loc["ti_them"] or 0) - (loc["ti_us"] or 0)
        ok = loc["cond"] != "core_destroyed" and abs(ml - ms) <= max(1500, 0.3 * abs(ms))
    return "close" if ok else "winner"


def short(g):
    w = {"us": "W", "them": "L"}.get(g["winner"], "D")
    return "%s r%d %s/%s" % (w, g["turns"] or 0, g["ti_us"], g["ti_them"]) + ("" if g["cond"] == "core_destroyed" else "Ti")


cells = {}
for n in sorted(os.listdir(os.path.join(HERE, "puppets"))):
    if n.endswith(".json.gz"):
        cells[n[:-8]] = json.loads(gzip.open(os.path.join(HERE, "puppets", n)).read())
seeds = sorted({k[2] for k in G})
out = ["| 칸 | 원판 | 서버 | 충실도 (씨앗별) | 원판 대 인형 | %s 대 인형 |" % bot, "|---|---|---|---|---|---|"]
fid = {"close": 0, "winner": 0, "miss": 0}
cellfid = {}
lose = []
for c, sc in cells.items():
    srv = sc["server"]
    gr, old, mine = [], [], []
    for s in seeds:
        o = G.get((c, "v%d" % sc["version"], s))
        m = G.get((c, bot, s))
        if o:
            x = grade(srv, o)
            gr.append(x)
            fid[x] += 1
            old.append(short(o))
        if m:
            mine.append(short(m))
    cellfid[c] = gr
    ms = [G[(c, bot, s)] for s in seeds if (c, bot, s) in G]
    nl = sum(1 for m in ms if m["winner"] != "us")
    if nl:
        core = [m["turns"] for m in ms if m["winner"] == "them" and m["cond"] == "core_destroyed"]
        marg = [(m["ti_them"] or 0) - (m["ti_us"] or 0) for m in ms if m["winner"] != "us"]
        lose.append((nl, min(core) if core else 9999, max(marg), c))
    out.append("| %s | v%d %s | %s | %s | %s | %s |" % (c, sc["version"], sc["src"], short(dict(srv, winner=srv["winner"])),
                                                    " ".join(gr) or "-", ", ".join(old) or "-", ", ".join(mine) or "-"))
n = sum(fid.values())
cellok = sum(1 for g in cellfid.values() if g and all(x != "miss" for x in g))
head = ["충실도(판): close %d, winner %d, miss %d / %d — 승자를 맞힘 %d%% (close %d%%). 두 씨앗 모두 승자를 맞힌 칸 %d / %d." % (
    fid["close"], fid["winner"], fid["miss"], n, round(100 * (fid["close"] + fid["winner"]) / max(1, n)),
    round(100 * fid["close"] / max(1, n)), cellok, len(cellfid))]
ms_all = [G[k] for k in G if k[1] == bot]
head.append("%s 대 인형: %d판 중 %d승 (진 칸 %d / %d)." % (bot, len(ms_all), sum(1 for m in ms_all if m["winner"] == "us"),
                                                         len(lose), len(cells)))
rank = ["| 순위 | 칸 | 진 씨앗 | 가장 이른 코어 파괴 | 가장 큰 Ti 차(그들−우리) | 충실도 |", "|---|---|---|---|---|---|"]
for i, (nl, core, marg, c) in enumerate(sorted(lose, key=lambda x: (-x[0], x[1], -x[2])), 1):
    rank.append("| %d | %s | %d/%d | %s | %d | %s |" % (i, c, nl, len(seeds), "r%d" % core if core < 9999 else "-", marg,
                                                    " ".join(cellfid[c]) or "-"))
txt = "\n".join(head) + "\n\n" + "\n".join(out) + "\n\n" + "\n".join(rank) + "\n"
print(txt)
if md:
    open(md, "w").write(txt)
