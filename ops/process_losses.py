#!/usr/bin/env python3
"""ops/process_losses.py - drain ops/losses_pending.jsonl: tag every lost game with tools/replay/losstag.py and keep the
gap ledger ops/gaps.jsonl up to date. One call processes the whole queue; calling it again changes nothing.

Usage:  python3 -I ops/process_losses.py [--limit N]

For each pending loss (rows written by ops/intel.py):
  - a game on a scoring map (harness/pool_split.json "score", and the five names in SEALED) is never downloaded or read;
    its row is dropped with status "refused_scoring_map";
  - a held-out game is never downloaded, read or tagged: (a) every game of a match logged in ops/challenges.jsonl with
    set "top5_holdout", (b) every game on a held-out map (the maps of ops/gauntlets.json set "top5_holdout", else
    HOLDOUT_MAPS) against a team of the top five (team ids of the sets "top5" and "top5_holdout"), whatever the match
    kind. Its line keeps only the result and the win condition, with "skipped": "holdout";
  - the replay is the row's replay_path, else <scratch>/<match>_game_<n>.replay26, else it is downloaded there with the
    read-only `fcode match replay` (any other subcommand is refused in code); a failed download keeps the row pending;
  - the decoded result must match the row (winner side, win condition, rounds), as in ops/intel.py (K2 rule), else the
    row is dropped with status "decode_mismatch" and the differences;
  - one line per game goes to ops/loss_tags.jsonl (status "ok": metrics and tags of losstag.py); a game whose tagging
    raises stays pending and is logged.
Then, for our ACTIVE version (ops/our_versions.json "active", else the our_version of our latest match in
ops/results.jsonl): every (opponent, tag) that appears in >= GAP_MIN tagged games opens or updates the entry
"auto:<team id>:<tag>:v<version>" in ops/gaps.jsonl (fields of docs/operations-v1.md section 4; evidence = game ids,
rounds and metric values). An entry whose status a person or agent changed from "열림" keeps that status.

Our comms layout per version (for the strike phase): ops/our_versions.json {"versions": {"<v>": {"bot", "comms"}}};
a version not listed is detected from the store (losstag.detect_layout), and then has no strike when it is not v3-like.
Environment: OPS_ROOT (repo root), FCODE_BIN (fcode), FLORENT_SCRATCH (replay folder outside the repo).
Standard library only."""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

# CLAUDE.md "맵과 따로 둔 판": games on the verdict maps are counted only (docs/decisions.md 2026-11-25 01:xx)
VERDICT_MAPS = {"lofoten", "samso", "inari"}

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("OPS_ROOT") or os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import losstag  # noqa: E402

DEFAULT_SCRATCH = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
GAP_MIN = 3
HOLDOUT_MAPS = {"lofoten", "samso", "inari"}       # ops/gauntlets.json "top5_holdout" (docs/strategy-v4.md 4-8)


def p(*a):
    return os.path.join(ROOT, *a)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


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


def write_jsonl(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def append_jsonl(path, rows):
    if rows:
        with open(path, "a") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


class Processor:
    def __init__(self):
        self.fcode = os.environ.get("FCODE_BIN") or p(".venv", "bin", "fcode")
        self.scratch = os.environ.get("FLORENT_SCRATCH") or DEFAULT_SCRATCH
        split = read_json(p("harness", "pool_split.json"))
        try:
            self.scored = set(split["split"]["score"]) | SEALED | VERDICT_MAPS  # verdict maps added 2026-11-25
        except (TypeError, KeyError):
            raise SystemExit("cannot read the scoring map list from harness/pool_split.json; refusing to run")
        vers = read_json(p("ops", "our_versions.json"), {}) or {}
        self.versions = vers.get("versions", {})
        self.active = vers.get("active")
        g = read_json(p("ops", "gauntlets.json"), {}) or {}
        sets = g.get("sets", {})
        hm = set(m for e in sets.get("top5_holdout", {}).get("entries", []) for m in e.get("maps", []))
        self.holdout_maps = hm or set(HOLDOUT_MAPS)
        self.top5 = set(e.get("team_id") for k in ("top5", "top5_holdout") for e in sets.get(k, {}).get("entries", [])
                        if e.get("team_id"))
        self.holdout_matches = set(c.get("match_id") for c in read_jsonl(p("ops", "challenges.jsonl"))
                                   if c.get("set") == "top5_holdout" and c.get("match_id"))
        try:
            import holdout as _ho  # tools/replay
            self.ho = _ho.Holdout(ROOT)
        except SystemExit:
            raise
        except Exception:  # noqa: BLE001
            self.ho = None
        self.counts = {"ok": 0, "skipped_holdout": 0, "refused_scoring_map": 0, "decode_mismatch": 0, "download_failed": 0, "error": 0}

    def log(self, msg):
        with open(p("ops", "intel_log.txt"), "a") as f:
            f.write("%s process_losses %s\n" % (now(), msg))

    def run_fcode(self, args):
        if tuple(args[:2]) != ("match", "replay"):
            raise SystemExit("refused: fcode %s is not the read-only replay download" % " ".join(args))
        try:
            r = subprocess.run([self.fcode] + list(args), capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as e:
            self.log("FAIL %s -> %s" % (" ".join(args), e))
            return False
        if r.returncode != 0:
            self.log("FAIL %s -> EXIT %d %s" % (" ".join(args), r.returncode, (r.stderr or r.stdout).strip()[:200]))
            return False
        return True

    def replay(self, row):
        rp = row.get("replay_path")
        if rp and os.path.isfile(rp) and os.path.getsize(rp) > 0:
            return rp
        path = os.path.join(self.scratch, "%s_game_%s.replay26" % (row["match_id"], row["game"]))
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return path
        os.makedirs(self.scratch, exist_ok=True)
        if not self.run_fcode(["match", "replay", row["match_id"], "--game", str(row["game"]), "--output", path]):
            return None
        if not (os.path.isfile(path) and os.path.getsize(path) > 0):
            self.log("FAIL match replay %s game %s -> no file written" % (row["match_id"], row["game"]))
            return None
        return path

    def holdout(self, row):
        if row.get("match_id") in self.holdout_matches:
            return "a: match of challenge set top5_holdout"
        if row.get("map") in self.holdout_maps and (row.get("opponent") or {}).get("team_id") in self.top5:
            return "b: held-out map against a top-five team"
        # every held-out set (band_holdout, band_b, ...), one rule shared with the replay tools (tools/replay/holdout.py)
        w = self.ho.why(row.get("match_id"), row.get("map"), (row.get("opponent") or {}).get("team_id")) if self.ho else None
        if w and not w.startswith("c:"):
            return w
        return None

    def layout(self, version):
        v = self.versions.get(str(version))
        return v.get("comms", "auto") if v else "auto"

    def one(self, row):
        """-> (line for loss_tags.jsonl or None, keep pending?)"""
        base = {k: row.get(k) for k in ("key", "match_id", "game", "map", "seed", "opponent", "our_version", "our_seat",
                                        "kind", "completed_at", "winner_side", "win_condition", "rounds")}
        base["processed_at"] = now()
        if row.get("map") in self.scored:
            base["status"] = "refused_scoring_map"
            return base, False
        why = self.holdout(row)
        if why:
            # held out: only the result and the win condition are kept (no replay is downloaded or read)
            line = {k: row.get(k) for k in ("key", "match_id", "game", "map", "opponent", "our_version", "our_seat", "kind",
                                            "completed_at", "winner_side", "win_condition")}
            line.update({"we_won": row.get("winner_side") == row.get("our_seat") if row.get("winner_side") else None,
                         "skipped": "holdout", "holdout_rule": why, "status": "skipped_holdout",
                         "processed_at": base["processed_at"]})
            return line, False
        path = self.replay(row)
        if path is None:
            self.counts["download_failed"] += 1
            return None, True
        try:
            res = losstag.analyze(path, row["our_seat"], self.layout(row.get("our_version")))
        except Exception as e:  # noqa: BLE001  (one bad replay must not stop the run)
            self.log("FAIL losstag %s -> %s: %s" % (row["key"], type(e).__name__, str(e)[:200]))
            self.counts["error"] += 1
            return None, True       # kept pending: a fixed tool tags it on a later run
        m = res["metrics"]
        probs = []
        if row.get("winner_side") and m["winner"] != row["winner_side"]:
            probs.append("winner decoded %s vs server %s" % (m["winner"], row["winner_side"]))
        if row.get("win_condition") and m["win_condition"] != row["win_condition"]:
            probs.append("win_condition decoded %s vs server %s" % (m["win_condition"], row["win_condition"]))
        if row.get("rounds") is not None and m["turns"] != row["rounds"]:
            probs.append("turns decoded %s vs server %s" % (m["turns"], row["rounds"]))
        if probs:
            base["status"] = "decode_mismatch"
            base["problems"] = probs
            return base, False
        base.update({"status": "ok", "replay_path": path, "rules": res["rules"], "thresholds": res["thresholds"],
                     "metrics": m, "tags": res["tags"]})
        return base, False

    def active_version(self):
        if self.active is not None:
            return self.active
        # the operator's expected_active (ops/state.json, checked against the platform by ops/selfcheck.py) comes first: the newest
        # result can be a short diagnostic activation of another version (2026-11-20 04:23-04:42)
        try:
            ea = json.load(open(p("ops", "state.json"))).get("expected_active")
        except (OSError, ValueError):
            ea = None
        if ea is not None:
            return ea
        rs = read_jsonl(p("ops", "results.jsonl"))
        rs = [r for r in rs if r.get("our_version") is not None]
        if not rs:
            return None
        return max(rs, key=lambda r: r.get("completed_at") or "")["our_version"]

    def update_gaps(self, tagged):
        ver = self.active_version()
        if ver is None:
            return 0, 0
        games = [t for t in tagged if t.get("status") == "ok" and t.get("our_version") == ver]
        by_opp = {}
        for t in games:
            tid = (t.get("opponent") or {}).get("team_id")
            if tid:
                by_opp.setdefault(tid, []).append(t)
        gaps = read_jsonl(p("ops", "gaps.jsonl"))
        index = {g.get("id"): k for k, g in enumerate(gaps)}
        opened = updated = 0
        for tid, ts in sorted(by_opp.items()):
            per_tag = {}
            for t in ts:
                for tg in t["tags"]:
                    per_tag.setdefault(tg["tag"], []).append((t, tg))
            for tag, items in sorted(per_tag.items()):
                keys = sorted(set(t["key"] for t, tg in items))
                if len(keys) < GAP_MIN:
                    continue
                gid = "auto:%s:%s:v%s" % (tid, tag, ver)
                name = items[0][0]["opponent"].get("team_name")
                entry = {
                    "id": gid, "source": "ops/process_losses.py (tools/replay/losstag.py %s)" % losstag.RULES_VERSION,
                    "opponent": {"team_id": tid, "team_name": name},
                    "opp_versions": sorted(set(str(t["opponent"].get("version")) for t, tg in items)),
                    "our_version": ver, "piece": tag,
                    "evidence": [{"key": t["key"], "map": t["map"], "round": tg["round"], "metric": tg["metric"],
                                  "value": tg["value"]} for t, tg in sorted(items, key=lambda z: z[0]["key"])],
                    "explains": "%d/%d" % (len(keys), len(set(t["key"] for t in ts))),
                    "principle": "미대조",
                    "status": "열림", "updated_at": now(),
                }
                if gid in index:
                    old = gaps[index[gid]]
                    entry["status"] = old.get("status", "열림")
                    entry["principle"] = old.get("principle", "미대조")
                    entry["opened_at"] = old.get("opened_at")
                    cmp_old = {k: v for k, v in old.items() if k != "updated_at"}
                    cmp_new = {k: v for k, v in entry.items() if k != "updated_at"}
                    if cmp_old != cmp_new:
                        gaps[index[gid]] = entry
                        updated += 1
                else:
                    entry["opened_at"] = entry["updated_at"]
                    index[gid] = len(gaps)
                    gaps.append(entry)
                    opened += 1
        if opened or updated:
            write_jsonl(p("ops", "gaps.jsonl"), gaps)
        return opened, updated

    def run(self, limit=None):
        pend_path = p("ops", "losses_pending.jsonl")
        tags_path = p("ops", "loss_tags.jsonl")
        pending = read_jsonl(pend_path)
        done = set(t.get("key") for t in read_jsonl(tags_path))
        keep = []
        lines = []
        n = 0
        for row in pending:
            if row.get("key") in done:
                continue            # already tagged (a row left over by an interrupted run)
            if limit is not None and n >= limit:
                keep.append(row)
                continue
            n += 1
            line, stay = self.one(row)
            if stay:
                keep.append(row)
            if line is not None:
                self.counts[line["status"]] = self.counts.get(line["status"], 0) + 1
                lines.append(line)
                done.add(row["key"])
        append_jsonl(tags_path, lines)
        write_jsonl(pend_path, keep)
        opened, updated = self.update_gaps(read_jsonl(tags_path))
        s = "process_losses: processed=%d %s still_pending=%d gaps_opened=%d gaps_updated=%d active_version=%s" % (
            n, " ".join("%s=%d" % kv for kv in sorted(self.counts.items())), len(keep), opened, updated, self.active_version())
        self.log(s)
        print(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    Processor().run(a.limit)


if __name__ == "__main__":
    main()
