"""eval BASE HEAD: is HEAD stronger than BASE? (DESIGN.md; game-independent core, standard library only)

  eval BASE HEAD [--ref REF] [-j N] [--elo0 E0] [--elo1 E1] [--alpha A] [--beta B] [--max-pairs N] [--seed S]
                 [--order-salt TEXT] [--cache DIR] [--out FILE] [--no-cache-read] [--debug-delay SEC --debug-seed N]
  sameplay OLD_TOOL_KEY [--sample N] [-j N] [--cache DIR]
  keys [--cache DIR]
A candidate is REV or REV:PATH; only PATH is taken from REV (tree.py). One unit = one map played twice with the seats
swapped and the same seed (and, with --ref, REF's two games on that map). Units are scored in dispatch order only.
Exit: 0 H1 accepted (HEAD stronger), 1 H0 accepted, 2 undecided (pair cap, map cap, interrupted), 3 broken (any
setup or usage error, an unexpected exception, no maps, a game failing twice). 0/1/2 are only ever real verdicts.
"""
import argparse
import hashlib
import json
import math
import os
import signal
import sys
import tempfile
import time

from . import gsprt
from .adapter import Adapter
from .cache import GameCache
from .runner import LocalRunner, default_workers
from .tree import TreeError, materialize, resolve

EXIT_H1, EXIT_H0, EXIT_UNDECIDED, EXIT_BROKEN = 0, 1, 2, 3

# Constants: each has its reason in DESIGN.md section 4 (the numbers that depend on the adapter's map pool are computed
# there by oc_sim.py and passed as defaults by the adapter's entry script).
ALPHA = 0.05        # false acceptance of H1 at elo0 (Fishtest default; DESIGN 4.1)
BETA = 0.05         # false acceptance of H0 at elo1 (same; DESIGN 4.1)
ELO0 = 0.0          # H0: HEAD is not stronger (DESIGN 4.2)
MIN_PAIRS = 20      # no verdict before this many scored units (DESIGN 4.4, oc_sim.py)
ATTEMPTS = 2        # a game that fails is played once more; failing twice makes the run broken (DESIGN 4.5)
MIN_SAMEPLAY = 30   # reproducible replays needed before an old tool key is trusted (DESIGN 5.3)
# Default sample of the same-play check (DESIGN 5.3): the smallest n with (1 - ALPHA) ** n <= BETA, i.e. a tool change
# that alters at least ALPHA of reproducible games (the error rate the verdict already accepts) is caught with
# probability at least 1 - BETA. With 0.05 / 0.05: ceil(ln .05 / ln .95) = 59.
SAMEPLAY_SAMPLE = math.ceil(math.log(BETA) / math.log(1 - ALPHA))


class UsageError(Exception):
    """A bad command line: exit 3 (broken), never 2 (undecided), which argparse would use."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def sha256_json(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


def file_sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def files_hash(paths):
    h = hashlib.sha256()
    for p in sorted(paths):
        with open(p, "rb") as f:
            h.update(os.path.basename(p).encode() + b"\0" + f.read() + b"\0")
    return h.hexdigest()


def core_files():
    d = os.path.dirname(os.path.abspath(__file__))
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".py")]


def tool_key(adapter):
    """Engine identity + the judge's own source + the adapter's source. Any byte changed -> a new key (DESIGN 5.1)."""
    return sha256_json({"engine": adapter.engine_identity(), "core": files_hash(core_files()),
                        "adapter": files_hash(adapter.source_files())})[:24]


def game_key(a_tree, b_tree, map_sha, seed, params):
    """The physical game: (slot A tree, slot B tree, map bytes, seed, engine settings). Equivalent to (BASE, HEAD, seat)
    for BASE != HEAD, and lets eval X Y, eval Y X and --ref share games. The tool key is not in it: it is the cache
    folder (games/<tool key>/<game key>.json), so the same game can be looked up under a trusted older key (DESIGN 5.2).
    Machine load is not in the key (known limit, DESIGN 7); each entry records the worker count, the games in flight and
    load1 at start and end, so a later filter on load is possible."""
    return sha256_json([a_tree, b_tree, map_sha, seed, params])


def map_units(adapter, salt):
    """Distinct map files (by content) in a fixed order: sha256(salt + map sha). Every prefix is a well-mixed sample
    of the pool and reruns meet the same maps in the same order (DESIGN 2.3)."""
    seen, out = set(), []
    for p in adapter.maps():
        s = file_sha(p)
        if s not in seen:
            seen.add(s)
            out.append({"path": p, "sha": s, "name": os.path.relpath(p, adapter.repo_root())})
    out.sort(key=lambda m: hashlib.sha256((salt + m["sha"]).encode()).hexdigest())
    return out


def load1():
    try:
        with open("/proc/loadavg") as f:
            return float(f.read().split()[0])
    except OSError:
        return None


def ledger_of(adapter, a):
    return getattr(a, "ledger", None) or adapter.ledger_path()


class Interrupted(Exception):
    pass


def classify(pts):
    """Pair points (0..2 in halves) -> pentanomial class 0..4."""
    return int(round(2 * pts))


def run_eval(adapter, a, runner=None):
    """-> (exit code, result dict). `a` holds the parsed command line (see main)."""
    t_start = time.time()
    repo = adapter.repo_root()
    cache_root = os.path.abspath(a.cache)
    res = {"verdict": None, "exit": None, "reason": None, "adapter": adapter.name}
    stop = {"sig": None}

    def on_signal(signum, _frame):
        stop["sig"] = signum
    old = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        return _run(adapter, a, runner, repo, cache_root, res, stop, t_start)
    except Exception as e:      # any unexpected error before or after the game loop is a broken run, never a verdict
        return _broken(res, "%s: %s" % (type(e).__name__, e), t_start)
    finally:
        for s, h in old.items():
            signal.signal(s, h)


def _broken(res, why, t_start):
    res.update(verdict="BROKEN", exit=EXIT_BROKEN, reason=why, wall_s=round(time.time() - t_start, 1))
    return EXIT_BROKEN, res


def _run(adapter, a, runner, repo, cache_root, res, stop, t_start):
    tk = tool_key(adapter)
    cache = GameCache(cache_root, tk, ledger_of(adapter, a), read=not a.no_cache_read)
    builds = os.path.join(cache_root, "builds")
    bots = {}
    roles = [("base", a.base), ("head", a.head)] + ([("ref", a.ref)] if a.ref else [])
    try:
        for role, spec in roles:
            c = resolve(repo, spec, adapter.default_bot_path)
            c["tree"], c["dir"] = materialize(repo, c, builds, adapter.prepare)
            c["may_vary"] = bool(adapter.time_sensitive and adapter.may_vary(c["dir"]))
            bots[role] = c
    except (TreeError, Exception) as e:     # a candidate that cannot be materialized or built is broken
        return _broken(res, "build: %s: %s" % (type(e).__name__, e), t_start)
    for role, c in bots.items():
        res[role] = {k: c[k] for k in ("spec", "path", "commit", "tree", "may_vary")}
    params = adapter.game_params()
    lower, upper = gsprt.bounds(a.alpha, a.beta)
    unit_games = 2
    diff = bool(a.ref)          # --ref: the unit is a difference of two pairs; its scale differs (DESIGN 5.4)
    nclass = 9 if a.ref else 5
    res.update(tool_key=tk, trusted_keys=cache.trusted, set_aside=cache.aside(),
               test={"elo0": a.elo0, "elo1": a.elo1, "alpha": a.alpha, "beta": a.beta, "min_pairs": a.min_pairs,
                     "max_pairs": a.max_pairs, "reg_eps": gsprt.REG_EPS, "model": "normalized Elo, GSPRT",
                     "unit": "map, seats swapped, same seed" + (", minus REF's pair on the same map" if a.ref else ""),
                     "classes": nclass, "t_per_nt": gsprt.unit_scale(unit_games, diff),
                     "lower": round(lower, 6), "upper": round(upper, 6)},
               seed=a.seed, order_salt=a.order_salt, workers=a.workers)

    maps = map_units(adapter, a.order_salt)
    if not maps:
        return _broken(res, "no maps: the adapter listed no map files", t_start)
    if a.max_pairs:
        maps = maps[:a.max_pairs]
    res["maps_available"] = len(maps)

    # games of every unit, in dispatch order; identical physical games are played once
    games, order, units = {}, [], []
    for m in maps:
        u = {"map": m["name"], "keys": []}
        plays = [("head", bots["head"], bots["base"], "A"), ("head", bots["base"], bots["head"], "B")]
        if a.ref:
            plays += [("ref", bots["ref"], bots["base"], "A"), ("ref", bots["base"], bots["ref"], "B")]
        for role, ba, bb, seat in plays:
            k = game_key(ba["tree"], bb["tree"], m["sha"], a.seed, params)
            u["keys"].append((k, role, seat))
            if k not in games:
                games[k] = {"a": ba, "b": bb, "map": m, "state": "new", "attempts": 0, "outcome": None}
                order.append(k)
        units.append(u)

    os.makedirs(os.path.join(cache_root, "scratch"), exist_ok=True)
    own_runner = runner is None
    if own_runner:
        runner = LocalRunner(a.workers, debug_delay=a.debug_delay, debug_seed=a.debug_seed)
    counts = [0] * nclass
    seq, pairs_log = [], []
    stats = {"played": 0, "cache_hits": 0, "retries": 0, "time_event_games": 0, "counted_games": 0}
    nxt = 0          # next game in `order` to dispatch
    scored = 0       # units scored (prefix)
    inflight = 0
    verdict = None
    load_seen = []

    def outcome_of(k):
        return games[k]["outcome"]

    def dispatch_one(k):
        g = games[k]
        # an older trusted key vouches only for reproducible games (DESIGN 5.3): both bots marked not may_vary now
        hit = cache.get(k, old_ok=not (g["a"]["may_vary"] or g["b"]["may_vary"])) if g["attempts"] == 0 else None
        if hit is not None:
            stats["cache_hits"] += 1
            if a.debug_delay > 0:
                runner.submit_value(k, {"cached": hit})
                g["state"] = "running"
                return 1
            g["outcome"], g["state"] = hit, "done"
            return 0
        scratch = tempfile.mkdtemp(prefix="g-", dir=os.path.join(cache_root, "scratch"))
        spec = adapter.spec(g["a"]["dir"], g["b"]["dir"], g["map"]["path"], a.seed, scratch)
        g["start"] = {"load1": load1(), "inflight": inflight + 1}
        runner.submit(k, spec)
        g["state"] = "running"
        g["attempts"] += 1
        return 1

    try:
        while verdict is None:
            if stop["sig"] is not None:
                raise Interrupted()
            while inflight < a.workers and nxt < len(order):
                inflight += dispatch_one(order[nxt])
                nxt += 1
            # score the prefix of complete units, in dispatch order
            while scored < len(units) and verdict is None:
                u = units[scored]
                if any(games[k]["state"] != "done" for k, _, _ in u["keys"]):
                    if any(games[k]["state"] == "broken" for k, _, _ in u["keys"]):
                        bad = [games[k]["error"] for k, _, _ in u["keys"] if games[k]["state"] == "broken"]
                        raise RuntimeError("game failed %d times on %s: %s" % (ATTEMPTS, u["map"], bad[0]))
                    break
                pts = {"head": 0.0, "ref": 0.0}
                for k, role, seat in u["keys"]:
                    w = outcome_of(k)["winner"]
                    pts[role] += 0.5 if w == "draw" else (1.0 if w == seat else 0.0)
                    stats["counted_games"] += 1
                    if outcome_of(k).get("time_events", 0) > 0:
                        stats["time_event_games"] += 1
                cls = classify(pts["head"] - pts["ref"] + 2) if a.ref else classify(pts["head"])
                counts[cls] += 1
                scored += 1
                pairs_log.append([u["map"], cls])
                if scored >= a.min_pairs:
                    l = gsprt.llr(counts, a.elo0, a.elo1, unit_games, diff)
                    seq.append([scored, round(l, 9)])
                    if l >= upper:
                        verdict = ("H1", EXIT_H1, "LLR %.4f >= upper bound %.4f" % (l, upper))
                    elif l <= lower:
                        verdict = ("H0", EXIT_H0, "LLR %.4f <= lower bound %.4f" % (l, lower))
            if verdict is not None:
                break
            if scored == len(units):
                verdict = ("UNDECIDED", EXIT_UNDECIDED,
                           "pair cap (--max-pairs %d)" % a.max_pairs if a.max_pairs and len(maps) == a.max_pairs
                           else "map cap: all %d maps used" % len(units))
                break
            if inflight == 0 and nxt >= len(order):
                continue        # everything resolved; the scoring loop above will finish
            ev = runner.get(timeout=0.5)
            if ev is None:
                continue
            k, rr = ev
            inflight -= 1
            g = games[k]
            if isinstance(rr, dict) and "cached" in rr:          # --debug-delay: a cache hit arriving late
                g["outcome"], g["state"] = rr["cached"], "done"
                continue
            if rr.killed:
                g["state"] = "killed"
                continue
            if rr.spawn_error or rr.timed_out:
                out = None
                err = rr.spawn_error or "timeout after %.0f s" % rr.wall_s
            else:
                try:
                    o = adapter.parse(rr)
                    out, err = o, o.error
                except Exception as e:      # a result the adapter cannot read is a tool error, never a loss
                    out, err = None, "parse: %s: %s" % (type(e).__name__, e)
            if err:
                g["error"] = err
                if g["attempts"] < ATTEMPTS:
                    stats["retries"] += 1
                    inflight += dispatch_one(k)
                else:
                    g["state"] = "broken"
                continue
            entry = {"winner": out.winner, "digest": out.digest, "time_events": out.time_events, "info": out.info,
                     "load_sensitive": bool(adapter.time_sensitive and (out.time_events > 0 or g["a"]["may_vary"]
                                                                         or g["b"]["may_vary"])),
                     "a_tree": g["a"]["tree"], "b_tree": g["b"]["tree"], "map_sha": g["map"]["sha"],
                     "map": g["map"]["name"], "seed": a.seed, "params": params,
                     "recorded": {"workers": a.workers, "inflight_at_start": g["start"]["inflight"],
                                  "load1_at_start": g["start"]["load1"], "load1": load1(), "wall_s": round(rr.wall_s, 2),
                                  "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}}
            load_seen.append(entry["recorded"]["load1"])
            cache.put(k, entry)
            stats["played"] += 1
            g["outcome"], g["state"] = entry, "done"
    except Interrupted:
        verdict = ("UNDECIDED", EXIT_UNDECIDED, "interrupted by signal %d" % stop["sig"])
    except RuntimeError as e:
        verdict = ("BROKEN", EXIT_BROKEN, str(e))
    except Exception as e:      # OSError from spec / mkdtemp / cache.put, adapter bugs: broken, never a verdict
        verdict = ("BROKEN", EXIT_BROKEN, "%s: %s" % (type(e).__name__, e))
    finally:
        runner.cancel_all()
        if own_runner:
            runner.close()

    wall = time.time() - t_start
    try:
        last = gsprt.llr(counts, a.elo0, a.elo1, unit_games, diff) if scored else 0.0
        est = gsprt.estimate(counts, unit_games, diff=diff)
    except Exception as e:
        last, est = None, {"error": "%s: %s" % (type(e).__name__, e)}
        if verdict[1] != EXIT_BROKEN:
            verdict = ("BROKEN", EXIT_BROKEN, "statistics: %s: %s" % (type(e).__name__, e))
    res.update(verdict=verdict[0], exit=verdict[1], reason=verdict[2], pairs=scored,
               counts=dict(zip(["LL", "LD", "WL+DD", "DW", "WW"] if not a.ref else
                               ["%+.1f" % (i / 2 - 2) for i in range(9)], counts)),
               llr=None if last is None else round(last, 6), llr_sequence=seq, estimate=est,
               games=stats, wall_s=round(wall, 1),
               games_per_min=round(stats["played"] / (wall / 60), 2) if wall > 0 else None,
               load1_while_playing=[min(load_seen), max(load_seen)] if load_seen else None,
               pairs_by_map=pairs_log)
    if adapter.time_sensitive and stats["counted_games"]:
        res["time_event_share"] = round(stats["time_event_games"] / stats["counted_games"], 4)
    return verdict[1], res


def run_sameplay(adapter, a):
    """Replay cached games of an older tool key with the current tools (DESIGN 5.3).
    Trust rests only on reproducible games (bots that cannot vary by themselves, no time events): every one replayed
    must give the identical full game record (winner and digest), and at least MIN_SAMEPLAY of them must be replayed.
    Load-sensitive games (--noisy K of them) are replayed too but only reported: under load they change even with
    unchanged tools (DESIGN 7). With OLD equal to the current key this measures reproducibility and trusts nothing.
    Appends one ledger line either way."""
    tk = tool_key(adapter)
    cache = GameCache(os.path.abspath(a.cache), tk, ledger_of(adapter, a))
    old = a.old_key
    entries = cache.entries(old)
    maps = {m["sha"]: m for m in map_units(adapter, "")}
    builds = os.path.join(cache.root, "builds")
    vary = {}

    def may_vary(t):        # judged by the current adapter, like cache.get does for an older key (DESIGN 5.3)
        if t not in vary:
            vary[t] = bool(adapter.time_sensitive and adapter.may_vary(os.path.join(builds, t)))
        return vary[t]
    repro, noisy, missing = [], [], 0
    for e in sorted(entries, key=lambda e: hashlib.sha256(e["key"].encode()).hexdigest()):   # fixed, content-blind
        if e["map_sha"] not in maps or not all(os.path.isdir(os.path.join(builds, t)) for t in (e["a_tree"], e["b_tree"])):
            missing += 1
        elif e.get("load_sensitive", True) or may_vary(e["a_tree"]) or may_vary(e["b_tree"]):
            noisy.append(e)
        else:
            repro.append(e)
    sample = repro[:a.sample] + noisy[:a.noisy]
    n_repro = min(len(repro), a.sample)
    if n_repro < MIN_SAMEPLAY and old != tk:
        print("tool key %s has %d reproducible games (need %d); nothing trusted. Play the adapter's canary pair under "
              "the old tools first (DESIGN 5.3)." % (old, len(repro), MIN_SAMEPLAY))
        return EXIT_UNDECIDED
    os.makedirs(os.path.join(cache.root, "scratch"), exist_ok=True)
    runner = LocalRunner(a.workers)
    try:
        return _sameplay_play(adapter, a, cache, tk, old, entries, maps, builds, repro, sample, n_repro, missing, runner)
    finally:
        runner.cancel_all()
        runner.close()


def _sameplay_play(adapter, a, cache, tk, old, entries, maps, builds, repro, sample, n_repro, missing, runner):
    for i, e in enumerate(sample):
        scratch = tempfile.mkdtemp(prefix="s-", dir=os.path.join(cache.root, "scratch"))
        runner.submit(i, adapter.spec(os.path.join(builds, e["a_tree"]), os.path.join(builds, e["b_tree"]),
                                      maps[e["map_sha"]]["path"], e["seed"], scratch))
    t0 = time.time()
    tally = {"repro_same": 0, "repro_differs": 0, "noisy_same_record": 0, "noisy_same_winner_only": 0,
             "noisy_winner_differs": 0, "errors": 0}
    diffs = []
    for _ in sample:
        ev = None
        while ev is None:
            ev = runner.get(timeout=1)
        i, rr = ev
        e = sample[i]
        o = None
        if not (rr.spawn_error or rr.timed_out):
            try:
                o = adapter.parse(rr)
            except Exception:
                o = None
        if o is None or o.error:
            tally["errors"] += 1
            same_rec = same_w = False
        else:
            same_w = o.winner == e["winner"]
            same_rec = same_w and o.digest == e["digest"]
        if i < n_repro:
            tally["repro_same" if same_rec else "repro_differs"] += 1
        else:
            tally["noisy_same_record" if same_rec else ("noisy_same_winner_only" if same_w else
                                                         "noisy_winner_differs")] += 1
        if not same_rec:
            diffs.append({"map": e["map"], "reproducible": i < n_repro,
                          "old": [e["winner"], e["digest"][:16], e.get("time_events")],
                          "new": None if o is None else [o.winner, o.digest[:16], o.time_events, o.error]})
    ok = old != tk and tally["repro_differs"] == 0 and tally["errors"] == 0 and n_repro >= MIN_SAMEPLAY
    row = {"old": old, "new": tk, "checked": n_repro if ok else 0, "identical": tally["repro_same"] if ok else 0,
           "trusted": ok, "self_check": old == tk, "tally": tally, "workers": a.workers,
           "how": "replayed %d reproducible games (bots that the current adapter marks not may_vary, no time events; "
                  "first %d by sha256(game "
                  "key) of %d) and %d load-sensitive games of the old key's %d; trust needs every reproducible "
                  "replay identical in winner and full game digest and at least %d of them; %d games skipped (map or "
                  "build gone)" % (n_repro, n_repro, len(repro), len(sample) - n_repro, len(entries), MIN_SAMEPLAY,
                                   missing),
           "wall_s": round(time.time() - t0, 1)}
    if diffs:
        row["differences"] = diffs[:12]
    cache.append_ledger(row)
    print(json.dumps(row, indent=1))
    return 0 if ok or (old == tk and tally["repro_differs"] == 0) else EXIT_H0


def parser(defaults):
    ap = _Parser(prog="eval", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    cache_default = defaults.get("cache") or os.path.join(os.path.expanduser("~"), ".cache", "judge-eval")
    for name in ("run", "sameplay", "keys"):
        p = sub.add_parser(name)
        p.add_argument("--cache", default=cache_default)
        p.add_argument("-j", "--workers", type=int, default=default_workers())
        p.add_argument("--ledger", help="same-play ledger file (default: the adapter's, in the repo)")
    r = sub.choices["run"]
    r.add_argument("base")
    r.add_argument("head")
    r.add_argument("--ref")
    r.add_argument("--elo0", type=float, default=ELO0)
    r.add_argument("--elo1", type=float, default=defaults["elo1"])
    r.add_argument("--alpha", type=float, default=ALPHA)
    r.add_argument("--beta", type=float, default=BETA)
    r.add_argument("--min-pairs", type=int, default=MIN_PAIRS)
    r.add_argument("--max-pairs", type=int, default=0, help="0 = all maps")
    r.add_argument("--seed", type=int, default=defaults.get("seed", 1))
    r.add_argument("--order-salt", default="")
    r.add_argument("--out")
    r.add_argument("--no-cache-read", action="store_true")
    r.add_argument("--debug-delay", type=float, default=0.0, help="test only: random delay before each result")
    r.add_argument("--debug-seed", type=int, default=0)
    s = sub.choices["sameplay"]
    s.add_argument("old_key")
    s.add_argument("--sample", type=int, default=defaults.get("sample", SAMEPLAY_SAMPLE),
                   help="reproducible games to replay (default %d, DESIGN 5.3)" % SAMEPLAY_SAMPLE)
    s.add_argument("--noisy", type=int, default=0, help="load-sensitive games to replay, reported only")
    return ap


def check_args(a):
    """Values argparse accepts but the test cannot use: a usage error (exit 3), not a verdict."""
    bad = []
    if a.cmd is None:
        bad.append("no command")
    if getattr(a, "workers", 1) < 1:
        bad.append("-j must be >= 1")
    if a.cmd == "run":
        if not (0 < a.alpha < 1 and 0 < a.beta < 1):
            bad.append("--alpha and --beta must be in (0, 1)")
        if not a.elo1 > a.elo0:
            bad.append("--elo1 must be above --elo0")
        if a.min_pairs < 1 or a.max_pairs < 0:
            bad.append("--min-pairs must be >= 1 and --max-pairs >= 0")
        if a.max_pairs and a.max_pairs < a.min_pairs:
            bad.append("--max-pairs below --min-pairs can never decide")
        if a.debug_delay < 0:
            bad.append("--debug-delay must be >= 0")
    if a.cmd == "sameplay" and (a.sample < 1 or a.noisy < 0):
        bad.append("--sample must be >= 1 and --noisy >= 0")
    if bad:
        raise UsageError("; ".join(bad))


def main(adapter, argv=None, defaults=None):
    """Entry point. `adapter` is an Adapter or a zero-argument callable that makes one (so that a failing adapter
    set-up is reported as broken, exit 3). Every setup or usage error and every unexpected exception exits 3 with a
    one-line reason on stderr; 0/1/2 are only returned for real verdicts (DESIGN 8)."""
    try:
        return _main(adapter, argv, defaults)
    except UsageError as e:
        print("eval: usage error: %s (exit 3)" % e, file=sys.stderr)
        return EXIT_BROKEN
    except Exception as e:
        print("eval: broken: %s: %s (exit 3)" % (type(e).__name__, str(e).splitlines()[0] if str(e) else ""),
              file=sys.stderr)
        return EXIT_BROKEN


def _main(adapter, argv, defaults):
    defaults = dict(defaults or {})
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in ("run", "sameplay", "keys", "-h", "--help"):
        argv = ["run"] + argv
    a = parser(defaults).parse_args(argv)
    check_args(a)
    if not isinstance(adapter, Adapter):
        adapter = adapter()
    if a.cmd == "keys":
        tk = tool_key(adapter)
        c = GameCache(os.path.abspath(a.cache), tk, ledger_of(adapter, a))
        print(json.dumps({"tool_key": tk, "trusted": c.trusted, "set_aside": c.aside()}, indent=1))
        return 0
    if a.cmd == "sameplay":
        return run_sameplay(adapter, a)
    code, res = run_eval(adapter, a)
    out = a.out or os.path.join(os.path.abspath(a.cache), "results", "%s-%s-vs-%s.json" % (
        time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()), (res.get("head") or {}).get("tree", "x")[:8],
        (res.get("base") or {}).get("tree", "x")[:8]))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    short = {k: res.get(k) for k in ("verdict", "exit", "reason", "pairs", "counts", "llr", "estimate", "wall_s",
                                      "games_per_min", "games", "time_event_share")}
    short["test"] = {k: res.get("test", {}).get(k) for k in ("elo0", "elo1", "lower", "upper")}
    print(json.dumps(short))
    print("result: %s" % out)
    return code
