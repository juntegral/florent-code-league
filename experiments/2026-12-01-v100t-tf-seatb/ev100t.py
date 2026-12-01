"""v100t (docs/build-v100t-tf-seatb-orders-2026-12-01.md): TF's seat-B orders on inari / varanger (server match b2425190,
our v76 seat A lost both on titanium_stored: inari 73,240 v 73,253, varanger 236 v 248, same collected Ti / harvesters).
Per map and seat two candidates: TF's own order for that seat and the point mirror of TF's order for the other seat
(seat A: v93's TF seat-A order (server v70-v71) vs mirror of the new TF seat-B order; seat B: v93's mirror vs TF's own
seat-B order). Each is played in its seat against an idle bot (the race never meets the opponent on these maps) and the
end tuple (collected Ti, harvesters, stored Ti) is printed; the best per seat (lexicographic; a tie keeps v93's) goes to
bots/v15/race_sched_v100t.py with --write.
  python3 -I ev100t.py BASE SCR DATA.py inari:REPLAY varanger:REPLAY [--write]
DATA.py: make_data.py of extract_sched.py (team B) of those replays; REPLAY: the same server replays (TF = team B), for
the conveyor / splitter removals extract_sched.py does not attribute (mk93.py add_removes)."""
import copy, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import decode  # noqa: E402
from race_sched_v93 import SCHEDS_V93  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = os.path.join(ROOT, "maps")
MIRROR = {"inari": (43, 23), "varanger": (35, 35)}
CORES = {"inari": {"A": (2, 11), "B": (40, 11)}, "varanger": {"A": (2, 2), "B": (32, 32)}}
FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", None: None}
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"


def mirror_seat(seat, m):        # = experiments/2026-12-01-v93-tf-stored/mk93.py mirror_seat
    nx, ny = MIRROR[m]

    def op(o):
        o = tuple(o)
        if o[0] in ("m", "d"):
            return (o[0], o[1], nx - o[2], ny - o[3])
        if o[0] == "b":
            return ("b", o[1], o[2], nx - o[3], ny - o[4], FLIP[o[5]])
        return (o[0], o[1], o[2], nx - o[3], ny - o[4]) + tuple(o[5:])
    s = dict(seat)
    s["ops"] = {k: [op(o) for o in v] for k, v in seat["ops"].items()}
    s["spawns"] = [(r, nx - x, ny - y) for r, x, y in seat["spawns"]]
    s["src"] = seat["src"] + " (point mirror)"
    return s


def pos_at(seat, k, r):
    p = seat["spawns"][k][1:]
    for a in seat["ops"].get(k, []):
        if a[0] == "m" and a[1] < r:
            p = (a[2], a[3])
    return p


def add_removes(seat, d, team):  # = mk93.py add_removes (on a decoded replay)
    have = {(a[1], a[2], a[3]) for ops in seat["ops"].values() for a in ops if a[0] == "d"}
    added = []
    for e in d["events"]:
        if e[1] != "remove" or e[3] != team or e[4] not in ("conveyor", "splitter") or (e[0], e[5], e[6]) in have:
            continue
        r, x, y = e[0], e[5], e[6]
        for k, (sr, _, _) in enumerate(seat["spawns"]):
            dth = seat["deaths"][k]
            if sr > r or (dth is not None and dth < r):
                continue
            px, py = pos_at(seat, k, r)
            if abs(px - x) + abs(py - y) == 1:
                ops = list(seat["ops"][k])
                i = next((j for j, a in enumerate(ops) if a[1] >= r), len(ops))
                ops.insert(i, ("d", r, x, y))
                seat["ops"][k] = ops
                added.append((k, r, x, y))
                break
        else:
            added.append(("unplaced", r, x, y))
    return added


def fix_order(seat):
    """extract_sched.py lists a round's destroy before that round's step; on varanger TF's builder 4 steps (19,33) ->
    (19,32) and then removes (19,31) at r986 (server), and in the listed order it tried the removal from (19,33) (out of
    reach) and stopped there (local: harvesters 24, not TF's 27). In each round, a step goes first when some other op of
    that round is beside its tile (Manhattan 1) only from the step's tile (r988: the splitter (18,30) diagonal to
    (19,31) was not removed from there)."""
    moved = []
    for k, ops in seat["ops"].items():
        p = seat["spawns"][k][1:]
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
                tiles = [(o[2], o[3]) if o[0] == "d" else (o[3], o[4]) for o in grp if o[0] in ("d", "b")]
                far = lambda a, t: abs(a[0] - t[0]) + abs(a[1] - t[1]) > 1
                if any(far(p, t) and not far(q, t) for t in tiles) and grp[0][0] != "m":
                    grp = ms + [o for o in grp if o[0] != "m"]
                    moved.append((k, r))
            for o in grp:
                if o[0] == "m":
                    p = (o[2], o[3])
            out += grp
            i = j
        seat["ops"][k] = out
    return moved


def play(base, scr, m, seat_name, seat, tag):
    sc = copy.deepcopy(SCHEDS_V93)
    sc[m][CORES[m][seat_name]] = seat
    d = os.path.join(scr, "c", tag)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    open(os.path.join(d, "race_sched_v93.py"), "w").write("SCHEDS_V93 = %r\n" % (sc,))
    idle = os.path.join(scr, "idle")
    rep = os.path.join(scr, tag + ".replay26")
    a, b = (d, idle) if seat_name == "A" else (idle, d)
    p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", "1", "--tle", "10", "--json",
                        "--replay", rep], capture_output=True, text=True, timeout=1800)
    tb = sum(1 for x in (p.stderr + p.stdout).splitlines() if "Traceback" in x)
    dd = decode.decode(rep, with_entities=True)
    x = dd["rounds"][-1][seat_name]
    res = (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"])
    os.remove(rep)
    return {"map": m, "seat": seat_name, "cand": tag, "res": res, "tb": tb, "tle": dd["result"].get("tle_turns")}


def main():
    base, scr, data = sys.argv[1:4]
    reps = dict(a.split(":", 1) for a in sys.argv[4:] if ":" in a)
    write = "--write" in sys.argv
    os.makedirs(os.path.join(scr, "idle"), exist_ok=True)
    open(os.path.join(scr, "idle", "main.py"), "w").write(IDLE)
    g = {}
    exec(open(data).read(), g)
    cands, notes = {}, []
    for m in ("inari", "varanger"):
        cb = CORES[m]["B"]
        tfb = dict(g["SCHEDS"][m][cb], src="v100t TF12-01 seatB " + os.path.basename(str(g["SCHEDS"][m][cb]["src"]))[:20])
        tfb["ops"] = dict(tfb["ops"])
        add = add_removes(tfb, decode.decode(reps[m], with_entities=True), "B")
        notes.append("%s seat B destroys added from the replay: %s" % (m, add))
        notes.append("%s seat B steps put first in their round: %s" % (m, fix_order(tfb)))
        cands[(m, "A", "v93")] = SCHEDS_V93[m][CORES[m]["A"]]
        cands[(m, "A", "mirB")] = mirror_seat(tfb, m)
        cands[(m, "B", "v93")] = SCHEDS_V93[m][cb]
        cands[(m, "B", "tfB")] = tfb
    for n in notes:
        print(n)
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda k: play(base, scr, k[0], k[1], cands[k], "%s_%s_%s" % k), sorted(cands)))
    best = {}
    for r in res:
        print(json.dumps(r))
        k = (r["map"], r["seat"])
        key = (r["res"], r["cand"].endswith("_v93"))       # a tie keeps v93's order
        if k not in best or key > best[k][0]:
            best[k] = (key, r["cand"].split("_")[-1])
    print("best", {"%s %s" % k: (v[1], v[0][0]) for k, v in sorted(best.items())})
    if write:
        sc = {}
        for (m, s), (_, c) in sorted(best.items()):
            if c != "v93":
                sc.setdefault(m, {})[CORES[m][s]] = cands[(m, s, c)]
        out = os.path.join(ROOT, "bots", "v15", "race_sched_v100t.py")
        head = ("v100t race orders (generated by experiments/2026-12-01-v100t-tf-seatb/ev100t.py, do not edit by hand).\n"
                "TF's seat-B orders of server match b2425190 (our v76 seat A lost inari / varanger on titanium_stored) and\n"
                "their point mirrors, only where they beat v93's order against an idle bot: %s\n" % (
                    {"%s %s" % k: (v[1], v[0][0]) for k, v in sorted(best.items())}) + "\n".join(notes))
        open(out, "w").write('"""%s"""\n\nSCHEDS_V100T = %r\n' % (head, sc))
        print("wrote", out, {m: sorted(v) for m, v in sc.items()})


main()
