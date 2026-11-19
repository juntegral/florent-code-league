"""Run the start bot against itself once on bank maps (the real `fcode run`, one process at a time) to see that the engine reads
each map and plays it to the end. Writes the result into maps/bank/index.json ("check": ok / fail:<why> / unchecked).
The number of games is limited (--limit): maps are taken in an order that covers the kinds first (islands of every kind, then
the extremes of size, walls, ore blocks, each symmetry), the rest stay "unchecked".

  python3 -I tools/mapgen/check_bank.py --limit 14 [--skip-checked] [--from-index N] [--counter-file F --game-cap N] [--dry]
Prints one line per game: `$ command`, the result line, wall seconds."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
INDEX = os.path.join(ROOT, "maps", "bank", "index.json")


def priority(maps):
    """Islands of every kind first (economy x-axis, economy y-axis, standard narrow, standard wide, then economy ones of the
    other symmetries), then the extremes (smallest, largest, heaviest walls, ore blocks per symmetry), then by hash."""
    out, seen = [], set()

    def add(e):
        if e is not None and e["name"] not in seen:
            seen.add(e["name"])
            out.append(e)

    def first_new(cands):
        return next((e for e in cands if e["name"] not in seen), None)
    key = lambda e: hashlib.sha256(e["name"].encode()).hexdigest()   # noqa: E731
    islands = sorted((e for e in maps if e["pit"]), key=key)
    classes = [lambda e: e["economy"] and e["pit"]["axis"] == "x", lambda e: e["economy"] and e["pit"]["axis"] == "y",
               lambda e: not e["economy"] and e["pit"]["width"] <= 2, lambda e: not e["economy"] and e["pit"]["width"] > 2]
    for c in classes:
        add(first_new([e for e in islands if c(e)]))
    for s in ("rot", "mx", "my"):
        add(first_new([e for e in islands if e["economy"] and e["sym"] == s]))
    xl = sorted((e for e in maps if e["size_class"] == "xl"), key=key)         # sides 31..48 (like the pool's inari, dovre, hallands)
    add(first_new([e for e in xl if not e["pit"] and e["wall_style"] == "heavy"]))
    add(first_new([e for e in xl if e["pit"] and e["economy"]]))
    add(first_new([e for e in xl if not e["pit"] and e["wall_style"] != "heavy"]))
    add(first_new([e for e in xl if e["pit"] and not e["economy"]]))
    add(first_new([e for e in maps if e["wall_style"] == "dense" and not e["pit"]]))
    whole = sorted((e for e in maps if not e["pit"]), key=key)
    area = lambda e: e["w"] * e["h"]   # noqa: E731
    add(min(whole, key=area))
    add(max(whole, key=area))
    add(max(whole, key=lambda e: e["wall_frac"]))
    for s in ("rot", "mx", "my"):
        add(first_new([e for e in whole if e["sym"] == s and e["ore_blocks"]]))
    for e in sorted(maps, key=key):
        add(e)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, required=True)
    ap.add_argument("--counter-file")
    ap.add_argument("--game-cap", type=int)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--from-index", type=int, default=0, help="only maps whose number (bNN_ / bNNN_) is at least this")
    ap.add_argument("--skip-checked", action="store_true", help="leave out maps whose check is already set (ok or fail)")
    a = ap.parse_args()
    doc = json.load(open(INDEX, encoding="utf-8"))
    pool = [e for e in doc["maps"] if e.get("check", "unchecked") == "unchecked"] if a.skip_checked else doc["maps"]
    pool = [e for e in pool if int(e["name"].split("/b")[1].split("_")[0]) >= a.from_index]
    order = priority(pool)[:a.limit]
    if a.dry:
        for e in order:
            print(e["name"], e["w"], e["h"], e["sym"], e["pit"], e["economy"])
        return 0
    sys.path.insert(0, ROOT)
    from loop.backends import GameCounter
    counter = GameCounter(a.counter_file, a.game_cap) if a.counter_file else None
    byname = {e["name"]: e for e in doc["maps"]}
    bad = 0
    for e in order:
        if counter:
            counter.take()
        with tempfile.TemporaryDirectory() as td:
            cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", "bots/starter", "bots/starter", "maps/%s.map26" % e["name"],
                   "--seed", "1", "--tle", "10", "--mark", "0", "--json", "--replay", os.path.join(td, "r.replay26")]
            t0 = time.perf_counter()
            p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
            wall = time.perf_counter() - t0
        line = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
        why = "ok"
        try:
            js = json.loads(line)
            js.pop("replay", None)
            if p.returncode != 0 or "error" in js or not js.get("turns"):
                why = "fail:%s" % (js.get("error") or "no turns")
        except ValueError:
            js, why = line[-200:], "fail:exit %d %s" % (p.returncode, p.stderr[-200:].replace("\n", " "))
        byname[e["name"]]["check"] = why
        bad += why != "ok"
        print("$ fcode run bots/starter bots/starter maps/%s.map26 --seed 1 --tle 10 --mark 0 --json" % e["name"])
        print("%s   # %s, wall %.1f s" % (json.dumps(js), why, wall))
        sys.stdout.flush()
    with open(INDEX, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("checked %d of %d, failed %d" % (len(order), len(doc["maps"]), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
