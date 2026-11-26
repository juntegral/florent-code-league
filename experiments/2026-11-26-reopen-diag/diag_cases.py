"""Per-case timeline of the reopened ores of the v20 holdn window (35 server games rerun by run_diag.py with the instrumented copy):
for every `ld reopen (x,y)` of the instr stderr (the builder's V3LOG line), the truth at the reopen round (H alive and cut: the
53 of experiments/2026-11-26-arg10-count/review_relink_fate.py; same graphfeat flow graph), and all DIAG lines of that ore in
[r0, r0+40]. Writes cases.json (scratch) and prints the timelines for reading. Games are the 35 server games (c10.holdn: held-out
and forbidden maps refused), the rerun is the server game (run_diag.py: first divergence None, asserted from runs/<gid>.json).
  python3 -I experiments/2026-11-26-reopen-diag/diag_cases.py [--print]"""
import collections, json, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-26-arg10-count"))
import c10  # noqa: E402
G = c10.G
SCR = os.path.dirname(os.path.dirname(c10.SS))      # the scratch folder of c10.SS (.../ss/srv)
SRV = os.path.join(SCR, "diag", "srv")
RX = re.compile(r"^V3LOG r=(\d+) ")
RO = re.compile(r"ld reopen \((\d+),(\d+)\)")
KV = re.compile(r"(\w+)=(\S+)")
WIN = 40


TOK = re.compile(r"(\w+)=(\[.*?\]|\{.*?\}\)?|\(.*?\)|\S+)")


def parse_diag(path):
    """DIAG lines -> dicts: "ev" = the line kind, the key=value fields as strings (lists/tuples/dicts kept whole), r an int,
    ore a tuple."""
    out = []
    for ln in open(path, errors="replace"):
        if not ln.startswith("DIAG "):
            continue
        parts = ln.split(None, 2)
        d = {"ev": parts[1]}
        for k, v in TOK.findall(parts[2] if len(parts) > 2 else ""):
            d[k] = v
        d["raw"] = ln.rstrip()
        if "r" in d:
            d["r"] = int(d["r"])
        if "ore" in d:
            x, y = d["ore"].split(",")
            d["ore"] = (int(x), int(y))
        out.append(d)
    return out


def work(g):
    d = json.load(open(os.path.join(HERE, "runs", g["gid"] + ".json")))
    assert d["map"] not in c10.FORBID and d["plain_first_divergence"] is None and d["instr_first_divergence"] is None \
        and d["instr_vs_plain_first_divergence"] is None, g["gid"]
    err = os.path.join(SRV, g["gid"], "instr.err")
    diag = parse_diag(err)
    ev = {}
    tdrop = []
    for ln in open(err, errors="replace"):
        m = RX.match(ln)
        if m:
            for x, y in RO.findall(ln):
                ev.setdefault((int(x), int(y), int(m.group(1))), None)
        if ln.startswith("DL task_drop"):
            tdrop.append(ln.strip())
    seat = g["seat"]
    rows = {k: dict(game=g["gid"], team=g["team"], map=g["map"], ore=(k[0], k[1]), r0=k[2], hid=None, fate=None, fate_r=None)
            for k in sorted(ev, key=lambda k: k[2])}
    for st in G.iter_states(g["path"]):
        conn, _ = c10.connected_ids(st, seat)
        hv = c10.harvester_ids(st, seat)
        for k, x in rows.items():
            if x["hid"] is not None and k[2] <= st.r <= k[2] + 60:      # truth of H: 1 reaches the core, 0 standing and cut, -1 gone
                x.setdefault("truth", {})[st.r] = 1 if x["hid"] in conn else (0 if x["hid"] in hv else -1)
            if x["fate"] is not None:
                continue
            if st.r == k[2]:
                b = st.bld.get(x["ore"])
                if b is None or b["kind"] != "harvester" or b["team"] != seat:
                    x["fate"] = "H_dead_at_reopen"
                elif b["id"] in conn:
                    x["fate"] = "connected_at_reopen"
                else:
                    x["hid"] = b["id"]
            elif st.r > k[2] and x["hid"] is not None:
                if x["hid"] in conn:
                    x["fate"] = "reconnected"; x["fate_r"] = st.r
                elif x["hid"] not in hv:
                    x["fate"] = "died"; x["fate_r"] = st.r
                elif st.r - k[2] >= 40:
                    x["fate"] = "still_cut"; x["fate_r"] = st.r
    for x in rows.values():
        if x["fate"] is None:
            x["fate"] = "game_end"
        o, r0 = x["ore"], x["r0"]
        x["diag"] = [{k: v for k, v in e.items() if k != "raw"} | {"raw": e["raw"]} for e in diag
                     if e.get("ore") == o and r0 - 1 <= e.get("r", -9) <= r0 + WIN + 20]
        x["sums"] = [e["raw"] for e in diag if e["ev"] == "assign_sum" and r0 <= e["r"] <= r0 + WIN]
        x["tdrop"] = [t for t in tdrop if (" %d,%d " % o) in t and r0 - 1 <= int(re.search(r" r(\d+) ", t).group(1)) <= r0 + WIN + 20]
    return list(rows.values())


def main():
    gs = c10.holdn()
    with Pool(2) as pool:
        rows = [x for xs in pool.map(work, gs) for x in xs]
    json.dump(rows, open(os.path.join(SCR, "diag", "cases.json"), "w"))
    al = [x for x in rows if x["hid"] is not None]
    print("distinct (game, ore, round) ld reopens: %d; H alive and cut at the reopen round: %d" % (len(rows), len(al)))
    print("fate:", dict(collections.Counter(x["fate"] for x in al).most_common()))
    if "--print" in sys.argv:
        for x in sorted(al, key=lambda x: (x["team"], x["map"], x["r0"])):
            print("\n### %s %s ore=%s r0=%d fate=%s (+%s)" % (x["team"], x["map"], x["ore"], x["r0"], x["fate"], None if x["fate_r"] is None else x["fate_r"] - x["r0"]))
            for e in x["diag"]:
                print("   ", e["raw"][5:])
            for t in x["tdrop"]:
                print("    TD", t[:140])


if __name__ == "__main__":
    main()
