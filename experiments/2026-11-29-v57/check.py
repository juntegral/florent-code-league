"""v57 safety and identification check (docs/build-v57-2026-11-29.md).

For every rotation map: v57 vs v56 (v57 seat A), v56 vs v57 (v57 seat B) and the reference v56 vs v56, seed 1, --tle 10,
at most 3 games at a time. Per v57 game: the json result against the reference (identical = the same winner, turns, Ti,
units, buildings), the `mapid` / `mapid-u` stdout marks (identified = the core names the map by round 2 and its terrain
code equals the offline one; units = the names and sources of the other units' marks) of the v57 team (decoded from the replay), V3 summary lines of the
v57 team on stderr (debug.report: the fano example override), errors (the V3 lines of a v57log vs v56 game, v57log seat A: max per unit,
summed; Tracebacks on stderr / stdout), TLE (tled turns of the replay, over10 of the v57log game), max turn us.
Replays stay in the scratch folder.
  python3 -I experiments/2026-11-29-v57/check.py UPDIR SCRATCH [map ...]"""
import collections
import concurrent.futures as cf
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
ROT = ("aland andoya dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn "
       "varanger").split()
KEYS = ("winner", "turns", "win_condition", "a_titanium", "a_titanium_collected", "b_titanium", "b_titanium_collected",
        "a_units", "a_buildings", "b_units", "b_buildings")


def game(up, scr, a, b, m):
    tag = "%s_%s_%s" % (m, a, b)
    rep = os.path.join(scr, tag + ".rep")
    p = subprocess.run([FCODE, "run", os.path.join(up, a), os.path.join(up, b), os.path.join(MAPS, m + ".map26"),
                        "--seed", "1", "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True,
                       timeout=900)
    res = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 else {"exit": p.returncode}
    return tag, res, p.stderr, rep


def v3_lines(err, team):
    out = []
    for line in err.splitlines():
        if line.startswith("V3 "):
            d = json.loads(line[3:])
            if d["team"] == team:
                out.append(d)
    return out


def main():
    up, scr = sys.argv[1], sys.argv[2]
    maps = sys.argv[3:] or ROT
    jobs = []
    for m in maps:
        jobs += [("v57", "v56", m), ("v56", "v57", m), ("v56", "v56", m), ("v57log", "v56", m)]
    with cf.ThreadPoolExecutor(3) as ex:
        res = {}
        for tag, r, err, rep in ex.map(lambda j: game(up, scr, *j), jobs):
            res[tag] = (r, err, rep)
    bad = 0
    ok_id = 0
    for m in maps:
        ref = res["%s_v56_v56" % m][0]
        for a, b, seat in (("v57", "v56", "A"), ("v56", "v57", "B")):
            r, err, rep = res["%s_%s_%s" % (m, a, b)]
            ov = decode.overlays(rep)
            team = ov["team"]
            marks = [(t, txt.splitlines()[0].strip()) for t, i, txt in ov["stdout"] if team.get(i) == seat and txt.startswith("mapid")]
            dec = decode.decode(rep)["result"]
            errs = [txt[:80] for t, i, txt in ov["stdout"] if team.get(i) == seat and ("Traceback" in txt or "Error" in txt)]
            errs += [x for x in err.splitlines() if "Traceback" in x]
            v3 = v3_lines(err, seat)
            lr, lerr, lrep = res["%s_v57log_v56" % m]
            v3log = v3_lines(lerr, "A")
            n_err = sum({d["id"]: d["errors"] for d in v3log}.values())
            over10 = dec["tle_turns"][seat] + sum(d["over10"] for d in v3log)
            mx = dec["max_exec_us"][seat]
            core = [t for t in marks if t[1].startswith("mapid ")]
            ident = core[0][1].split()[1] if core else None
            code = core[0][1].split("code=")[1].split()[0].split("/") if core else ("-", "+")
            units = collections.Counter(t[1].split(" r")[0][8:] for t in marks if t[1].startswith("mapid-u"))
            ok = ident == m and core[0][0] <= 2 and code[0] == code[1]
            ok_id += ok
            same = all(r.get(k) == ref.get(k) for k in KEYS)
            if not ok or errs or n_err or over10 or "exit" in r:
                bad += 1
            print("%-10s v57=%s id=%-10s r%s %s same_as_v56v56=%s winner=%s turns=%s v3_v57=%d err=%d over10=%d "
                  "stdout_err=%d max_us=%d units=%s" % (m, seat, ident, core[0][0] if core else "-", "OK" if ok else "WRONG",
                                              same, r.get("winner"), r.get("turns"), len(v3), n_err, over10, len(errs), mx,
                                              " ".join("%s:%d" % kv for kv in sorted(units.items()))))
            if core:
                print("    " + core[0][1])
    print("identified %d/%d, games with a problem %d" % (ok_id, 2 * len(maps), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
