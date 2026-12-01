#!/usr/bin/env python3
"""Puppet gauntlet: BOT against the puppet of every (top team, map, our seat) cell, in that cell's seat.

  python3 -I experiments/2026-11-30-gauntlet/run.py UPDIR BOT SCRATCH [--maps M ...] [--teams T ...] [--seats A B]
          [--seeds 1 ...] [--par 4] [--base v65] [--fid] [--no-bot] [--md OUT.md]

UPDIR: upload-shaped folders (experiments/2026-11-29-v37/mkup.py OUT --src bots/v15); BOT: the folder name to test.
Puppets (puppets/*.json.gz from mkpup.py) are built in SCRATCH/pup/<cell>/: a copy of UPDIR/<base> (its main.py becomes
real_main.py, the continued pressure after the script), pup_main.py as main.py and pup_cfg.json (script + map walls).
--fid also plays each cell's puppet against the version that lost the source game (built from git into SCRATCH/old/vNN
with mkup.py) and grades fidelity against the server game:
  close  = same winner and win type and, for a core kill, |dr| <= max(30, 20% of the server round); for r1000, the Ti margin
           (them - us) within max(1500, 30% of the server margin)
  winner = same winner only;  miss = otherwise.
Games: fcode run --tle 10 --json, replays to SCRATCH/rep/. One JSON line per game in SCRATCH/res.jsonl (appended), then
the cell table (W/L, our Ti / theirs, core-death round; puppet errors and our tracebacks / tle turns)."""
import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
# server version -> (code revision, mkup entry, recorded upload hash) from ops/our_versions.json
OLD = {46: ("47b62a9", "v60", None), 47: ("a64ee63", "v60", "6fb8dcc774b49def"), 48: ("2d39b55", "v60", "e8b23fb43347"),
       49: ("a3f067f", "v65", "970dec4c8544")}


def load_cells(a):
    cells = []
    pd = a.pupdir or os.path.join(HERE, "puppets")
    for n in sorted(os.listdir(pd)):
        if not n.endswith(".json.gz"):
            continue
        slug = n[:-8]
        team, m, seat = slug.rsplit("_", 2)
        if (a.teams and team not in a.teams) or (a.maps and m not in a.maps) or (a.seats and seat not in a.seats):
            continue
        cells.append((slug, json.loads(gzip.open(os.path.join(pd, n)).read())))
    return cells


def build_puppet(slug, sc, basedir, dst):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(HERE, "pup_main.py"), os.path.join(dst, "main.py"))
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    # v121: "mineaware" (v108) and "spikeaware" (v121) were not passed on before 2026-12-01 21:00 UTC: the v108 puppets
    # played without mine sense (docs/build-v121-samso-a-tf-stop-2026-12-01.md)
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "mineaware", "spikeaware") if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]  # v87 react: no counter-spike on an ore
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep},open(os.path.join(dst, "pup_cfg.json"), "w"), separators=(",", ":"))


def build_old(scr, ver):
    rev, ent, want = OLD[ver]
    out = os.path.join(scr, "old", "v%d" % ver)
    if not os.path.isdir(os.path.join(out, ent)):
        p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "experiments", "2026-11-29-v37", "mkup.py"), out, rev],
                           capture_output=True, text=True, cwd=ROOT)
        line = [l for l in p.stdout.splitlines() if l.startswith(ent + " ")]
        print("old v%d rev %s %s (recorded %s)" % (ver, rev, line[0].split()[-1] if line else p.stderr[-200:], want), flush=True)
    return os.path.join(out, ent)


def play(job):
    slug, sc, botdir, label, seed, scr = job
    pup = os.path.join(scr, "pup", slug)
    us = sc["seat"]
    a, b = (botdir, pup) if us == "A" else (pup, botdir)
    tag = "%s_%s_s%d" % (slug, label, seed)
    rep = os.path.join(scr, "rep", tag + ".replay26")
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, sc["map"] + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    try:
        res = json.loads(p.stdout)
    except ValueError:
        res = {"exit": p.returncode, "out": (p.stdout + p.stderr)[-300:]}
    th = "B" if us == "A" else "A"
    out = {"cell": slug, "bot": label, "seed": seed, "us": us, "winner": None, "turns": res.get("turns"),
           "cond": res.get("win_condition"), "ti_us": res.get("%s_titanium_collected" % us.lower()),
           "ti_them": res.get("%s_titanium_collected" % th.lower()), "exit": res.get("exit")}
    w = res.get("winner")
    out["winner"] = "us" if w == us else "them" if w == th else None
    pe = tb = tle = 0
    try:
        d = decode.decode(rep)
        for e in d["events"]:
            if e[1] == "tle" and e[3] == us:
                tle += 1
            if e[1] in ("stdout", "stdout_error"):
                if e[3] == us and "Traceback" in e[5]:
                    tb += 1
                if e[3] == th:
                    pe += e[5].count("pup err")
        out["core_hp_end"] = d["rounds"][-1][us]["core_hp"]
        out["st_us"], out["st_them"] = res.get("%s_titanium" % us.lower()), res.get("%s_titanium" % th.lower())
        try:
            dl = decode.decode(rep, with_entities=True)["lifetimes"]
            dl = dl.values() if isinstance(dl, dict) else dl
            T = res.get("turns")
            out["hv_us"], out["hv_them"] = [sum(1 for L in dl if L["team"] == t and L["kind"] == "harvester"
                                                and (L["died"] is None or L["died"] > T)) for t in (us, th)]
        except Exception:  # noqa: BLE001
            pass
        hit = [e[0] for e in d["events"] if e[1] == "damage" and e[3] == us and e[4] == "core"]
        out["first_core_hit"] = hit[0] if hit else None
    except Exception as ex:  # noqa: BLE001
        out["decode_err"] = str(ex)[:80]
    out.update({"pup_err": pe, "our_tb": tb, "our_tle": tle})
    return out


def grade(srv, loc):
    if loc is None:
        return "-"
    if loc["winner"] != srv["winner"]:
        return "miss"
    if srv["cond"] == "core_destroyed":
        ok = loc["cond"] == "core_destroyed" and abs(loc["turns"] - srv["turns"]) <= max(30, 0.2 * srv["turns"])
    else:
        ms, ml = srv["ti_them"] - srv["ti_us"], (loc["ti_them"] or 0) - (loc["ti_us"] or 0)
        ok = loc["cond"] != "core_destroyed" and abs(ml - ms) <= max(1500, 0.3 * abs(ms))
    return "close" if ok else "winner"


def fmt(g):
    if g is None:
        return "-"
    w = {"us": "W", "them": "L"}.get(g["winner"], "D")
    k = "r%d" % g["turns"] if g["cond"] == "core_destroyed" else "r%d %s" % (g["turns"] or 0, (g["cond"] or "?")[:6])
    return "%s %s Ti %s/%s" % (w, k, g["ti_us"], g["ti_them"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("updir")
    ap.add_argument("bot")
    ap.add_argument("scratch")
    ap.add_argument("--maps", nargs="*")
    ap.add_argument("--teams", nargs="*")
    ap.add_argument("--seats", nargs="*")
    ap.add_argument("--seeds", nargs="*", type=int, default=[1])
    ap.add_argument("--par", type=int, default=4)
    ap.add_argument("--base", default="v65")
    ap.add_argument("--fid", action="store_true")
    ap.add_argument("--no-bot", action="store_true")
    ap.add_argument("--md")
    ap.add_argument("--pupdir", help="puppet folder (default puppets/ here)")
    a = ap.parse_args()
    scr = os.path.abspath(a.scratch)
    for d in ("pup", "rep"):
        os.makedirs(os.path.join(scr, d), exist_ok=True)
    base = os.path.join(a.updir, a.base if os.path.isdir(os.path.join(a.updir, a.base)) else a.bot)
    cells = load_cells(a)
    for slug, sc in cells:
        build_puppet(slug, sc, base, os.path.join(scr, "pup", slug))
    jobs = []
    for slug, sc in cells:
        for seed in a.seeds:
            if not a.no_bot:
                jobs.append((slug, sc, os.path.abspath(os.path.join(a.updir, a.bot)), a.bot, seed, scr))
            if a.fid:
                jobs.append((slug, sc, build_old(scr, sc["version"]), "v%d" % sc["version"], seed, scr))
    print("cells %d games %d base %s" % (len(cells), len(jobs), base), flush=True)
    res = {}
    with open(os.path.join(scr, "res.jsonl"), "a") as f, ThreadPoolExecutor(a.par) as ex:
        for g in ex.map(play, jobs):
            f.write(json.dumps(g) + "\n")
            f.flush()
            res[(g["cell"], g["bot"], g["seed"])] = g
            print(json.dumps(g), flush=True)
    rows = ["| 칸 | 원판 | 서버 (v원판) | 로컬 v원판 대 인형 | 충실도 | %s 대 인형 | 인형 오류 / 우리 TB·TLE |" % a.bot,
            "|---|---|---|---|---|---|---|"]
    nf = {"close": 0, "winner": 0, "miss": 0}
    for slug, sc in cells:
        for seed in a.seeds:
            srv = sc["server"]
            srv_g = dict(srv, ti_us=srv["ti_us"], ti_them=srv["ti_them"])
            loc = res.get((slug, "v%d" % sc["version"], seed))
            mine = res.get((slug, a.bot, seed))
            gr = grade(srv, loc) if a.fid else "-"
            if gr in nf:
                nf[gr] += 1
            errs = "/".join(str(x) for x in ((mine or loc or {}).get("pup_err"), (mine or {}).get("our_tb"), (mine or {}).get("our_tle")))
            rows.append("| %s s%d | v%d %s | %s | %s | %s | %s | %s |" % (slug, seed, sc["version"], sc["src"], fmt(srv_g), fmt(loc),
                                                                     gr, fmt(mine), errs))
    tab = "\n".join(rows)
    if a.fid:
        tab += "\n\n충실도: close %d, winner %d, miss %d (칸 %d)" % (nf["close"], nf["winner"], nf["miss"], sum(nf.values()))
    if not a.no_bot:
        lost = sorted([(res[(s, a.bot, sd)], s) for s, _ in cells for sd in a.seeds if (s, a.bot, sd) in res
                       and res[(s, a.bot, sd)]["winner"] != "us"], key=lambda x: (x[0]["cond"] != "core_destroyed", x[0]["turns"] or 0))
        tab += "\n\n%s 진 칸 %d / %d" % (a.bot, len(lost), len([1 for s, _ in cells for sd in a.seeds if (s, a.bot, sd) in res]))
    print(tab)
    if a.md:
        open(a.md, "w").write(tab + "\n")


main()
