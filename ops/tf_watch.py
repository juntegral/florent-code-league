#!/usr/bin/env python3
"""ops/tf_watch.py - notice every change of team TF's build order on the sealed maps (inari, oresund, varanger).

Usage:  python3 -I ops/tf_watch.py [--minv N] [--maps a,b] [--opp TF] [--no-ref] [--rescan] [--max-new K]

For each of our server games vs TF on those maps (ops/scoreboard_rows.jsonl, server version >= --minv, default = the
active version in ops/state.json):
  1. download the replay (`fcode match replay`, one game), decode it (tools/replay/decode.py), delete the replay;
  2. final tuples of both teams: (collected Ti, harvesters, stored Ti), compared in that order, plus the build counts
     per eco type (conveyor, splitter, harvester, builder_bot);
  3. flag TUPLE   when the game went to the tiebreak (1000 rounds, no core destroyed) and TF's tuple beats ours,
     flag COUNTS  when TF eco build counts differ from ours in the same game (our bot copies the TF order, so equal counts = in sync);
                  with --idle-ref the reference is instead the counts bots/v15 builds locally in our seat
                  against an idle opponent (ops/idle_bot), i.e. "the TF order we currently copy".  The reference is
                  cached per (map, seat, hash of bots/v15) and is recomputed when the bot changes.  Local games run
                  one at a time (flock on ops/cache/tf_watch/lock).
  4. print a short alert table and append new alerts to ops/tf_watch.md (a game is alerted once per flag set).
Per-game results are cached in ops/cache/tf_watch/games.json, so a run only touches new games.
Never reads or prints ops/cache/match_info*.  Exit status is always 0 (the scout loop must not die).
"""
import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(HERE, "cache", "tf_watch")
GAMES_JSON = os.path.join(CACHE, "games.json")
REF_JSON = os.path.join(CACHE, "ref.json")
LOCK = os.path.join(CACHE, "lock")
ROWS = os.path.join(HERE, "scoreboard_rows.jsonl")
OUT_MD = os.path.join(HERE, "tf_watch.md")
BOT = os.path.join(ROOT, "bots", "v15")
IDLE = os.path.join(HERE, "idle_bot")
SEALED = ("inari", "oresund", "varanger")
ECO = ("conveyor", "splitter", "harvester", "builder_bot")
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))


def find_fcode():
    if os.environ.get("FCODE_BIN"):
        return os.environ["FCODE_BIN"]
    d = ROOT
    while True:
        p = os.path.join(d, ".venv", "bin", "fcode")
        if os.path.exists(p):
            return p
        if os.path.dirname(d) == d:
            return "fcode"
        d = os.path.dirname(d)


def find_maps_dir():
    d = ROOT
    while True:
        if os.path.isdir(os.path.join(d, "maps")):
            return os.path.join(d, "maps")
        if os.path.dirname(d) == d:
            return os.path.join(ROOT, "maps")
        d = os.path.dirname(d)


def load_json(p, default):
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp%d" % os.getpid()
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(tmp, p)


def bot_hash():
    h = hashlib.sha1()
    for dp, dn, fn in os.walk(BOT):
        dn[:] = sorted(d for d in dn if d != "__pycache__")
        for n in sorted(fn):
            if n.endswith(".py"):
                p = os.path.join(dp, n)
                h.update(os.path.relpath(p, BOT).encode())
                with open(p, "rb") as f:
                    h.update(f.read())
    return h.hexdigest()[:12]


def summarize(path):
    """Decode one replay into {A:{tuple, built}, B:{...}, result}. Only numbers, no raw replay content."""
    import decode
    d = decode.decode(path)
    last = d["rounds"][-1]
    out = {"turns": d["result"].get("turns"), "win": d["result"].get("win_condition")}
    for t in ("A", "B"):
        r = last[t]
        out[t] = {"collected": r["titanium_collected"], "harv": r["kinds"].get("harvester", 0), "stored": r["titanium"],
                  "built": {k: d["result"]["built"][t].get(k, 0) for k in ECO}}
    return out


def tup(s):
    return (s["collected"], s["harv"], s["stored"])


def fetch_game(fcode, mid, game, tmp):
    p = os.path.join(tmp, "%s_%d.replay26" % (mid, game))
    subprocess.run([fcode, "match", "replay", mid, "-g", str(game), "-o", p], capture_output=True, text=True, timeout=240,
                   check=True)
    return p


def reference(fcode, mapname, seat, ref, key, tmp):
    """Eco build counts of bots/v15 in `seat` on `mapname` against the idle bot (cached per bot hash)."""
    k = "%s|%s|%s" % (key, mapname, seat)
    if k in ref:
        return ref[k]
    os.makedirs(CACHE, exist_ok=True)
    with open(LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)  # at most one local game at a time, across processes
        if k in ref:
            return ref[k]
        mp = os.path.join(find_maps_dir(), mapname + ".map26")
        rp = os.path.join(tmp, "ref_%s_%s.replay26" % (mapname, seat))
        a, b = (BOT, IDLE) if seat == "A" else (IDLE, BOT)
        subprocess.run([fcode, "run", a, b, mp, "--seed", "1", "--tle", "10", "--json", "--replay", rp],
                       capture_output=True, text=True, timeout=600, check=True)
        try:
            s = summarize(rp)
        finally:
            if os.path.exists(rp):
                os.remove(rp)
        ref[k] = {"built": s[seat]["built"], "tuple": list(tup(s[seat]))}
        for old in [x for x in ref if not x.startswith(key + "|")]:
            del ref[old]  # drop references of older bot hashes
        save_json(REF_JSON, ref)
        return ref[k]


def judge(row, s, ref):
    """-> (flags, detail). s = summarize() of the game, ref = reference entry or None."""
    me, tf = row["seat"], "B" if row["seat"] == "A" else "A"
    ours, theirs = s[me], s[tf]
    flags, notes = [], []
    tiebreak = row.get("rounds", 0) >= 1000 and row.get("cond") != "core_destroyed" and s.get("win") != "core_destroyed"
    if tiebreak and tup(theirs) > tup(ours):
        flags.append("TUPLE")
        notes.append("TF beats us by %d Ti collected" % (theirs["collected"] - ours["collected"]) if theirs["collected"] != ours["collected"]
                     else "TF wins on harvesters/stored")
    refb = ref["built"] if ref is not None else ours["built"]  # default reference: what our bot built in this very game
    if tiebreak:
        diff = {k: theirs["built"][k] - refb[k] for k in ECO if theirs["built"][k] != refb[k]}
        if diff:
            flags.append("COUNTS")
            notes.append(("TF vs idle-ref " if ref is not None else "TF vs ours ") + " ".join("%s%+d" % (k, v) for k, v in diff.items()))
    return flags, "; ".join(notes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minv", type=int, default=None, help="min our server version (default: active version)")
    ap.add_argument("--maps", default=",".join(SEALED))
    ap.add_argument("--opp", default="TF")
    ap.add_argument("--idle-ref", action="store_true", help="reference = bots/v15 local run vs ops/idle_bot (one game per map and seat, "
                    "cached). Off by default: against an idle opponent the bot builds a different order (inari conveyor 156 vs 121)")
    ap.add_argument("--rescan", action="store_true", help="ignore the per-game cache")
    ap.add_argument("--max-new", type=int, default=40)
    a = ap.parse_args()
    maps = set(a.maps.split(","))
    state = load_json(os.path.join(HERE, "state.json"), {})
    minv = a.minv if a.minv is not None else int(state.get("expected_active") or 0)
    rows, seen = [], set()
    try:
        with open(ROWS) as f:
            for l in f:
                try:
                    r = json.loads(l)
                except ValueError:
                    continue
                if r.get("opp") == a.opp and r.get("map") in maps and (r.get("ver") or 0) >= minv and r["gid"] not in seen:
                    seen.add(r["gid"])
                    rows.append(r)
    except OSError as e:
        print("tf_watch: cannot read rows: %s" % e)
        return
    games = {} if a.rescan else load_json(GAMES_JSON, {})
    ref = load_json(REF_JSON, {})
    fcode = find_fcode()
    key = bot_hash()
    tmp = tempfile.mkdtemp(prefix="tf_watch_", dir=os.environ.get("FLORENT_SCRATCH") or None)
    new_alerts, nnew = [], 0
    try:
        for r in rows:
            g = games.get(r["gid"])
            if g is None:
                if nnew >= a.max_new:
                    continue
                nnew += 1
                p = None
                try:
                    p = fetch_game(fcode, r["match_id"], r["game"], tmp)
                    g = {"summary": summarize(p), "ver": r["ver"], "map": r["map"], "seat": r["seat"]}
                except Exception as e:  # one bad game never stops the rest
                    print("tf_watch: %s game %s: %s" % (r["match_id"][:8], r["game"], str(e)[:120]))
                    continue
                finally:
                    if p and os.path.exists(p):
                        os.remove(p)
                games[r["gid"]] = g
                save_json(GAMES_JSON, games)
            rf = None
            if a.idle_ref:
                try:
                    rf = reference(fcode, r["map"], r["seat"], ref, key, tmp)
                except Exception as e:
                    print("tf_watch: reference %s %s failed: %s" % (r["map"], r["seat"], str(e)[:120]))
            flags, note = judge(r, g["summary"], rf)
            if flags:
                me, tf = r["seat"], "B" if r["seat"] == "A" else "A"
                new_alerts.append((r, flags, note, g["summary"][me], g["summary"][tf]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not new_alerts:
        print("tf_watch: %d games vs %s on %s (ver>=%d), no alerts" % (len(rows), a.opp, "/".join(sorted(maps)), minv))
        return
    hdr = "%-8s %-2s %-9s %-4s %-3s %-4s %-22s %-22s %-14s %s" % ("match", "g", "map", "seat", "ver", "res", "TF c/h/s", "ours c/h/s",
                                                                  "flags", "note")
    lines = [hdr]
    for r, flags, note, o, t in new_alerts:
        lines.append("%-8s %-2s %-9s %-4s %-3s %-4s %-22s %-22s %-14s %s" % (
            r["match_id"][:8], r["game"], r["map"], r["seat"], r["ver"], r["result"],
            "%d/%d/%d" % tup(t), "%d/%d/%d" % tup(o), ",".join(flags), note))
    print("\n".join(lines))
    done = set()
    try:
        with open(OUT_MD) as f:
            done = {l.split("|")[1].strip() for l in f if l.startswith("|") and l.count("|") > 3}
    except OSError:
        pass
    add = [x for x in new_alerts if "%s_%d:%s" % (x[0]["match_id"], x[0]["game"], ",".join(x[1])) not in done]
    if add:
        head = not os.path.exists(OUT_MD)
        with open(OUT_MD, "a") as f:
            if head:
                f.write("# TF build-order watch (ops/tf_watch.py)\n\nTUPLE = TF beat us in the tiebreak tuple (collected Ti, harvesters, "
                        "stored Ti); COUNTS = TF eco build counts differ from the order bots/v15 copies "
                        "(local reference vs idle opponent).\n\n"
                        "| key | seen UTC | map | seat | ver | res | TF c/h/s | ours c/h/s | flags | note |\n|---|---|---|---|---|---|---|---|---|---|\n")
            ts = time.strftime("%Y-%m-%d %H:%M", time.gmtime())
            for r, flags, note, o, t in add:
                f.write("| %s_%d:%s | %s | %s | %s | %s | %s | %d/%d/%d | %d/%d/%d | %s | %s |\n" % (
                    r["match_id"], r["game"], ",".join(flags), ts, r["map"], r["seat"], r["ver"], r["result"],
                    tup(t)[0], tup(t)[1], tup(t)[2], tup(o)[0], tup(o)[1], tup(o)[2], ",".join(flags), note))
        print("tf_watch: %d new alert(s) appended to ops/tf_watch.md" % len(add))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never kill the caller
        print("tf_watch: failed: %s" % str(e)[:200])
    sys.exit(0)
