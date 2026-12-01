"""v100u (docs/build-v100-senja-a-tf-2026-12-01.md, v100u section): TF's newest varanger seat-B order (server v78 matches
1b4483b5 g2 and 5c790319 g4, our seat A lost both on titanium_collected 64,440 v 64,470; the two games' TF orders are the
same). Same pipeline as experiments/2026-12-01-v100t-tf-seatb/ev100t.py (extract_sched.py B -> make_data.py ->
add_removes -> fix_order), candidates played in their seat against an idle bot, end tuple (collected Ti, harvesters,
stored Ti). The base is the active build (v78 = v100t); a candidate replaces that seat in race_sched_v100t.py's copy.
Candidates per seat: cur (v100t's order), tf (the new TF order: seat B as is, seat A its point mirror), and hybrids that
mix builder orders of the two (see HYB). Best per seat (lexicographic; a tie keeps cur) goes to race_sched_v100u.py.
  python3 -I ev100u.py BASE SCR DATA.py REMOVES.json [--only CAND,...] [--write]
DATA.py: make_data.py output of the TF seat-B extraction; REMOVES.json: the replay's "remove" events (decode.py), saved
before the replay was deleted."""
import copy, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v100t-tf-seatb"))
import decode  # noqa: E402,F401
from race_sched_v100t import SCHEDS_V100T  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = os.path.join(ROOT, "maps")
M = "varanger"
CORES = {"A": (2, 2), "B": (32, 32)}
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"


def _ev100t():
    """mirror_seat / add_removes / fix_order of ev100t.py without running its main()."""
    src = open(os.path.join(ROOT, "experiments", "2026-12-01-v100t-tf-seatb", "ev100t.py")).read()
    src = src.replace("\nmain()\n", "\n")
    g = {"__file__": os.path.join(ROOT, "experiments", "2026-12-01-v100t-tf-seatb", "ev100t.py")}
    exec(compile(src, "ev100t.py", "exec"), g)
    return g


E = _ev100t()


def hybrid(new, old, take_old):
    """new's order with the builders in take_old from old (ops, spawn and death)."""
    s = copy.deepcopy(new)
    s["spawns"], s["deaths"] = list(s["spawns"]), list(s["deaths"])
    for k in take_old:
        s["ops"][k] = list(old["ops"][k])
        s["spawns"][k] = old["spawns"][k]
        s["deaths"][k] = old["deaths"][k]
    s["src"] = new["src"] + " + builders %s of v100t" % (sorted(take_old),)
    return s


RAW = os.path.join(HERE, "res", "tf_seatb_extract.json")    # extract_sched.py B of the server replay (var1)


def restore_last_step(seat, rawf):
    """make_data.py cuts a builder's steps after its last build / destroy, and sorts a round's destroy before its step;
    on varanger TF's builder 1 steps (25,33) -> (25,32) at r103 and removes (25,33) behind it before it dies (r103), so
    the cut step is the one that makes the destroy possible. Put back the extraction's steps of the last op's round."""
    raw = json.load(open(rawf))["sched"]
    added = []
    for k, ops in seat["ops"].items():
        if not ops:
            continue
        r = ops[-1][1]
        have = {(o[1], o[2], o[3]) for o in ops if o[0] == "m"}
        for a in raw.get(str(k), []):
            if a[0] == r and a[1] == "m" and (a[0], a[2], a[3]) not in have:
                seat["ops"][k] = list(seat["ops"][k]) + [("m", a[0], a[2], a[3])]
                added.append((k, a[0], a[2], a[3]))
    return added


def shift_second(tf, d, b3=3, b4=4, r_sw=909):
    """The second pulse site d rounds earlier: TF spawns builder 4 at r894, lays (33,34)..(27,35) and pulses (27,34)
    r909-971 while builder 3 swaps (27,33) to a splitter at r909 (pulse (28,34) r85-908, r910-995). Here builder 4's spawn
    and its ops before r_sw move d rounds earlier, its pulse starts at r_sw - d (same end), and builder 3's swap (the
    end of its first pulse, the swap ops, the start of its second pulse) moves d rounds earlier. The rest is TF's."""
    s = copy.deepcopy(tf)
    s["spawns"] = list(s["spawns"])
    r0, x0, y0 = s["spawns"][b4]
    s["spawns"][b4] = (r0 - d, x0, y0)
    o4 = []
    for o in s["ops"][b4]:
        if o[0] == "p" and o[1] == r_sw:
            o4.append(("p", r_sw - d) + tuple(o[2:]))
        elif o[1] < r_sw:
            o4.append((o[0], o[1] - d) + tuple(o[2:]))
        else:
            o4.append(o)
    s["ops"][b4] = o4
    o3 = []
    for o in s["ops"][b3]:
        if o[0] == "p" and o[2] == r_sw - 1:
            o3.append(("p", o[1], r_sw - 1 - d) + tuple(o[3:]))
        elif o[0] == "p" and o[1] == r_sw + 1:
            o3.append(("p", r_sw + 1 - d) + tuple(o[2:]))
        elif o[1] == r_sw:
            o3.append((o[0], r_sw - d) + tuple(o[2:]))
        else:
            o3.append(o)
    s["ops"][b3] = o3
    s["src"] = tf["src"] + " (second pulse site %d rounds earlier)" % d
    return s


def pulse_on(tf, keep, b4=4, r_end=971, last=999):
    """TF's builder 4 ends its (27,34) pulse at r971 with ~200 Ti stored, walks r973-993 to (14,27) and builds four
    harvesters r994-999 (second tiebreak only; stored ends 253 unspent). Here it stays: after r_end it pulses (27,34)
    with the budgeted op ("q", r0, r1, x, y, keep: destroy + rebuild only when the stock keeps `keep` after paying) to
    `last`, turning the end stock and the four harvesters' cost into pulses (first tiebreak, collected Ti)."""
    s = copy.deepcopy(tf)
    o4, x, y = [], None, None
    for o in s["ops"][b4]:
        if o[0] == "p" and o[2] == r_end:
            o4.append(o)
            x, y = o[3], o[4]
            break
        o4.append(o)
    o4.append(("q", r_end + 1, last, x, y, keep))
    s["ops"][b4] = o4
    s["src"] = tf["src"] + " (builder 4 pulses (%d,%d) to r%d, keep %d)" % (x, y, last, keep)
    return s


def pulse_cut(tf, k, b=4, r_end=971):
    """Builder b's pulse ends k rounds before r_end (the rest of its order unchanged: it waits, then walks as TF). With
    b=3 the r910-995 pulse of (28,34) is cut instead (r_end=995)."""
    s = copy.deepcopy(tf)
    s["ops"][b] = [("p", o[1], r_end - k) + tuple(o[3:]) if o[0] == "p" and o[2] == r_end else o for o in s["ops"][b]]
    s["src"] = tf["src"] + " (builder %d pulse ends r%d)" % (b, r_end - k)
    return s


def pulse_ext(tf, k, b=3, r_end=995, keep_d=True):
    """Builder b's (28,34) pulse goes on k rounds past r_end (TF: r995, then (27,33) removed r996 and death r996); the
    removal and the death move k rounds later (keep_d False: no removal). The pulse-cut probe (t1/u1: one pulse fewer
    = -10 collected, +61 stored) says a late pulse still reaches the core, and TF ends with 253 stored unspent."""
    s = copy.deepcopy(tf)
    out = []
    for o in s["ops"][b]:
        if o[0] == "p" and o[2] == r_end:
            out.append(("p", o[1], r_end + k) + tuple(o[3:]))
        elif o[0] == "d" and o[1] == r_end + 1:
            if keep_d:
                out.append(("d", r_end + 1 + k) + tuple(o[2:]))
        else:
            out.append(o)
    s["ops"][b] = out
    s["deaths"] = list(s["deaths"])
    if s["deaths"][b] is not None:
        s["deaths"][b] = s["deaths"][b] + k if s["deaths"][b] + k <= 999 else None
    s["src"] = tf["src"] + " (builder %d pulse to r%d%s)" % (b, r_end + k, "" if keep_d else ", no end removal")
    return s


def fix_destroys(seat):
    """A builder cannot destroy the building on its own tile (local r100: builder 1 on (23,34) failed d(23,34) and the
    order stalled). In a round with one step, a destroy goes after the step when its tile is the builder's tile before
    the step or is beside the step's tile only, and before it otherwise (the executor goes on with destroys after a
    step). Returns the (builder, round, tile) moved after the step."""
    moved = []
    for k, ops in seat["ops"].items():
        p = tuple(seat["spawns"][k][1:])
        out, i = [], 0
        ops = list(ops)
        while i < len(ops):
            r = ops[i][1]
            j = i
            while j < len(ops) and ops[j][1] == r:
                j += 1
            grp = ops[i:j]
            ms = [o for o in grp if o[0] == "m"]
            if len(ms) == 1:
                q = (ms[0][2], ms[0][3])
                adj = lambda a, t: abs(a[0] - t[0]) + abs(a[1] - t[1]) == 1
                after = [o for o in grp if o[0] == "d" and (not adj(p, (o[2], o[3]))) and adj(q, (o[2], o[3]))]
                if after:
                    grp = [o for o in grp if o not in after]
                    mi = grp.index(ms[0]) + 1
                    grp = grp[:mi] + after + grp[mi:]
                    moved += [(k, r, (o[2], o[3])) for o in after]
            for o in grp:
                if o[0] == "m":
                    p = (o[2], o[3])
            out += grp
            i = j
        seat["ops"][k] = out
    return moved


def play(base, scr, seat_name, seat, tag, seed=1):
    sc = copy.deepcopy(SCHEDS_V100T)
    sc[M][CORES[seat_name]] = seat
    d = os.path.join(scr, "c", tag)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    open(os.path.join(d, "race_sched_v100t.py"), "w").write("SCHEDS_V100T = %r\n" % (sc,))
    idle = os.path.join(scr, "idle")
    rep = os.path.join(scr, tag + ".replay26")
    a, b = (d, idle) if seat_name == "A" else (idle, d)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, M + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    tb = sum(1 for x in (p.stderr + p.stdout).splitlines() if "Traceback" in x)
    dd = decode.decode(rep, with_entities=True)
    x = dd["rounds"][-1][seat_name]
    res = (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"])
    os.remove(rep)
    shutil.rmtree(d, ignore_errors=True)
    return {"map": M, "seat": seat_name, "cand": tag, "res": res, "tb": tb, "tle": dd["result"].get("tle_turns")}


def candidates(data, removes):
    g = {}
    exec(open(data).read(), g)
    cb = CORES["B"]
    tfb = dict(g["SCHEDS"][M][cb], src="v100u TF12-01 seatB varanger (v78 matches 1b4483b5 g2 / 5c790319 g4)")
    tfb["ops"] = dict(tfb["ops"])
    tf0 = copy.deepcopy(tfb)    # without the replay's unattributed removals (r100 (22,34) stops builder 1 locally)
    E["fix_order"](tf0)
    notes = ["%s seat B destroys added from the replay: %s" % (M, E["add_removes"](tfb, {"events": removes}, "B")),
             "%s seat B steps put first in their round: %s" % (M, E["fix_order"](tfb))]
    tf1 = copy.deepcopy(tfb)    # tf + destroys after the step where the builder's own tile blocks them
    notes.append("%s seat B (tf1) last-round steps restored from the extraction: %s" % (M, restore_last_step(tf1, RAW)))
    notes.append("%s seat B (tf1) destroys put after their round's step: %s" % (M, fix_destroys(tf1)))
    oldb = SCHEDS_V100T[M][cb]
    c = {("B", "cur"): oldb, ("B", "tf"): tfb, ("B", "tf0"): tf0, ("B", "tf1"): tf1}
    c[("B", "h1")] = hybrid(tf1, oldb, [1])   # v100t's builder 1 (dies r75: no r76-103 conveyors / splitter / removals)
    for dd in (1, 2, 3, 4, 8, 12, 16):
        c[("B", "s%d" % dd)] = shift_second(tf1, dd)
    for kp in (0, 40, 80):
        c[("B", "q%d" % kp)] = pulse_on(tf1, kp)
    for kk in (1, 2, 4, 8):
        c[("B", "t%d" % kk)] = pulse_cut(tf1, kk)
        c[("B", "u%d" % kk)] = pulse_cut(tf1, kk, b=3, r_end=995)
    for kk in (1, 2, 3, 4):
        c[("B", "w%d" % kk)] = pulse_ext(tf1, kk)
        c[("B", "x%d" % kk)] = pulse_ext(tf1, kk, keep_d=False)
    for (s, n), v in list(c.items()):
        c[("A", n)] = SCHEDS_V100T[M][CORES["A"]] if n == "cur" else E["mirror_seat"](v, M)
    return c, notes


def main():
    base, scr, data, remf = sys.argv[1:5]
    write = "--write" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    os.makedirs(os.path.join(scr, "idle"), exist_ok=True)
    open(os.path.join(scr, "idle", "main.py"), "w").write(IDLE)
    cands, notes = candidates(data, json.load(open(remf)))
    for n in notes:
        print(n)
    seats = sys.argv[sys.argv.index("--seats") + 1] if "--seats" in sys.argv else "AB"
    keys = sorted(k for k in cands if (only is None or k[1] in only) and k[0] in seats)
    if "--from" in sys.argv:   # re-read the result lines of an earlier run (res/ev.txt) instead of playing again
        res = [json.loads(x) for x in open(sys.argv[sys.argv.index("--from") + 1]) if x.startswith("{")]
        res = [r for r in res if tuple(r["cand"].split("_")) in keys]
    else:
        with ThreadPoolExecutor(2) as ex:      # at most 2 parallel games (shared cores)
            res = list(ex.map(lambda k: play(base, scr, k[0], cands[k], "%s_%s" % k), keys))
    best = {}
    for r in res:
        print(json.dumps(r))
        s, n = r["cand"].split("_")
        key = (tuple(r["res"]), n == "cur")      # a tie keeps cur
        if s not in best or key > best[s][0]:
            best[s] = (key, n)
    print("best", {s: (v[1], v[0][0]) for s, v in sorted(best.items())})
    if write:
        # race_sched.py's SCHEDS.update is per map: the varanger entry keeps v100t's seats that did not change
        sc = {M: dict(SCHEDS_V100T[M])}
        sc[M].update({CORES[s]: cands[(s, n)] for s, (_, n) in sorted(best.items()) if n != "cur"})
        out = os.path.join(ROOT, "bots", "v15", "race_sched_v100u.py")
        head = ("v100u race orders (generated by experiments/2026-12-01-v100u-tf-varanger/ev100u.py, do not edit by hand).\n"
                "TF's newest varanger seat-B order (server v78 matches 1b4483b5 g2 / 5c790319 g4, our seat A lost on\n"
                "titanium_collected 64,440 v 64,470) and its point mirror, per seat the best against an idle bot: %s\n" % (
                    {s: (v[1], v[0][0]) for s, v in sorted(best.items())}) + "\n".join(notes))
        open(out, "w").write('"""%s"""\n\nSCHEDS_V100U = %r\n' % (head, sc))
        print("wrote", out, {m: sorted(v) for m, v in sc.items()})


if __name__ == "__main__":
    main()
