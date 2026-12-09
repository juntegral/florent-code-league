"""Shared pieces of tools/fastrun: paths, content hashes, the game list, the cache key, and the result row.

A game is (us, opp, map, seat, seed): seat A means `fcode run US OPP`, seat B `fcode run OPP US` (as tools/gate.py).
The cache key is sha256 over (engine id, tle, hash of team A's code, hash of team B's code, hash of the map file, seed):
the same key is the same game for the engine, whatever the folder or file is called.
"""
import hashlib
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
VENV_PY = os.path.join(ROOT, ".venv", "bin", "python")
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
SCRATCH = os.environ.get("FASTRUN_SCRATCH") or "/tmp/fastrun"
CACHE = os.environ.get("FASTRUN_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "florent-fastrun",
                                                         "results.jsonl")

_memo = {}


def bot_main(path):
    """Folder or main.py -> absolute main.py (as fcode.commands.run.resolve_bot_path)."""
    p = path if os.path.isabs(path) else os.path.join(ROOT, path)
    if not os.path.exists(p) and os.path.exists(os.path.join(ROOT, "bots", path)):
        p = os.path.join(ROOT, "bots", path)
    if os.path.isdir(p):
        p = os.path.join(p, "main.py")
    if not os.path.isfile(p):
        raise SystemExit("bot not found: %s" % path)
    return os.path.realpath(p)


def map_path(m):
    for c in (m, os.path.join(ROOT, m), os.path.join(ROOT, "maps", m), os.path.join(ROOT, "maps", m + ".map26"),
              m + ".map26"):
        if os.path.isfile(c):
            return os.path.realpath(c)
    raise SystemExit("map not found: %s" % m)


def map_name(mp):
    r = os.path.relpath(mp, os.path.join(ROOT, "maps"))
    return r[:-6] if r.endswith(".map26") else mp


def bot_hash(main_py):
    """sha256 over every .py under the bot folder (relative path + bytes), __pycache__ skipped. The engine loads
    the bot's .py sources (bots cannot open other files: builtins.open is removed in the sandbox)."""
    d = os.path.dirname(main_py)
    k = ("bot", d)
    h = hashlib.sha256()
    for base, dirs, files in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            if f.endswith(".py"):
                p = os.path.join(base, f)
                h.update(os.path.relpath(p, d).encode() + b"\0")
                with open(p, "rb") as fh:
                    h.update(fh.read())
                h.update(b"\0")
    v = h.hexdigest()
    _memo[k] = v
    return v


def file_hash(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def engine_id():
    """fcode version + sha256 of the engine extension (a new fcode build is a new engine)."""
    if "engine" in _memo:
        return _memo["engine"]
    import glob
    so = glob.glob(os.path.join(ROOT, ".venv", "lib", "python3.*", "site-packages", "fcode", "fcode_engine*.so"))
    ver = "?"
    for d in glob.glob(os.path.join(ROOT, ".venv", "lib", "python3.*", "site-packages", "fcode-*.dist-info")):
        ver = os.path.basename(d)[len("fcode-"):-len(".dist-info")]
    v = "fcode-%s-%s" % (ver, file_hash(so[0])[:16])
    _memo["engine"] = v
    return v


def seeds_of(s):
    out = []
    for part in str(s).split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def make_jobs(us, opp, maps, seats, seeds, tle=10):
    """-> list of job dicts in a fixed order (map, seed, seat)."""
    us_main, opp_main = bot_main(us), bot_main(opp)
    hu, ho = bot_hash(us_main), bot_hash(opp_main)
    jobs = []
    for m in maps:
        mp = map_path(m)
        mh = file_hash(mp)
        for seed in seeds:
            for seat in seats:
                a, b = (us_main, opp_main) if seat == "A" else (opp_main, us_main)
                ha, hb = (hu, ho) if seat == "A" else (ho, hu)
                key = hashlib.sha256(json.dumps([engine_id(), tle, ha, hb, mh, seed]).encode()).hexdigest()
                jobs.append({"us": us, "opp": opp, "map": map_name(mp), "map_path": mp, "seat": seat, "seed": seed,
                             "a": a, "b": b, "tle": tle, "key": key})
    return jobs


def row(job, res, extra):
    """Result row in tools/gate.py terms (us_w, cond, turns, us_ti, op_ti, us_st, tle_us, tle_op, tb) + the raw
    engine result and the state hash."""
    seat = job["seat"]
    o = "B" if seat == "A" else "A"
    me = seat.lower()
    d = {k: job[k] for k in ("us", "opp", "map", "seat", "seed", "key")}
    if res is None:
        d["fail"] = True
        d.update(extra)
        return d
    tle = extra.pop("tle", {}) or {}
    d.update({"us_w": res.get("winner") == seat, "winner": res.get("winner"), "cond": res.get("win_condition"),
              "turns": res.get("turns"), "us_ti": res.get(me + "_titanium_collected"),
              "op_ti": res.get(o.lower() + "_titanium_collected"), "us_st": res.get(me + "_titanium"),
              "tle_us": tle.get(seat, 0), "tle_op": tle.get(o, 0)})
    d.update(extra)
    d["result"] = {k: v for k, v in res.items() if k != "replay"}
    return d
