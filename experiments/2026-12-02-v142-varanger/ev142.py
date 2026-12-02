"""v142 (docs/build-v142-varanger-tf-2026-12-02.md): TF's varanger order since 2026-12-01 23:26 UTC (server matches
4d4f8383 g2, a602e411 g3, 1dc6882e g3, 3a886a2a g1, 2a3e522d g6: TF seat B; c7172bb1 g7: TF seat A) ends 64,480 / 27 / 169
in both seats; our active order (race_sched_v100u) ends 64,470 / 28 / 253 (TF +10 collected).
Pipeline: extract_sched.py (v105 extractor) -> make_data.py -> res/tf_seat{a,b}_data.py; candidates are played in their
seat against an idle bot (the sides never meet on varanger, so this gives the server tuple), end tuple
(collected Ti, harvesters, stored Ti), judged lexicographically as the engine's r1000 tiebreak.
Each candidate runs as the switch would: a copy of BASE (an upload folder of bots/v15 with the v142 wiring) whose
race_sched_v142.py holds the candidate for that seat and whose mapcfg.py has the held line un-commented for that seat.
  python3 -I ev142.py BASE SCR [--only C1,C2] [--seats AB] [--curve [--diag]] [--write CAND_A,CAND_B] [S:name=spec ...]
(--diag with --curve: B_tf's per-round tuple against the server game res/server_rounds_4d4f8383_g2.json.)
Candidates (names; seat A plays the point mirror of the seat-B candidate unless named "own"):
  cur      the active v100u order (no race.alt line: the base itself)
  tf       TF's new seat-B order as extracted (seat A: point mirror)
  own      TF's own seat-A order (seat A only)
  others   see cands() (variants of tf)"""
import copy, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import decode  # noqa: E402
from race_sched_v100u import SCHEDS_V100U  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = os.path.join(ROOT, "maps")
M = "varanger"
CORES = {"A": (2, 2), "B": (32, 32)}
NX, NY = 35, 35
FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", None: None}
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"
HELD = 'MAPCFG["varanger@%d,%d"] = dict(MAPCFG.get("varanger@%d,%d", {}), **{"race.alt": "v142"})'
PAR = int(os.environ.get("PAR", "2"))


def held_line(seat):
    c = CORES[seat]
    return HELD % (c[0], c[1], c[0], c[1])


def mirror(seat):
    def op(o):
        o = tuple(o)
        if o[0] in ("m", "d"):
            return (o[0], o[1], NX - o[2], NY - o[3])
        if o[0] == "b":
            return ("b", o[1], o[2], NX - o[3], NY - o[4], FLIP[o[5]])
        return (o[0], o[1], o[2], NX - o[3], NY - o[4]) + tuple(o[5:])
    s = dict(seat)
    s["ops"] = {k: [op(o) for o in v] for k, v in seat["ops"].items()}
    s["spawns"] = [(r, NX - x, NY - y) for r, x, y in seat["spawns"]]
    s["src"] = seat["src"] + " (point mirror)"
    return s


def load(name, core):
    g = {}
    exec(open(os.path.join(HERE, "res", name)).read(), g)
    s = copy.deepcopy(g["SCHEDS"][M][core])
    s["ops"] = {k: [tuple(o) for o in v] for k, v in s["ops"].items()}
    return s


def tf_b():
    s = load("tf_seatb_data.py", CORES["B"])
    s["src"] = "v142 TF12-01 23:26Z seatB varanger (4d4f8383 g2 / a602e411 g3 / 1dc6882e g3 / 3a886a2a g1 / 2a3e522d g6)"
    return s


def tf_a():
    s = load("tf_seata_data.py", CORES["A"])
    s["src"] = "v142 TF12-01 23:26Z seatA varanger (c7172bb1 g7)"
    return s


# ---- variant builders (seat-B coordinates) ----------------------------------------------------------------------------

def with_ops(s, k, ops, note):
    t = copy.deepcopy(s)
    t["ops"][k] = list(ops)
    t["src"] = s["src"] + " | " + note
    return t


def pulses_of(ops, x, y):
    """the rounds of ('p', r0, r1, x, y) ops on (x, y)"""
    out = set()
    for o in ops:
        if o[0] == "p" and (o[3], o[4]) == (x, y):
            out |= set(range(o[1], o[2] + 1))
    return out


def set_pulses(ops, x, y, rounds):
    """replace the pulse ops on (x, y) by ranges over `rounds`, placed where the first one was"""
    rounds = sorted(rounds)
    rng = []
    for r in rounds:
        if rng and rng[-1][1] == r - 1:
            rng[-1][1] = r
        else:
            rng.append([r, r])
    new = [("p", a, b, x, y) for a, b in rng]
    out, put = [], False
    for o in ops:
        if o[0] == "p" and (o[3], o[4]) == (x, y):
            if not put:
                out += new
                put = True
            continue
        out.append(o)
    return sorted(out, key=lambda o: o[1]) if not put else _stable_by_round(out)


def _stable_by_round(ops):
    return sorted(ops, key=lambda o: o[1])      # sorted() is stable: a round's ops keep their order


def shift_after(ops, r_from, d):
    """every op of round >= r_from d rounds later (d < 0: earlier); pulse ranges move whole"""
    out = []
    for o in ops:
        if o[1] >= r_from:
            if o[0] == "p":
                out.append(("p", o[1] + d, o[2] + d) + tuple(o[3:]))
            else:
                out.append((o[0], o[1] + d) + tuple(o[2:]))
        else:
            out.append(o)
    return out


def _pulse_ops(txt, x, y):
    """"p905-968+q969-975k40+p975" -> [("p", 905, 968, x, y), ("q", 969, 975, x, y, 40), ("p", 975, 975, x, y)];
    "d969" a removal only, "b972" a build only"""
    out = []
    for part in txt.split("+"):
        if not part:
            continue
        kind, rest = part[0], part[1:]
        keep = None
        if "k" in rest:
            rest, keep = rest.split("k")
        a, b = (rest.split("-") + [None])[:2]
        a = int(a)
        b = int(b) if b else a
        if kind == "d":        # d969: remove the harvester (no rebuild that round)
            out.append(("d", a, x, y))
        elif kind == "b":      # b972: build the harvester (no removal first)
            out.append(("b", a, "harvester", x, y, None))
        else:
            out.append((kind, a, b, x, y) + ((int(keep or 0),) if kind == "q" else ()))
    return out


_TAIL = [("m", 989, 18, 30), ("m", 990, 18, 29), ("m", 991, 17, 29), ("m", 992, 16, 29), ("m", 993, 15, 29),
         ("m", 994, 15, 28), ("m", 995, 15, 27), ("b", 996, "harvester", 14, 27, None),
         ("b", 997, "harvester", 15, 26, None), ("m", 998, 15, 28), ("b", 999, "harvester", 15, 27, None)]
# builder 4's walk from (27,35) by column 20 instead of 19: it also removes (21,31) (the last stack that reaches the
# core leaves it r985, trace.py) and removes (20,31) a round earlier (w3), or stands on (20,31) (w2)
WALKS = {
    "w2": [("m", r, x, 35) for r, x in zip(range(976, 983), range(26, 19, -1))] + [
        ("m", 983, 20, 34), ("m", 984, 20, 33), ("m", 985, 20, 32), ("m", 986, 20, 31), ("d", 986, 21, 31),
        ("d", 986, 19, 31), ("m", 987, 19, 31), ("d", 987, 20, 31), ("d", 987, 19, 30), ("m", 988, 19, 30),
        ("d", 988, 18, 30)] + _TAIL,
    "w3": [("m", r, x, 35) for r, x in zip(range(976, 983), range(26, 19, -1))] + [
        ("m", 983, 20, 34), ("m", 984, 20, 33), ("m", 985, 20, 32), ("d", 985, 20, 31), ("m", 986, 20, 31),
        ("d", 986, 21, 31), ("d", 986, 19, 31), ("m", 987, 19, 31), ("d", 987, 19, 30), ("m", 988, 19, 30),
        ("d", 988, 18, 30)] + _TAIL,
}


def spec(txt):
    """a candidate from a spec "key=val;key=val" over TF's seat-B order:
      b4=<pulses>   builder 4's (27,34) pulse ops (see _pulse_ops), in place of TF's p905-968+p975
      walk=tf|cur|tfK  builder 4's walk and end harvesters: TF's (r976 on; tfK: K rounds earlier) or v100u's
                    (r973 on, four Voltium harvesters)
      b3=<pulses>   builder 3's (28,34) pulse ops from r906 on, in place of TF's p906-995
      b3end=keep|die  TF: builder 3 removes (27,33) and dies r996 ("keep": no removal, it lives)
      line=conv     builder 4's (28,35) is a conveyor east (TF: a splitter east, r901)
      sw3=none      builder 3 keeps (27,33) a conveyor (TF: removes it and builds a splitter east, r905)"""
    kv = dict(x.split("=", 1) for x in txt.split(";") if x)
    tf = tf_b()
    cur = SCHEDS_V100U[M][CORES["B"]]
    s = copy.deepcopy(tf)
    b4 = [o for o in tf["ops"][4] if o[1] <= 904]
    b4 += _pulse_ops(kv.get("b4", "p905-968+p975"), 27, 34)
    w = kv.get("walk", "tf")
    if w.startswith("tf"):
        k = int(w[2:] or 0)
        b4 += [(o[0], o[1] - k) + tuple(o[2:]) if o[0] == "m" or o[0] == "d" else o
               for o in tf["ops"][4] if o[1] >= 976]
    elif w == "cur":
        b4 += [o for o in cur["ops"][4] if o[1] >= 973]
    elif w in WALKS:
        b4 += WALKS[w]
    if kv.get("line") == "conv":
        b4 = [("b", o[1], "conveyor") + tuple(o[3:]) if o[:3] == ("b", 901, "splitter") else o for o in b4]
    s["ops"][4] = _stable_by_round(b4)
    b3 = [o for o in tf["ops"][3] if o[1] <= 905]
    if kv.get("sw3") == "none":
        b3 = [o for o in b3 if o[1] != 905]
    b3 += _pulse_ops(kv.get("b3", "p906-995"), 28, 34)
    if kv.get("b3end", "die") == "die":
        b3 += [("d", 996, 27, 33)]
    else:
        s["deaths"] = list(s["deaths"])
        s["deaths"][3] = None
    s["ops"][3] = b3
    s["src"] = tf["src"] + " | v142 " + txt
    return s


def cands():
    tf = tf_b()
    cur = SCHEDS_V100U[M][CORES["B"]]
    c = {"tf": tf}
    b4 = tf["ops"][4]
    P4 = pulses_of(b4, 27, 34)            # 905-968, 975
    P3 = pulses_of(tf["ops"][3], 28, 34)  # 85-904, 906-995
    # (a) builder 4's pulse set: fill one gap round (969-974), or drop one, keeping the walk
    for r in range(969, 975):
        c["g+%d" % r] = with_ops(tf, 4, set_pulses(b4, 27, 34, P4 | {r}), "b4 pulse +r%d" % r)
    for r in (968, 967, 966, 975):
        c["g-%d" % r] = with_ops(tf, 4, set_pulses(b4, 27, 34, P4 - {r}), "b4 pulse -r%d" % r)
    # (b) the r975 pulse moved to another gap round (and the walk unchanged)
    for r in range(969, 975):
        c["m975>%d" % r] = with_ops(tf, 4, set_pulses(b4, 27, 34, (P4 - {975}) | {r}), "b4 pulse r975 -> r%d" % r)
    # (c) the 4th Voltium harvester (14,26): builder 4's walk k rounds earlier (pulse r975 -> dropped / moved earlier)
    c["cur"] = cur
    for a in sys.argv:
        if a.startswith("S:"):          # S:name=spec  (spec(): "b4=...;walk=...;b3=...")
            n, t = a[2:].split("=", 1)
            c[n] = spec(t.replace(",", ";"))
    return c


# ---- play ----------------------------------------------------------------------------------------------------------

def play(base, scr, seat_name, sched, tag, seed=1, curve=False):
    d = os.path.join(scr, "c", tag)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    if sched is not None:
        sched = dict(sched, alt="v142")
        open(os.path.join(d, "race_sched_v142.py"), "w").write(
            '"""v142 candidate %s"""\n\nSCHEDS_V142 = %r\n' % (tag, {M: {CORES[seat_name]: sched}}))
        with open(os.path.join(d, "mapcfg.py"), "a") as f:
            f.write("\n" + held_line(seat_name) + "\n")
    idle = os.path.join(scr, "idle")
    rep = os.path.join(scr, tag + ".replay26")
    a, b = (d, idle) if seat_name == "A" else (idle, d)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, M + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    out = p.stderr + p.stdout
    tb = sum(1 for x in out.splitlines() if "Traceback" in x)
    dd = decode.decode(rep, with_entities=True)
    x = dd["rounds"][-1][seat_name]
    res = (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"])
    marks = [ln for o in decode.overlays(rep)["stdout"] for ln in o[2].splitlines()
             if ln.startswith(("race-alt", "race varanger core"))]
    row = {"map": M, "seat": seat_name, "cand": tag, "res": res, "tb": tb, "tle": dd["result"].get("tle_turns"),
           "marks": marks}
    if curve:
        row["curve"] = [[r[seat_name]["titanium_collected"], r[seat_name]["kinds"].get("harvester", 0),
                         r[seat_name]["titanium"]] for r in dd["rounds"]]
    os.remove(rep)
    shutil.rmtree(d, ignore_errors=True)
    return row


def main():
    base, scr = sys.argv[1:3]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    seats = sys.argv[sys.argv.index("--seats") + 1] if "--seats" in sys.argv else "AB"
    curve = "--curve" in sys.argv
    os.makedirs(os.path.join(scr, "idle"), exist_ok=True)
    open(os.path.join(scr, "idle", "main.py"), "w").write(IDLE)
    cb = cands()
    jobs = []
    for s in seats:
        for n, v in cb.items():
            if only is not None and n not in only:
                continue
            if n == "cur":
                jobs.append((s, n, None))
            else:
                jobs.append((s, n, v if s == "B" else mirror(v)))
        if s == "A" and (only is None or "own" in only):
            jobs.append(("A", "own", tf_a()))
    with ThreadPoolExecutor(PAR) as ex:
        res = list(ex.map(lambda j: play(base, scr, j[0], j[2], "%s_%s" % (j[0], j[1]), curve=curve), jobs))
    for r in res:
        if "--diag" in sys.argv and r["cand"] == "B_tf":
            # the reproduction against the server game (TF = seat B of 4d4f8383 g2): rounds whose tuple differs
            srv = json.load(open(os.path.join(HERE, "res", "server_rounds_4d4f8383_g2.json")))["rounds"]
            diff = [i for i, (a, b) in enumerate(zip(r["curve"], srv)) if tuple(a) != tuple(b[:3])]
            print("diag B_tf vs server 4d4f8383 g2: %d rounds compared, %d differ %s" % (len(srv), len(diff), diff[:10]))
        r.pop("curve", None)
        print(json.dumps(r))
    if "--write" in sys.argv:
        na, nb = sys.argv[sys.argv.index("--write") + 1].split(",")
        sa = dict(tf_a() if na == "own" else mirror(cb[na]), alt="v142")
        sb = dict(cb[nb], alt="v142")
        out = os.path.join(ROOT, "bots", "v15", "race_sched_v142.py")
        head = ("v142 race orders (generated by experiments/2026-12-02-v142-varanger/ev142.py --write %s,%s; do not edit by\n"
                "hand). varanger both seats: TF's order since 2026-12-01 23:26 UTC (server 64,480 / 27 / 169) with the v142\n"
                "change (docs/build-v142-varanger-tf-2026-12-02.md). Played only with race.alt \"v142\" (held mapcfg lines)."
                % (na, nb))
        open(out, "w").write('"""%s"""\n\nSCHEDS_V142 = %r\n' % (head, {M: {CORES["A"]: sa, CORES["B"]: sb}}))
        print("wrote", out)


if __name__ == "__main__":
    main()
