#!/usr/bin/env python3
"""ops/challenge.py - the outer loop's server games (docs/operations-v1.md card K10).

Unrated challenges against real opponents with the opponent's submission pinned (`--match`), logged and kept inside the
platform's rate limit, and the paired comparison of two of our submission versions on the same opponent submissions and maps.

Usage:
  python3 -I ops/challenge.py plan SET                 what `run SET` would send now (reads the platform, sends nothing)
  python3 -I ops/challenge.py run SET [--max N] [--repeat K] [--purpose P] [--expect PATH]
                                                       send the set's challenges our active version has played fewer than K times (default 1)
                                                       for purpose P (default verdict), at most the free slots of the current rate window
  python3 -I ops/challenge.py dissect --team-id ID [--team NAME] [--match PIN] --maps M1,M2,... --expect PATH
                                                       one dissect ticket: an opponent (optionally a pinned submission), 1..7 maps
  python3 -I ops/challenge.py collect                  fetch results of logged challenges; titanium of undecided games from replays
  python3 -I ops/challenge.py compare A B [--set SET]  paired table, our version B against version A; prints the K10 verdict

Files: sets ops/gauntlets.json, log ops/challenges.jsonl (append-only), match info cache ops/cache/match_info/,
titanium cache ops/cache/challenge_ti/. Replays are kept outside the repo (FLORENT_SCRATCH).

Only `match unrated|info|replay|list|tests` and `submission list` are used; anything else is refused in code. Uploading,
activating and remote test runs are separate decisions made and logged by the operator (OPERATOR.md permission 3). The five
sealed scoring maps (harness/pool_split.json "score") are refused as challenge maps and their replays are never downloaded.
Rate limit: 5 per 20 minutes per account, shared by unrated challenges and `match test` (docs/florent-docs.md:479, :497); the
window count is the union, by match id, of this log and the platform's own list of our recent unrated and test matches.
Purposes (docs/ticket-method.md section 1, docs/decisions.md 2026-11-20 20:55): every logged row carries "purpose", one of
PURPOSES; rows written before purposes existed count as "verdict". A set entry counts as played only by rows of the same
purpose. Purpose "dissect" is sent only with --expect PATH, a file inside the repo that is tracked by git, has no uncommitted
change and was first committed before now (the expectation is written before the game is seen); otherwise nothing is sent and
the exit is non-zero. The row records expect_path and expect_commit (the last commit that touched the file). A dissect ticket
never uses a held-out set, nor a map that forms a held-out (opponent, map) pair (tools/replay/holdout.py).
Standard library only.

Environment (tests): OPS_ROOT (repo root), FCODE_BIN (fcode executable), FLORENT_SCRATCH (replay dir), OPS_NOW (ISO time).
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("OPS_ROOT") or os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))

DEFAULT_SCRATCH = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
WINDOW = timedelta(minutes=20)
WINDOW_N = 5
MAX_MAPS = 7
ALLOWED = {("match", "unrated"), ("match", "info"), ("match", "replay"), ("match", "list"), ("match", "tests"),
           ("submission", "list")}
DECISIVE = ("core_destroyed", "resigned")
MIN_BLOCKS = 10          # fewer (opponent submission, map) blocks than this -> not judged (design value, docs/operations-v1.md K10)
RATE_WORDS = ("rate limit", "rate-limit", "too many", "429")
PURPOSES = ("verdict", "dissect", "scout", "safety", "rehearsal", "pool", "confirm")
HELD = lambda name: name.endswith("_holdout") or name == "band_b"  # noqa: E731  (same rule as tools/replay/holdout.py)


def git(args):
    r = subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout.strip()


def check_expectation(path, now):
    """(rel path, last commit hash, first commit time) of a committed expectation file; SystemExit with the reason otherwise."""
    if not path:
        raise SystemExit("refused: purpose dissect needs --expect PATH (an expectation committed before the ticket is sent)")
    root = os.path.realpath(ROOT)
    full = os.path.realpath(path if os.path.isabs(path) else os.path.join(ROOT, path))
    if not full.startswith(root + os.sep) or not os.path.isfile(full):
        raise SystemExit("refused: expectation %s is not a file inside the repo" % path)
    rel = os.path.relpath(full, root)
    rc, _ = git(["ls-files", "--error-unmatch", "--", rel])
    if rc != 0:
        raise SystemExit("refused: expectation %s is not tracked by git" % rel)
    rc, out = git(["status", "--porcelain", "--", rel])
    if rc != 0 or out:
        raise SystemExit("refused: expectation %s has uncommitted changes" % rel)
    rc, out = git(["log", "--format=%H %ct", "--", rel])
    lines = out.splitlines() if rc == 0 else []
    if not lines:
        raise SystemExit("refused: expectation %s has no commit" % rel)
    last_hash = lines[0].split()[0]
    first_t = datetime.fromtimestamp(int(lines[-1].split()[1]), timezone.utc)
    if not first_t < now:
        raise SystemExit("refused: expectation %s was first committed at %s, not before now %s" % (rel, iso(first_t), iso(now)))
    return rel, last_hash, first_t


def p(*a):
    return os.path.join(ROOT, *a)


def now_utc():
    s = os.environ.get("OPS_NOW")
    return parse_t(s) if s else datetime.now(timezone.utc)


def parse_t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def read_jsonl(path):
    rows = []
    if os.path.isfile(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


def append_jsonl(path, row):
    with open(path, "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")


class Fcode:
    def __init__(self, binary, timeout_s=180.0, sleep_s=1.0):
        self.binary, self.timeout_s, self.sleep_s, self.n = binary, timeout_s, sleep_s, 0

    def run(self, args):
        """(ok, text): stdout when ok, else the error text."""
        if tuple(args[:2]) not in ALLOWED:
            raise SystemExit("refused: fcode %s is not a command this script may use" % " ".join(args))
        if self.n:
            time.sleep(self.sleep_s)
        self.n += 1
        try:
            r = subprocess.run([self.binary] + list(args), capture_output=True, text=True, timeout=self.timeout_s)
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, str(e)
        if r.returncode != 0:
            return False, "EXIT %d %s" % (r.returncode, (r.stderr or r.stdout).strip()[:400].replace("\n", " "))
        return True, r.stdout

    def json(self, args):
        ok, out = self.run(list(args) + ["--json"])
        if not ok:
            raise RuntimeError("fcode %s -> %s" % (" ".join(args), out))
        try:
            return json.loads(out)
        except ValueError:
            raise RuntimeError("fcode %s -> output is not JSON" % " ".join(args))


class Ops:
    def __init__(self):
        cfg = read_json(p("ops", "config.json"), {}) or {}
        self.our = cfg.get("our_team_id")
        if not self.our:
            raise SystemExit("ops/config.json has no our_team_id")
        binary = os.environ.get("FCODE_BIN") or cfg.get("fcode") or p(".venv", "bin", "fcode")
        self.fc = Fcode(binary, float(cfg.get("timeout_s", 180)), float(os.environ.get("OPS_SLEEP", cfg.get("sleep_s", 1.0))))
        split = read_json(p("harness", "pool_split.json"))
        try:
            self.sealed = set(split["split"]["score"])
        except (TypeError, KeyError):
            raise SystemExit("cannot read the scoring map list from harness/pool_split.json; refusing to run")
        mdir = p("maps")
        self.pool = {f[:-6] for f in os.listdir(mdir) if f.endswith(".map26")} if os.path.isdir(mdir) else set()
        self.log_path = p("ops", "challenges.jsonl")
        self.scratch = os.environ.get("FLORENT_SCRATCH") or DEFAULT_SCRATCH

    # ------------------------------------------------------------ sets
    def sets(self):
        d = read_json(p("ops", "gauntlets.json"))
        if not isinstance(d, dict) or not isinstance(d.get("sets"), dict):
            raise SystemExit("ops/gauntlets.json is missing or has no 'sets'")
        return d["sets"]

    def get_set(self, name):
        sets = self.sets()
        if name not in sets:
            raise SystemExit("unknown set %r (have: %s)" % (name, ", ".join(sorted(sets))))
        entries = sets[name].get("entries", [])
        probs = []
        for i, e in enumerate(entries):
            probs += self.entry_problems(e, "entry %d" % i)
        if probs:
            raise SystemExit("set %s refused: %s" % (name, "; ".join(probs)))
        return entries

    def entry_problems(self, e, label):
        probs = []
        maps = e.get("maps") or []
        if not e.get("team_id"):
            probs.append("%s has no team_id" % label)
        if not maps or len(maps) > MAX_MAPS:
            probs.append("%s: 1..%d maps required (random maps are not allowed: they may be sealed)" % (label, MAX_MAPS))
        for j, m in enumerate(maps):
            if m in self.sealed:
                probs.append("%s: map #%d is a sealed scoring map" % (label, j + 1))
            elif m not in self.pool:
                probs.append("%s: map %r is not in the pool (maps/*.map26)" % (label, m))
        return probs

    def held_pairs(self):
        """(team id, map) pairs of the held-out sets: a dissect ticket never touches them."""
        out = set()
        for name, s in self.sets().items():
            if HELD(name):
                for e in s.get("entries", []):
                    for m in e.get("maps", []):
                        out.add((e.get("team_id"), m))
        return out

    def purpose_gate(self, purpose, expect, entries, set_name=None):
        """Checks before any platform call. Returns the extra row fields for this purpose."""
        if purpose not in PURPOSES:
            raise SystemExit("unknown purpose %r (have: %s)" % (purpose, ", ".join(PURPOSES)))
        if purpose != "dissect":
            if expect:
                raise SystemExit("refused: --expect is for purpose dissect only")
            return {}
        if set_name is not None and HELD(set_name):
            raise SystemExit("refused: set %s is held out; dissect tickets never use it" % set_name)
        held = self.held_pairs()
        bad = ["%s map #%d" % (e.get("team") or e.get("team_id"), j + 1) for e in entries
               for j, m in enumerate(e.get("maps") or []) if (e.get("team_id"), m) in held]
        if bad:
            raise SystemExit("refused: held-out (opponent, map) pairs: %s" % ", ".join(bad))
        rel, h, _ = check_expectation(expect, now_utc())
        return {"expect_path": rel, "expect_commit": h}

    # ------------------------------------------------------------ platform reads
    def active_version(self):
        d = self.fc.json(["submission", "list"])
        items = d if isinstance(d, list) else d.get("submissions", [])
        act = [x.get("version") for x in items if x.get("isActive")]
        if len(act) != 1:
            raise SystemExit("expected exactly one active submission, found %d" % len(act))
        return act[0]

    def server_recent(self):
        """(id, createdAt) of our recent unrated matches and remote test runs (the platform's own record)."""
        times = []
        try:
            d = self.fc.json(["match", "list", "--team", self.our, "--type", "unrated", "--limit", "20"])
        except RuntimeError:
            d = []  # 2026-11-30: `fcode match list` answers "Error: True" (server side); the local send log still counts the window
        for m in (d.get("matches", []) if isinstance(d, dict) else d):
            if m.get("createdAt"):
                times.append((m.get("id"), parse_t(m["createdAt"])))
        try:
            d = self.fc.json(["match", "tests", "--limit", "20"])
        except RuntimeError:
            d = []
        items = d if isinstance(d, list) else (d.get("matches") or d.get("tests") or [])
        for m in items:
            if isinstance(m, dict) and m.get("createdAt"):
                times.append((m.get("id"), parse_t(m["createdAt"])))
        return times

    def window_used(self, now, server_times):
        lo = now - WINDOW
        # union of this log and the platform's list, by match id (a logged send and its listed match count once)
        used = set()
        for i, r in enumerate(read_jsonl(self.log_path)):
            if r.get("kind") in ("unrated", "test") and r.get("outcome") in ("sent", "rate_limited") and parse_t(r["t"]) > lo:
                used.add(r.get("match_id") or ("log-row", i))
        for j, (mid, t) in enumerate(server_times):
            if t > lo:
                used.add(mid or ("server-row", j))
        return len(used)

    # ------------------------------------------------------------ plan / run
    def pending(self, name, entries, version, repeat=1, purpose="verdict"):
        """Entries our `version` has played fewer than `repeat` times for `purpose` (a replicate run uses --repeat 2, 3, ...).
        Rows without a purpose were written before purposes existed and count as verdict."""
        # the opponent submission a logged challenge played: its pin, or (unpinned) the submission of that very match
        done = {}
        for r in read_jsonl(self.log_path):
            if (r.get("outcome") == "sent" and r.get("our_version_at_send") == version
                    and (r.get("purpose") or "verdict") == purpose):
                k = (r.get("team_id"), r.get("pin_match") or r.get("match_id"), tuple(r.get("maps", [])))
                done[k] = done.get(k, 0) + 1
        return [e for e in entries if done.get((e["team_id"], e.get("pin_match"), tuple(e["maps"])), 0) < repeat]

    def command(self, e):
        args = ["match", "unrated", e["team_id"]]
        if e.get("pin_match"):
            args += ["--match", e["pin_match"]]
        for m in e["maps"]:
            args += ["--map", m]
        return args

    def plan(self, name, repeat=1):
        entries = self.get_set(name)
        version = self.active_version()
        now = now_utc()
        used = self.window_used(now, self.server_recent())
        todo = self.pending(name, entries, version, repeat)
        print("set %s: %d entries, %d not yet played by our active version %s; rate window %d/%d used" % (
            name, len(entries), len(todo), version, used, WINDOW_N))
        for e in todo:
            print("  fcode " + " ".join(self.command(e)) + "   # " + e.get("team", ""))
        return todo

    def run(self, name, max_n=None, repeat=1, purpose="verdict", expect=None):
        entries = self.get_set(name)
        extra = self.purpose_gate(purpose, expect, entries, name)
        version = self.active_version()
        todo = self.pending(name, entries, version, repeat, purpose)
        return self.send(name, todo, version, max_n, purpose, extra)

    def dissect(self, team_id, maps, team=None, pin=None, expect=None, max_n=None):
        e = {"team": team, "team_id": team_id, "pin_match": pin, "maps": list(maps)}
        probs = self.entry_problems(e, "dissect ticket")
        if probs:
            raise SystemExit("refused: %s" % "; ".join(probs))
        extra = self.purpose_gate("dissect", expect, [e])
        version = self.active_version()
        return self.send(None, [e], version, max_n, "dissect", extra)

    def send(self, name, todo, version, max_n, purpose, extra):
        now = now_utc()
        free = WINDOW_N - self.window_used(now, self.server_recent())
        n = min(len(todo), max(0, free), max_n if max_n is not None else WINDOW_N)
        print("%s: %d to play for our version %s (purpose %s), %d free slots, sending %d" % (
            ("set " + name) if name else "dissect", len(todo), version, purpose, max(0, free), n))
        sent = 0
        for e in todo[:n]:
            args = self.command(e)
            row = {"t": iso(now_utc()), "kind": "unrated", "set": name, "team": e.get("team"), "team_id": e["team_id"],
                   "pin_match": e.get("pin_match"), "maps": e["maps"], "our_version_at_send": version, "cmd": "fcode " + " ".join(args),
                   "purpose": purpose}
            row.update(extra)
            ok, out = self.fc.run(args + ["--json"])
            mid = None
            if ok:
                try:
                    mid = json.loads(out).get("matchId")
                except ValueError:
                    mid = None
            if ok and mid:
                row.update(outcome="sent", match_id=mid)
                sent += 1
            elif any(w in out.lower() for w in RATE_WORDS):
                row.update(outcome="rate_limited", error=out[:300])
            else:
                row.update(outcome="error", error=(out if not ok else "no matchId in output")[:300])
            append_jsonl(self.log_path, row)
            print("  %s %s -> %s" % (row["outcome"], e.get("team", e["team_id"]), mid or row.get("error")))
            if row["outcome"] == "rate_limited":
                break
        return sent

    # ------------------------------------------------------------ collect
    def info_path(self, mid):
        return p("ops", "cache", "match_info", "%s.json" % mid)

    def ti_path(self, mid, n):
        return p("ops", "cache", "challenge_ti", "%s_%s.json" % (mid, n))

    def collect(self):
        rows = [r for r in read_jsonl(self.log_path) if r.get("match_id")]
        waiting = fetched = ti_new = 0
        for r in rows:
            mid = r["match_id"]
            info = read_json(self.info_path(mid))
            if not info or info.get("match", {}).get("status") != "complete":
                try:
                    info = self.fc.json(["match", "info", mid])
                except RuntimeError as e:
                    print("  info %s failed: %s" % (mid[:8], e))
                    continue
                write_json(self.info_path(mid), info)
                fetched += 1
            if info.get("match", {}).get("status") != "complete":
                waiting += 1
                continue
            for g in info.get("games", []):
                if g.get("winCondition") in DECISIVE or g.get("mapName") in self.sealed:
                    continue
                if read_json(self.ti_path(mid, g["gameNumber"])) is not None:
                    continue
                ti = self.titanium(mid, g["gameNumber"])
                if ti is not None:
                    write_json(self.ti_path(mid, g["gameNumber"]), ti)
                    ti_new += 1
        print("collect: %d logged matches, %d info fetched, %d still running, %d titanium records added" % (
            len(rows), fetched, waiting, ti_new))

    def titanium(self, mid, n):
        os.makedirs(self.scratch, exist_ok=True)
        path = os.path.join(self.scratch, "%s_game_%s.replay26" % (mid, n))
        if not os.path.isfile(path):
            ok, out = self.fc.run(["match", "replay", mid, "--game", str(n), "--output", path])
            if not ok or not os.path.isfile(path):
                print("  replay %s game %s failed: %s" % (mid[:8], n, out[:200]))
                return None
        import decode  # noqa: E402  (tools/replay)
        res = decode.decode(path)["result"]
        return {"a": res.get("a_titanium_collected"), "b": res.get("b_titanium_collected"), "turns": res.get("turns"),
                "win_condition": res.get("win_condition")}

    # ------------------------------------------------------------ compare
    def games(self):
        out = []
        for r in read_jsonl(self.log_path):
            if not r.get("match_id"):
                continue
            info = read_json(self.info_path(r["match_id"]))
            if not info or info.get("match", {}).get("status") != "complete":
                continue
            m = info["match"]
            if m.get("teamAId") == self.our:
                us, them = "A", "B"
            elif m.get("teamBId") == self.our:
                us, them = "B", "A"
            else:
                continue
            version = m.get("team%sVersion" % us)
            key_sub = r.get("pin_match") or m["id"]
            for g in info.get("games", []):
                w = g.get("winnerId")
                d = 0.5 if w is None else (1.0 if w == self.our else 0.0)
                if g.get("winCondition") in DECISIVE:
                    share = d
                else:
                    ti = read_json(self.ti_path(m["id"], g["gameNumber"]))
                    if ti is None or ti.get("a") is None or ti.get("b") is None:
                        share = None
                    else:
                        a, b = (ti["a"], ti["b"]) if us == "A" else (ti["b"], ti["a"])
                        share = 0.5 if a + b == 0 else a / float(a + b)
                out.append({"version": version, "version_at_send": r.get("our_version_at_send"), "set": r.get("set"),
                            "team": m.get("team%sName" % them), "team_id": m.get("team%sId" % them), "sub": key_sub,
                            "map": g.get("mapName"), "seat": us, "d": d, "share": share, "cond": g.get("winCondition"),
                            "match_id": m["id"], "game": g.get("gameNumber")})
        return out

    def compare(self, va, vb, set_name=None):
        gs = self.games()
        if set_name:
            # (opponent, map) pairs of the set, not only its opponents: band and band_holdout share the same pinned
            # teams, so filtering by team alone pooled the band maps into band_holdout (found 2026-11-22, G8).
            pairs = {(e["team_id"], m) for e in self.get_set(set_name) for m in e.get("maps", [])}
            gs = [g for g in gs if (g["team_id"], g["map"]) in pairs]
        warn = [g for g in gs if g["version_at_send"] is not None and g["version_at_send"] != g["version"]]
        blocks = {}
        for g in gs:
            if g["version"] not in (va, vb):
                continue
            blocks.setdefault((g["team_id"], g["sub"], g["map"]), {va: [], vb: []})[g["version"]].append(g)
        rows = []
        for k, v in sorted(blocks.items(), key=lambda kv: (kv[1][va] or kv[1][vb])[0]["team"] + kv[0][2]):
            if not v[va] or not v[vb]:
                continue
            da = mean([g["d"] for g in v[va]])
            db = mean([g["d"] for g in v[vb]])
            sa = [g["share"] for g in v[va]]
            sb = [g["share"] for g in v[vb]]
            dm = None if None in sa or None in sb else mean(sb) - mean(sa)
            team = (v[va] or v[vb])[0]["team"]
            rows.append({"team": team, "team_id": k[0], "map": k[2], "dd": db - da, "dm": dm, "da": da, "db": db,
                         "n_a": len(v[va]), "n_b": len(v[vb]),
                         "seat_a": "".join(sorted({g["seat"] for g in v[va]})), "seat_b": "".join(sorted({g["seat"] for g in v[vb]}))})
        verdict, lines = k10_verdict(rows)
        print("compare: our version %s (B) against %s (A)%s; %d paired blocks (opponent submission, map)" % (
            vb, va, (" on set " + set_name) if set_name else "", len(rows)))
        if warn:
            print("  warning: %d games whose active version at send differs from the version the platform recorded" % len(warn))
        print("  %-14s %-9s %5s %5s %7s  %s" % ("opponent", "map", "d_A", "d_B", "dm", "seats A/B"))
        for r in rows:
            print("  %-14s %-9s %5.2f %5.2f %7s  %s/%s" % (r["team"][:14], r["map"], r["da"], r["db"],
                                                          "-" if r["dm"] is None else "%+.3f" % r["dm"], r["seat_a"], r["seat_b"]))
        for line in lines:
            print("  " + line)
        print("verdict: " + verdict)
        return verdict, rows


def mean(xs):
    return sum(xs) / float(len(xs))


def se(xs):
    if len(xs) < 2:
        return None
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs))


def sign_test_p(b, c):
    """One-sided exact sign test: P(X >= b) for X ~ Binomial(b + c, 1/2)."""
    n = b + c
    if n == 0:
        return 1.0
    return sum(math.comb(n, k) for k in range(b, n + 1)) / float(2 ** n)


def k10_verdict(rows):
    """docs/operations-v1.md K10: blocks are (opponent submission, map). Pass when the mean of dm is above 2 SE, the mean of dd
is not negative, and no single opponent is clearly worse on d (its map-level mean of dd is below -2 SE, or negative with no
spread). Otherwise the champion stays: 'fail' or, with too few blocks or missing titanium, 'not judged'."""
    lines = []
    if len(rows) < MIN_BLOCKS:
        return "not judged (%d blocks < %d)" % (len(rows), MIN_BLOCKS), lines
    missing = sum(1 for r in rows if r["dm"] is None)
    if missing:
        return "not judged (%d blocks without titanium; run collect)" % missing, lines
    dd = [r["dd"] for r in rows]
    dm = [r["dm"] for r in rows]
    se_m, se_d = se(dm), se(dd)
    b = sum(1 for x in dd if x > 0)
    c = sum(1 for x in dd if x < 0)
    lines.append("dm mean %+.4f SE %.4f (detectable ~%.4f) | dd mean %+.4f SE %.4f | d pairs better %d worse %d, sign test p=%.4f" % (
        mean(dm), se_m, 2.8 * se_m, mean(dd), se_d, b, c, sign_test_p(b, c)))
    worse = []
    by_team = {}
    for r in rows:
        by_team.setdefault(r["team"], []).append(r["dd"])
    for team, xs in sorted(by_team.items()):
        m, s = mean(xs), se(xs)
        lines.append("opponent %-14s blocks %d  dd mean %+.3f SE %s" % (team[:14], len(xs), m, "-" if s is None else "%.3f" % s))
        if m < 0 and (s is None or s == 0 or m < -2 * s):
            worse.append(team)
    if worse:
        return "fail (clearly worse on d against: %s)" % ", ".join(worse), lines
    if mean(dd) < 0:
        return "fail (mean dd %+.3f < 0)" % mean(dd), lines
    if not mean(dm) > 2 * se_m:
        return "fail (mean dm %+.4f not above 2 SE = %.4f)" % (mean(dm), 2 * se_m), lines
    return "pass", lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("plan")
    a.add_argument("set")
    a.add_argument("--repeat", type=int, default=1)
    a = sub.add_parser("run")
    a.add_argument("set")
    a.add_argument("--max", type=int, default=None)
    a.add_argument("--repeat", type=int, default=1, help="play each entry until our version has played it this many times")
    a.add_argument("--purpose", choices=PURPOSES, default="verdict")
    a.add_argument("--expect", default=None, help="purpose dissect: the committed expectation file")
    a = sub.add_parser("dissect")
    a.add_argument("--team-id", required=True)
    a.add_argument("--team", default=None)
    a.add_argument("--match", default=None, help="pin this opponent submission (a match id)")
    a.add_argument("--maps", required=True, help="comma-separated, 1..%d maps" % MAX_MAPS)
    a.add_argument("--expect", required=True)
    sub.add_parser("collect")
    a = sub.add_parser("compare")
    a.add_argument("a", type=int)
    a.add_argument("b", type=int)
    a.add_argument("--set", default=None)
    args = ap.parse_args(argv)
    ops = Ops()
    if args.cmd == "plan":
        ops.plan(args.set, args.repeat)
    elif args.cmd == "run":
        ops.run(args.set, args.max, args.repeat, args.purpose, args.expect)
    elif args.cmd == "dissect":
        ops.dissect(args.team_id, [m for m in args.maps.split(",") if m], args.team, args.match, args.expect)
    elif args.cmd == "collect":
        ops.collect()
    else:
        ops.compare(args.a, args.b, args.set)


if __name__ == "__main__":
    main()
