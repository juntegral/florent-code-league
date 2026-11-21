#!/usr/bin/env python3
"""ops/deep_queue.py - the deep-reading queue and the ladder's target candidates (docs/decisions.md 2026-11-20 20:55, corrected
by 2026-11-20 20:59: deep reads only from our planned tickets and the verdict games; the ladder feeds target choice).

Run after ops/intel.py and ops/process_losses.py. Reads only local files (no platform call). Calling it again adds nothing new.

Usage:
  python3 -I ops/deep_queue.py                         append new items to ops/deep_queue.jsonl, rewrite ops/target_candidates.jsonl
  python3 -I ops/deep_queue.py close MATCH N --note PATH [--result TEXT]
                                                       close a deep item; PATH is its note (experiments/deep-reads/<date>/<match>_<n>.md)

Deep queue (every game listed is read with docs/replay-reading-draft.md), only two kinds:
  dissect      every game of a challenge sent with purpose "dissect" (ops/challenges.jsonl; its expectation was committed first)
  candidate    every game played by our version ops/state.json "candidate_version" (null = none): the verdict games
Ladder games are never queued for reading. They feed ops/target_candidates.jsonl, one row per team (rewritten each run; a
"status" or "note" a person or agent set on a row is kept), the teams that beat us in a ladder series
  lower_rated  while rated below us: opponent rating from the latest loop/ladder/*-ladder.json snapshot fetched at or before
               the match's completed_at, ours from the row's rating_before; when either is missing the event is kept with
               "rating unknown" (conservative), or
  new_version  with a submission version we met for the first time in that series (first row of ours, any kind, against it).
A row is a suggestion for where to send dissect tickets (docs/ticket-method.md); nothing is analysed from those ladder games.
Never queued or counted as read: held-out games (tools/replay/holdout.py: held-out challenge sets, held-out (opponent, map)
pairs, sealed maps) and games whose scored_map flag is set. The ladder record counts series results only (no replay is read);
its game counts leave out held-out and sealed games. A game is queued once (key: match id, game number).
Environment (tests): OPS_ROOT (repo root), OPS_NOW (ISO time). Standard library only."""
import argparse
import glob
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("OPS_ROOT") or os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402  (tools/replay)

KEEP = ("status", "note")      # target-candidate fields a person or agent may set; kept across runs


def p(*a):
    return os.path.join(ROOT, *a)


def parse_t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def now_utc():
    s = os.environ.get("OPS_NOW")
    return parse_t(s) if s else datetime.now(timezone.utc)


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def read_jsonl(path):
    out = []
    if os.path.isfile(path):
        with open(path) as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        pass
    return out


def write_jsonl(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def append_jsonl(path, rows):
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


class Ladder:
    """Rating of a team in the latest snapshot fetched at or before a time."""

    def __init__(self, root):
        self.snaps = []
        for f in glob.glob(os.path.join(root, "loop", "ladder", "*-ladder.json")):
            d = read_json(f)
            if not isinstance(d, dict) or not isinstance(d.get("teams"), list):
                continue
            stamp = d.get("fetched_at") or os.path.basename(f).split("-")[0]
            try:
                t = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            ratings = {x.get("team_id"): x.get("rating") for x in d["teams"] if x.get("team_id")}
            self.snaps.append((t, os.path.basename(f), ratings))
        self.snaps.sort(key=lambda s: s[0])

    def at(self, when):
        """(snapshot file, {team_id: rating}) of the latest snapshot at or before `when`, else (None, None)."""
        best = None
        for s in self.snaps:
            if s[0] <= when:
                best = s
            else:
                break
        return (best[1], best[2]) if best else (None, None)

    def latest(self):
        return (self.snaps[-1][1], self.snaps[-1][2]) if self.snaps else (None, None)


def key(match_id, n):
    return "%s_%s" % (match_id, n)


def load():
    st = read_json(p("ops", "state.json"), {}) or {}
    results = sorted(read_jsonl(p("ops", "results.jsonl")), key=lambda r: (r.get("completed_at") or "", r.get("match_id") or ""))
    challenges = {c["match_id"]: c for c in read_jsonl(p("ops", "challenges.jsonl")) if c.get("match_id") and c.get("outcome") == "sent"}
    return st, results, challenges


def build_deep(st, results, challenges, ho):
    """Deep items to append now: games of dissect tickets and of the candidate version, held-out and sealed games left out."""
    candidate = st.get("candidate_version")
    seen = {it.get("key") or key(it.get("match_id"), it.get("game")) for it in read_jsonl(p("ops", "deep_queue.jsonl"))}
    created = iso(now_utc())
    out, held = [], 0
    for r in results:
        mid = r.get("match_id")
        opp = r.get("opponent") or {}
        reasons = []
        c = challenges.get(mid) or {}
        if c.get("purpose") == "dissect":
            reasons.append("dissect")
        # verdict games are the candidate's games from OUR tickets only; its ladder games are not read (user decision
        # 2026-11-20 20:58: analyse only games from the unrated tickets we planned)
        if candidate is not None and r.get("our_version") == candidate and r.get("kind") != "ladder" and mid in challenges:
            reasons.append("candidate")
        if not reasons:
            continue
        for g in sorted(r.get("games") or [], key=lambda g: g.get("n") or 0):
            n = g.get("n")
            if g.get("scored_map") or ho.why(mid, g.get("map"), opp.get("team_id")):
                held += 1
                continue
            k = key(mid, n)
            if k in seen:
                continue
            item = {"key": k, "match_id": mid, "game": n, "kind": r.get("kind"), "map": g.get("map"),
                    "opp_team": opp.get("team_name"), "opp_team_id": opp.get("team_id"), "opp_version": opp.get("version"),
                    "our_version": r.get("our_version"), "we_won": g.get("we_won"), "win_condition": g.get("win_condition"),
                    "completed_at": r.get("completed_at"), "created": created, "status": "open",
                    "reason": reasons[0], "reasons": reasons}
            if "dissect" in reasons:
                item.update(purpose="dissect", expect_path=c.get("expect_path"), expect_commit=c.get("expect_commit"))
            out.append(item)
            seen.add(k)
    return out, held


def build_targets(results, ho, ladder):
    """One row per team that beat us in a ladder series while rated below us or with a submission we met for the first time."""
    met = set()                # (team_id, version) already met in an earlier row of ours (any kind)
    teams = {}
    for r in results:
        opp = r.get("opponent") or {}
        tid, ver = opp.get("team_id"), opp.get("version")
        first_meeting = ver is not None and (tid, ver) not in met
        if ver is not None:
            met.add((tid, ver))
        if r.get("kind") != "ladder" or not tid:
            continue
        t = teams.setdefault(tid, {"team": opp.get("team_name"), "team_id": tid, "latest_version": None, "events": [],
                                   "record": {"series_w": 0, "series_l": 0, "series_d": 0, "games_w": 0, "games_l": 0,
                                              "games_excluded": 0}, "last_met": None})
        t["team"] = opp.get("team_name") or t["team"]
        if ver is not None:
            t["latest_version"] = ver
        t["last_met"] = r.get("completed_at")
        rec = t["record"]
        won = r.get("won")
        rec["series_w" if won is True else "series_l" if won is False else "series_d"] += 1
        for g in r.get("games") or []:
            if g.get("scored_map") or ho.why(r.get("match_id"), g.get("map"), tid):
                rec["games_excluded"] += 1
            elif g.get("we_won") is True:
                rec["games_w"] += 1
            elif g.get("we_won") is False:
                rec["games_l"] += 1
        if won is not False:
            continue
        r_us = r.get("rating_before")
        snap, ratings = ladder.at(parse_t(r["completed_at"])) if r.get("completed_at") else (None, None)
        r_opp = (ratings or {}).get(tid)
        reasons = []
        note = None
        if r_opp is None or r_us is None:
            reasons.append("lower_rated")
            note = "rating unknown"
        elif r_opp < r_us:
            reasons.append("lower_rated")
        if first_meeting:
            reasons.append("new_version")
        if reasons:
            ev = {"match_id": r.get("match_id"), "completed_at": r.get("completed_at"), "reasons": reasons, "opp_version": ver,
                  "our_version": r.get("our_version"), "score": "%s-%s" % (r.get("score_us"), r.get("score_opp")),
                  "rating_opp": r_opp, "rating_us": r_us, "rating_snapshot": snap}
            if note:
                ev["rating_note"] = note
            t["events"].append(ev)
    latest_snap, latest = ladder.latest()
    rows = []
    for tid, t in teams.items():
        if not t["events"]:
            continue
        reasons = []
        for ev in t["events"]:
            for x in ev["reasons"]:
                if x not in reasons:
                    reasons.append(x)
        t.update(reason=reasons[0], reasons=reasons, first_seen=t["events"][0]["completed_at"],
                 last_seen=t["events"][-1]["completed_at"], rating_latest=(latest or {}).get(tid), rating_latest_snapshot=latest_snap,
                 rating_unknown_events=sum(1 for ev in t["events"] if ev.get("rating_note")))
        rows.append(t)
    rows.sort(key=lambda t: (t["last_seen"] or ""), reverse=True)
    return rows


def oldest_open_h(rows, now):
    ages = [(now - parse_t(x["created"])).total_seconds() / 3600.0 for x in rows if x.get("status") == "open" and x.get("created")]
    return max(ages) if ages else None


def cmd_build():
    st, results, challenges = load()
    ho = holdout.Holdout(ROOT)
    deep, held = build_deep(st, results, challenges, ho)
    if deep:
        append_jsonl(p("ops", "deep_queue.jsonl"), deep)
    tpath = p("ops", "target_candidates.jsonl")
    old = {r.get("team_id"): r for r in read_jsonl(tpath)}
    targets = build_targets(results, ho, Ladder(ROOT))
    for t in targets:
        for f in KEEP:
            if f in (old.get(t["team_id"]) or {}):
                t[f] = old[t["team_id"]][f]
        t.setdefault("status", "suggested")
    write_jsonl(tpath, targets)
    dq = read_jsonl(p("ops", "deep_queue.jsonl"))
    od = [x for x in dq if x.get("status") == "open"]
    h = oldest_open_h(dq, now_utc())
    n_dis = sum(1 for x in deep if "dissect" in x["reasons"])
    n_can = sum(1 for x in deep if "candidate" in x["reasons"])
    n_low = sum(1 for t in targets if "lower_rated" in t["reasons"])
    n_new = sum(1 for t in targets if "new_version" in t["reasons"])
    print("deep_queue: +%d deep (dissect %d, candidate %d; %d held-out or sealed left out), open deep %d%s; "
          "target candidates %d teams (lower_rated %d, new_version %d)" % (
              len(deep), n_dis, n_can, held, len(od), "" if h is None else " (oldest %.1f h)" % h, len(targets), n_low, n_new))


def find(rows, mid, n):
    for i, x in enumerate(rows):
        if x.get("match_id") == mid and str(x.get("game")) == str(n):
            return i
    return None


def cmd_close(mid, n, note, result):
    path = p("ops", "deep_queue.jsonl")
    rows = read_jsonl(path)
    i = find(rows, mid, n)
    if i is None:
        raise SystemExit("no deep item %s game %s" % (mid, n))
    if rows[i].get("status") != "open":
        raise SystemExit("deep item %s game %s is already %s" % (mid, n, rows[i].get("status")))
    full = os.path.realpath(os.path.join(ROOT, note))
    if not (full.startswith(os.path.realpath(ROOT) + os.sep) and os.path.isfile(full)):
        raise SystemExit("note %s is not a file inside the repo" % note)
    rows[i].update(status="closed", closed_at=iso(now_utc()), note=os.path.relpath(full, os.path.realpath(ROOT)))
    if result:
        rows[i]["result"] = result
    write_jsonl(path, rows)
    print("closed deep item %s game %s" % (mid, n))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("close")
    a.add_argument("match")
    a.add_argument("n")
    a.add_argument("--note", required=True)
    a.add_argument("--result", default=None)
    args = ap.parse_args(argv)
    if args.cmd == "close":
        cmd_close(args.match, args.n, args.note, args.result)
    else:
        cmd_build()


if __name__ == "__main__":
    main()
