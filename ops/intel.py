#!/usr/bin/env python3
"""ops/intel.py - one information refresh (docs/operations-v1.md cards K1-K3 inputs, section 5 features).

Usage:  python3 -I ops/intel.py            (one call = one refresh; calling it again changes nothing but the ladder snapshot)

Reads the platform with READ-ONLY fcode commands only (ladder, match list/info/replay, team search/info); any other
subcommand is refused in code (permission level 0, OPERATOR.md).  Replays and decodes of the five scoring maps
(harness/pool_split.json "score") are never downloaded.  Standard library only.

Environment (for tests and odd setups):
  OPS_ROOT        repo root (default: parent of this file's directory)
  FCODE_BIN       fcode executable (default: config "fcode", else <root>/.venv/bin/fcode)
  FLORENT_SCRATCH where replays are stored (outside the repo)
Config: ops/config.json (created with defaults if missing).
"""
import json
import os
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone

# CLAUDE.md "맵과 따로 둔 판": games on the verdict maps are counted only (docs/decisions.md 2026-11-25 01:xx)
VERDICT_MAPS = {"lofoten", "samso", "inari"}

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("OPS_ROOT") or os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))

DEFAULT_SCRATCH = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
DEFAULTS = {
    "our_team_id": "58d68446-8985-42f0-bf52-362e697f0fbb",
    "our_team_name": "meowsaurus",
    "top_n": 8,                 # ladder top N teams whose recent matches are read
    "per_team_m": 6,            # recent matches read per team
    "focus_teams": [],          # team ids studied first (set in ops/config.json)
    "focus_m": 20,              # recent matches read per focus team, processed right after ours
    "recent_opponents": 10,     # distinct recent opponents of ours that are read like top teams
    "replay_cap": 40,           # max replays downloaded per run
    "sleep_s": 1.0,             # pause between platform requests
    "timeout_s": 180,           # per command
    "curve_step": 50,           # curve sampling interval (rounds)
    "ladder_limit": 50,
    "fcode": None,
}
ALLOWED = {("ladder",), ("match", "list"), ("match", "info"), ("match", "replay"), ("team", "search"), ("team", "info")}
SCALAR_KEYS = ["first_build_round", "first_harvester_round", "first_turret_round", "first_turret_dist_own_core",
               "first_attack_round", "builders_max", "harvesters_max", "harvesters_at_100", "harvesters_at_250",
               "collected_final", "collected_at_250", "turrets_built", "launchers_built", "mines_built",
               "voltium_collected", "ammo_max", "core_hp_min", "rounds"]


def p(*a):
    return os.path.join(ROOT, *a)


def now_utc():
    return datetime.now(timezone.utc)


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
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def read_jsonl(path):
    out = []
    try:
        with open(path) as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def append_jsonl(path, rows):
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


class Intel:
    def __init__(self):
        cfg_path = p("ops", "config.json")
        cfg = read_json(cfg_path)
        if cfg is None:
            write_json(cfg_path, DEFAULTS)
            cfg = {}
        self.cfg = dict(DEFAULTS)
        self.cfg.update(cfg)
        self.fcode = os.environ.get("FCODE_BIN") or self.cfg["fcode"] or p(".venv", "bin", "fcode")
        self.scratch = os.environ.get("FLORENT_SCRATCH") or DEFAULT_SCRATCH
        self.log_path = p("ops", "intel_log.txt")
        self.us = self.cfg["our_team_id"]
        self.n_calls = 0
        self.failures = 0
        self.downloaded = 0
        self.skipped_scored = 0
        self.skipped_holdout = 0
        try:
            import holdout as _ho  # tools/replay (on sys.path above)
            self._ho = _ho.Holdout(ROOT)
        except SystemExit:
            raise
        except Exception:  # noqa: BLE001  (fail closed below: no holdout table -> decode nothing of a challenge set)
            self._ho = None
        self.new_matches = 0
        self.decoded = 0
        self.cap_hit = False
        split = read_json(p("harness", "pool_split.json"))
        try:
            # the five sealed scoring maps, and (2026-11-25) the three verdict maps (CLAUDE.md: their games are counted, never decoded)
            self.scored = set(split["split"]["score"]) | VERDICT_MAPS
        except (TypeError, KeyError):
            raise SystemExit("cannot read the scoring map list from harness/pool_split.json; refusing to run")
        if not self.scored:
            raise SystemExit("empty scoring map list; refusing to run")

    # ------------------------------------------------------------ platform calls (read only)
    def log(self, msg):
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        with open(self.log_path, "a") as f:
            f.write("%s %s\n" % (now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"), msg))

    def fail(self, what):
        self.failures += 1
        self.log("FAIL " + what)

    def run_fcode(self, args):
        key = tuple(args[:2]) if args[0] in ("match", "team") else tuple(args[:1])
        if key not in ALLOWED:
            raise SystemExit("refused: fcode %s is not a read-only command" % " ".join(args))
        if self.n_calls:
            time.sleep(float(self.cfg["sleep_s"]))
        self.n_calls += 1
        cmd = [self.fcode] + list(args)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=float(self.cfg["timeout_s"]))
        except (OSError, subprocess.TimeoutExpired) as e:
            self.fail("%s -> %s" % (" ".join(args), e))
            return None
        if r.returncode != 0:
            self.fail("%s -> EXIT %d %s" % (" ".join(args), r.returncode, (r.stderr or r.stdout).strip()[:300].replace("\n", " ")))
            return None
        return r.stdout

    def fcode_json(self, args):
        out = self.run_fcode(args + ["--json"])
        if out is None:
            return None
        try:
            return json.loads(out)
        except ValueError:
            self.fail("%s -> output is not JSON" % " ".join(args))
            return None

    # ------------------------------------------------------------ K1: ladder
    def ladder(self):
        d = self.fcode_json(["ladder", "--limit", str(self.cfg["ladder_limit"])])
        if not isinstance(d, list):
            return []
        rows = []
        for i, t in enumerate(d):
            rows.append({"rank": t.get("_rank", i + 1), "team_id": t.get("teamId"), "team_name": t.get("teamName"),
                         "rating": t.get("rating"), "matches_played": t.get("matchesPlayed"), "region": t.get("region"),
                         "ladder_banned": t.get("ladderBanned"), "dev_team": t.get("devTeam")})
        stamp = now_utc().strftime("%Y%m%dT%H%M%SZ")
        write_json(p("loop", "ladder", "%s-ladder.json" % stamp), {"fetched_at": stamp, "teams": rows})
        return rows

    # ------------------------------------------------------------ match lists and infos
    def list_matches(self, team_id, limit, stop_ids=None, max_pages=10):
        """newest-first complete matches of a team; with stop_ids, pages on until a known id appears."""
        out, cursor, pages = [], None, 0
        while pages < max_pages:
            args = ["match", "list", "--team", team_id, "--limit", str(min(100, max(1, limit)))]
            if cursor:
                args += ["--cursor", cursor]
            d = self.fcode_json(args)
            pages += 1
            if not isinstance(d, dict):
                break
            ms = d.get("matches") or []
            out += ms
            cursor = d.get("next_cursor")
            known = stop_ids is not None and any(m.get("id") in stop_ids for m in ms)
            if not cursor or not ms or stop_ids is None or known:
                break
        out = [m for m in out if m.get("status") == "complete"]
        out.sort(key=lambda m: m.get("completedAt") or m.get("createdAt") or "", reverse=True)
        return out

    def info(self, match_id):
        path = p("ops", "cache", "match_info", match_id + ".json")
        d = read_json(path)
        if d is not None:
            return d
        d = self.fcode_json(["match", "info", match_id])
        if not isinstance(d, dict) or "games" not in d:
            if d is not None:
                self.fail("match info %s -> unexpected shape" % match_id)
            return None
        if (d.get("match") or {}).get("status") == "complete":
            write_json(path, d)
        return d

    @staticmethod
    def side_of(item, team_id):
        if item.get("teamAId") == team_id:
            return "A"
        if item.get("teamBId") == team_id:
            return "B"
        return None

    def holdout_why(self, item, game):
        """reason a game must not be decoded (checked for both team ids, the conservative reading), or None."""
        if self._ho is None:
            return "holdout table unavailable"
        for tid in (item.get("teamAId"), item.get("teamBId")):
            if tid and self._ho.why(item["id"], game["map"], tid):
                return self._ho.why(item["id"], game["map"], tid)
        return None

    def game_rows(self, item, inf):
        """games of a match as normalised rows (seat by team id, winner side from the info)."""
        games = []
        for g in sorted(inf.get("games", []), key=lambda g: g.get("gameNumber", 0)):
            ws = g.get("winnerSide")
            ws = ws.upper() if isinstance(ws, str) and ws.upper() in ("A", "B") else None
            if ws is None and g.get("winnerId"):
                ws = self.side_of(item, g["winnerId"])
            games.append({"n": g.get("gameNumber"), "map": g.get("mapName"), "seed": g.get("mapSeed"), "winner_side": ws,
                          "win_condition": g.get("winCondition"), "rounds": g.get("turnsPlayed"),
                          "scored_map": g.get("mapName") in self.scored,
                          "turrets_a": g.get("turretsA"), "turrets_b": g.get("turretsB")})
        return games

    def versions(self, item, inf):
        m = (inf or {}).get("match", {})
        return {"A": item.get("teamAVersion") if item.get("teamAVersion") is not None else m.get("teamAVersion"),
                "B": item.get("teamBVersion") if item.get("teamBVersion") is not None else m.get("teamBVersion")}

    # ------------------------------------------------------------ our matches -> results.jsonl
    def our_results(self, state):
        results = read_jsonl(p("ops", "results.jsonl"))
        seen = {r["match_id"] for r in results}
        listed = self.list_matches(self.us, 100, stop_ids=seen)
        new = [m for m in listed if m["id"] not in seen]
        new.sort(key=lambda m: m.get("completedAt") or "")
        rows = []
        for m in new:
            inf = self.info(m["id"])
            if inf is None:
                continue
            seat = self.side_of(m, self.us)
            if seat is None:
                self.fail("match %s does not involve our team" % m["id"])
                continue
            opp = "B" if seat == "A" else "A"
            vers = self.versions(m, inf)
            games = self.game_rows(m, inf)
            for g in games:
                g["we_won"] = None if g["winner_side"] is None else g["winner_side"] == seat
                g["our_side"] = seat
            sc_us = m.get("score" + seat)
            sc_opp = m.get("score" + opp)
            delta = m.get("eloDelta" + seat)
            rows.append({"match_id": m["id"], "kind": "ladder" if (m.get("triggeredBy") == "ladder" or m.get("rated")) else "unrated",
                         "triggered_by": m.get("triggeredBy"), "rated": m.get("rated"),
                         "opponent": {"team_id": m.get("team%sId" % opp), "team_name": m.get("team%sName" % opp), "version": vers[opp]},
                         "our_version": vers[seat], "our_seat": seat, "score_us": sc_us, "score_opp": sc_opp,
                         "won": None if m.get("winnerId") is None else m.get("winnerId") == self.us,
                         "rating_before": m.get("rating%sBefore" % seat), "rating_change": delta,
                         "completed_at": m.get("completedAt"), "games": games})
        append_jsonl(p("ops", "results.jsonl"), rows)
        self.new_matches = len(rows)
        if rows:
            last = max(rows, key=lambda r: r["completed_at"] or "")
            state["last_match_id"] = last["match_id"]
            state["last_match_time"] = last["completed_at"]
        return read_jsonl(p("ops", "results.jsonl")), listed

    # ------------------------------------------------------------ K2: replay -> features
    def replay_path(self, match_id, n):
        return os.path.join(self.scratch, "%s_game_%s.replay26" % (match_id, n))

    def download(self, match_id, n):
        path = self.replay_path(match_id, n)
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return path
        if self.downloaded >= int(self.cfg["replay_cap"]):
            self.cap_hit = True
            return None
        os.makedirs(self.scratch, exist_ok=True)
        out = self.run_fcode(["match", "replay", match_id, "--game", str(n), "--output", path])
        if out is None:
            return None
        if not (os.path.isfile(path) and os.path.getsize(path) > 0):
            self.fail("match replay %s game %s -> no file written" % (match_id, n))
            return None
        self.downloaded += 1
        return path

    def team_features(self, g, t):
        step = int(self.cfg["curve_step"])
        D, S, sc = g["D"], g["series"][t], g["scalars"][t]
        N = g["N"]
        idx = list(range(0, N, step))
        if N and (N - 1) not in idx:
            idx.append(N - 1)

        def curve(name):
            return [[r, S[name][r]] for r in idx]
        places = [e for e in D["events"] if e[1] == "place" and e[3] == t and e[4] not in ("builder_bot", "core")]
        first_builds = [[e[0], e[4]] for e in places[:12]]
        o = "B" if t == "A" else "A"
        dmg = [e[0] for e in D["events"] if e[1] == "damage" and e[3] == o]
        atk = [e[0] for e in D["events"] if e[1] == "attack" and e[3] == t]
        fire = [e[0] for e in D["events"] if e[1] == "fire" and e[2] == t]
        first_attack = min(dmg) if dmg else None      # first round this team damaged the other team's entity
        built = D["result"]["built"][t]
        rows = D["rounds"]

        def at(name, r):
            return S[name][min(r, N - 1)] if N else None
        feat = {
            "first_builds": first_builds,
            "first_build_round": places[0][0] if places else None,
            "builders_curve": curve("builders"), "harvesters_curve": curve("harvesters"), "collected_curve": curve("collected"),
            "builders_max": max(S["builders"]) if N else None, "harvesters_max": max(S["harvesters"]) if N else None,
            "harvesters_at_100": at("harvesters", 100), "harvesters_at_250": at("harvesters", 250),
            "collected_final": S["collected"][-1] if N else None, "collected_at_250": at("collected", 250),
            "first_harvester_round": sc["first_harvester_round"], "first_delivery_round": sc["first_delivery_round"],
            "first_turret_round": sc["first_turret_round"], "first_turret_kind": sc["first_turret_kind"],
            "first_turret_dist_own_core": sc["first_turret_dist_own_core"],
            "first_attack_round": first_attack,
            "first_fire_round": fire[0] if fire else None, "first_builder_attack_round": atk[0] if atk else None,
            "built": built, "final_kinds": rows[-1][t]["kinds"] if N else {},
            "turrets_built": sum(built.get(k, 0) for k in ("gunner", "sentinel", "launcher", "spike")),
            "launchers_built": built.get("launcher", 0), "mines_built": built.get("mine", 0), "spikes_built": built.get("spike", 0),
            "mines_triggered_total": sum(1 for e in D["events"] if e[1] == "mine"),
            "voltium_collected": rows[-1][t]["voltium_collected"] if N else None,
            "ammo_max": max(r_[t]["ammo"] for r_ in rows) if N else None,
            "core_hp_min": sc["core_hp_min"], "tle_turns": sc["tle_turns"], "rounds": N,
        }
        return feat

    def make_features(self, match_id, item, inf, game, path):
        import dissect  # noqa: E402  (tools/replay, not modified)
        g = dissect.load(path + ":A", "A")
        D = g["D"]
        res = D["result"]
        # K2 rule: the decoder must reproduce the server's game result before the features are used
        problems = []
        if res["winner"] != game["winner_side"]:
            problems.append("winner decoded %s vs server %s" % (res["winner"], game["winner_side"]))
        if game["win_condition"] is not None and res["win_condition"] != game["win_condition"]:
            problems.append("win_condition decoded %s vs server %s" % (res["win_condition"], game["win_condition"]))
        if game["rounds"] is not None and res["turns"] != game["rounds"]:
            problems.append("turns decoded %s vs server %s" % (res["turns"], game["rounds"]))
        if problems:
            self.fail("decode check %s game %s -> %s" % (match_id, game["n"], "; ".join(problems)))
            return None
        vers = self.versions(item, inf)
        teams = {}
        for s in "AB":
            teams[s] = {"team_id": item.get("team%sId" % s), "team_name": item.get("team%sName" % s), "version": vers[s]}
        return {"match_id": match_id, "game": game["n"], "map": game["map"], "seed": game["seed"],
                "kind": "ladder" if (item.get("triggeredBy") == "ladder" or item.get("rated")) else "unrated",
                "completed_at": item.get("completedAt"), "winner_side": res["winner"], "win_condition": res["win_condition"],
                "rounds": res["turns"], "teams": teams,
                "features": {s: self.team_features(g, s) for s in "AB"}}

    def process_match(self, item):
        """download + decode the non-scoring games of a match; returns nothing, counts in self."""
        inf = self.info(item["id"])
        if inf is None:
            return
        for game in self.game_rows(item, inf):
            if game["scored_map"]:
                self.skipped_scored += 1
                continue
            # held-out games (challenge sets kept for verdicts, held-out (opponent, map) pairs) are never decoded:
            # only their results are kept (2026-11-22: features of band_holdout games had been written, docs/decisions.md)
            if self.holdout_why(item, game):
                self.skipped_holdout += 1
                continue
            fpath = p("ops", "features", "%s_%s.json" % (item["id"], game["n"]))
            if os.path.isfile(fpath):
                continue
            if self.cap_hit:
                continue
            path = self.download(item["id"], game["n"])
            if path is None:
                continue
            try:
                feat = self.make_features(item["id"], item, inf, game, path)
            except Exception as e:  # noqa: BLE001  (one bad replay must not stop the run)
                self.fail("decode %s game %s -> %s: %s" % (item["id"], game["n"], type(e).__name__, str(e)[:200]))
                continue
            if feat is not None:
                write_json(fpath, feat)
                self.decoded += 1

    # ------------------------------------------------------------ opponents
    @staticmethod
    def safe_name(name, tid):
        s = re.sub(r"[^\w.\-]+", "_", name or "", flags=re.UNICODE).strip("_.")
        return s or ("team-" + (tid or "unknown")[:8])

    def opp_index(self):
        idx = {}
        d = p("ops", "opponents")
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.endswith(".json"):
                    doc = read_json(os.path.join(d, fn))
                    if isinstance(doc, dict) and doc.get("team_id"):
                        idx[doc["team_id"]] = fn
        return idx

    @staticmethod
    def summarize(entries):
        feats = [e["scalars"] for e in entries.values()]
        out = {"n_games": len(feats)}
        for k in SCALAR_KEYS:
            vals = [f[k] for f in feats if isinstance(f.get(k), (int, float))]
            out[k] = {"median": statistics.median(vals), "min": min(vals), "max": max(vals), "n": len(vals)} if vals else None
        for k in ("first_turret_kind", "win_condition", "map"):
            cnt = {}
            for f in feats:
                v = f.get(k)
                if v is not None:
                    cnt[v] = cnt.get(v, 0) + 1
            out[k + "_counts"] = cnt
        return out

    def update_opponents(self, results):
        idx = self.opp_index()
        docs = {}       # team_id -> doc (loaded lazily)

        def get(tid, name):
            if tid not in docs:
                fn = idx.get(tid)
                doc = read_json(os.path.join(p("ops", "opponents"), fn)) if fn else None
                if doc is None:
                    base = self.safe_name(name, tid)
                    fn = base + ".json"
                    if fn in idx.values():
                        fn = "%s-%s.json" % (base, tid[:8])
                    idx[tid] = fn
                    doc = {"team_id": tid, "team_name": name, "versions": {}, "last_updated": None}
                doc.setdefault("versions", {})
                doc["_before"] = json.dumps({k: v for k, v in doc.items() if k != "_before"}, sort_keys=True)
                docs[tid] = doc
            if name:
                docs[tid]["team_name"] = name
            return docs[tid]

        def ver(doc, v):
            return doc["versions"].setdefault(str(v) if v is not None else "unknown",
                                              {"match_ids": [], "games": {}, "vs_us": {"matches": {}}, "summary": {}})

        for r in results:
            o = r["opponent"]
            if not o.get("team_id"):
                continue
            doc = get(o["team_id"], o.get("team_name"))
            v = ver(doc, o.get("version"))
            if r["match_id"] not in v["match_ids"]:
                v["match_ids"].append(r["match_id"])
            v["vs_us"]["matches"][r["match_id"]] = {"kind": r["kind"], "completed_at": r["completed_at"], "score_us": r["score_us"],
                                                     "score_opp": r["score_opp"], "we_won": r["won"], "our_version": r["our_version"],
                                                     "maps_we_lost": [g["map"] for g in r["games"] if g["we_won"] is False]}
        fdir = p("ops", "features")
        for fn in sorted(os.listdir(fdir)) if os.path.isdir(fdir) else []:
            f = read_json(os.path.join(fdir, fn))
            if not isinstance(f, dict) or "teams" not in f:
                continue
            for s in "AB":
                t = f["teams"][s]
                if not t.get("team_id") or t["team_id"] == self.us:
                    continue
                doc = get(t["team_id"], t.get("team_name"))
                v = ver(doc, t.get("version"))
                if f["match_id"] not in v["match_ids"]:
                    v["match_ids"].append(f["match_id"])
                ft = f["features"][s]
                sc = {k: ft.get(k) for k in SCALAR_KEYS}
                sc.update({"first_turret_kind": ft.get("first_turret_kind"), "win_condition": f["win_condition"], "map": f["map"]})
                v["games"]["%s_%s" % (f["match_id"], f["game"])] = {
                    "match_id": f["match_id"], "game": f["game"], "map": f["map"], "seed": f["seed"], "seat": s,
                    "kind": f["kind"], "completed_at": f["completed_at"], "won": f["winner_side"] == s if f["winner_side"] else None,
                    "win_condition": f["win_condition"], "features_file": "ops/features/%s" % fn, "scalars": sc,
                    "vs_us": any(x["team_id"] == self.us for x in f["teams"].values())}
        for tid, doc in docs.items():
            before = doc.pop("_before")
            for v in doc["versions"].values():
                v["match_ids"] = sorted(set(v["match_ids"]))
                vm = v["vs_us"]["matches"]
                v["vs_us"].update({"n_matches": len(vm), "we_won": sum(1 for m in vm.values() if m["we_won"] is True),
                                   "we_lost": sum(1 for m in vm.values() if m["we_won"] is False)})
                v["summary"] = self.summarize(v["games"]) if v["games"] else {}
            last = doc.pop("last_updated", None)
            now_state = json.dumps({k: x for k, x in doc.items()}, sort_keys=True)
            before_d = json.loads(before)
            before_d.pop("last_updated", None)
            if now_state != json.dumps(before_d, sort_keys=True):
                last = now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
            doc["last_updated"] = last
            write_json(os.path.join(p("ops", "opponents"), idx[tid]), doc)

    # ------------------------------------------------------------ losses
    def losses(self, results, state):
        done = set(state.get("losses_queued", []))
        rows = []
        for r in results:
            for g in r["games"]:
                key = "%s_%s" % (r["match_id"], g["n"])
                if g["scored_map"] or g["we_won"] is not False or key in done:
                    continue
                path = self.replay_path(r["match_id"], g["n"])
                rows.append({"key": key, "match_id": r["match_id"], "game": g["n"], "map": g["map"], "seed": g["seed"],
                             "opponent": r["opponent"], "our_version": r["our_version"], "our_seat": g["our_side"],
                             "winner_side": g["winner_side"], "win_condition": g["win_condition"], "rounds": g["rounds"],
                             "kind": r["kind"], "completed_at": r["completed_at"],
                             "features_file": "ops/features/%s.json" % key if os.path.isfile(p("ops", "features", key + ".json")) else None,
                             "replay_path": path if os.path.isfile(path) else None})
                done.add(key)
        append_jsonl(p("ops", "losses_pending.jsonl"), rows)
        state["losses_queued"] = sorted(done)
        return len(rows)

    # ------------------------------------------------------------ main
    def run(self):
        t0 = time.time()
        state = read_json(p("ops", "state.json"), {}) or {}
        ladder = self.ladder()
        results, our_listed = self.our_results(state)
        # targets: our matches first (both teams' features), then top teams, then our recent opponents
        queue = []
        seen = set()

        def add(item):
            if item["id"] not in seen:
                seen.add(item["id"])
                queue.append(item)
        for m in our_listed:
            add(m)
        top = [t for t in ladder if t.get("team_id") and t["team_id"] != self.us and not t.get("ladder_banned")][:int(self.cfg["top_n"])]
        recent = []
        for r in sorted(results, key=lambda r: r["completed_at"] or "", reverse=True):
            tid = r["opponent"].get("team_id")
            if tid and tid not in recent:
                recent.append(tid)
            if len(recent) >= int(self.cfg["recent_opponents"]):
                break
        team_ids = []
        for tid in [t["team_id"] for t in top] + recent:
            if tid not in team_ids and tid != self.us:
                team_ids.append(tid)
        focus = [t for t in (self.cfg.get("focus_teams") or []) if t != self.us]
        for tid in focus:
            for m in self.list_matches(tid, int(self.cfg.get("focus_m", 20)))[:int(self.cfg.get("focus_m", 20))]:
                add(m)
        for tid in team_ids:
            if tid in focus:
                continue
            for m in self.list_matches(tid, int(self.cfg["per_team_m"]))[:int(self.cfg["per_team_m"])]:
                add(m)
        # our recent matches first, then the focus teams' matches, then the rest
        def _order(m):
            ids = (m.get("teamAId"), m.get("teamBId"))
            return 0 if self.us in ids else (1 if any(t in ids for t in focus) else 2)
        queue.sort(key=_order)
        for m in queue:
            if self.cap_hit:
                break
            self.process_match(m)
        self.update_opponents(results)
        n_loss = self.losses(results, state)
        write_json(p("ops", "state.json"), state)
        summary = ("intel: new_matches=%d downloaded=%d decoded=%d skipped_scored_games=%d skipped_holdout_games=%d failures=%d new_losses=%d%s calls=%d secs=%.0f"
                   % (self.new_matches, self.downloaded, self.decoded, self.skipped_scored, self.skipped_holdout, self.failures, n_loss,
                      " replay_cap_hit" if self.cap_hit else "", self.n_calls, time.time() - t0))
        self.log(summary)
        print(summary)


def main():
    Intel().run()


if __name__ == "__main__":
    main()
