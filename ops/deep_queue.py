#!/usr/bin/env python3
"""ops/deep_queue.py - the deep-reading and skim queues (docs/decisions.md 2026-11-20 20:55, "깊은 읽기의 배분").

Run after ops/intel.py and ops/process_losses.py. One call appends the games that are new since the last call; calling it
again adds nothing. Reads only local files (no platform call).

Usage:
  python3 -I ops/deep_queue.py [--since ISO]           append new items to ops/deep_queue.jsonl and ops/skim_queue.jsonl
  python3 -I ops/deep_queue.py close deep|skim MATCH N --note PATH [--result TEXT]
                                                       close an item; PATH is the note (experiments/deep-reads/<date>/<match>_<n>.md)
  python3 -I ops/deep_queue.py promote MATCH N --why TEXT
                                                       a skim item read as "new": it is closed as "promoted" and goes to the deep queue

Deep queue (every game listed is read with docs/replay-reading-draft.md):
  dissect      every game of a challenge sent with purpose "dissect" (ops/challenges.jsonl; its expectation was committed first)
  candidate    every game played by our version ops/state.json "candidate_version" (null = none): the verdict games
  new_version  ladder: the first game we lost to an opponent submission (team, version), over all of ops/results.jsonl
  lower_rated  ladder: every lost game against a team rated below us. Opponent rating: the latest loop/ladder/*-ladder.json
               snapshot fetched at or before the match's completed_at; our rating: the row's rating_before. When either is
               missing the item says "rating unknown" and goes to the deep queue anyway (conservative).
Skim queue: every other lost ladder game. A skim result is "same as known cause X" (close) or "new" (promote).
Ladder items (new_version, lower_rated, skim) are queued only for matches completed at or after --since, else ops/state.json
"deep_queue_since" (absent = all history). "First" in new_version is still decided over the whole history.
Never queued: held-out games (tools/replay/holdout.py: held-out challenge sets, held-out (opponent, map) pairs, sealed maps)
and every game whose scored_map flag is set. A game is queued once (key: match id, game number) over both queues; a game
that qualifies for the deep queue is never also put in the skim queue.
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

ORDER = ("dissect", "candidate", "new_version", "lower_rated")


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


def key(match_id, n):
    return "%s_%s" % (match_id, n)


def build(since=None):
    """(deep items, skim items) to append now, and the counts by reason."""
    st = read_json(p("ops", "state.json"), {}) or {}
    if since is None:
        since = st.get("deep_queue_since")
    candidate = st.get("candidate_version")
    ho = holdout.Holdout(ROOT)
    ladder = Ladder(ROOT)
    results = sorted(read_jsonl(p("ops", "results.jsonl")), key=lambda r: (r.get("completed_at") or "", r.get("match_id") or ""))
    challenges = {}
    for c in read_jsonl(p("ops", "challenges.jsonl")):
        if c.get("match_id") and c.get("outcome") == "sent":
            challenges[c["match_id"]] = c
    seen = {it.get("key") or key(it.get("match_id"), it.get("game"))
            for q in ("deep_queue.jsonl", "skim_queue.jsonl") for it in read_jsonl(p("ops", q))}
    created = iso(now_utc())
    first_loss = set()        # (team_id, version) whose first lost ladder game is already behind us in the walk
    deep, skim = [], []
    counts = {r: 0 for r in ORDER}
    counts.update(rating_unknown=0, held_out=0)
    for r in results:
        mid = r.get("match_id")
        opp = r.get("opponent") or {}
        tid, ver = opp.get("team_id"), opp.get("version")
        ladder_row = r.get("kind") == "ladder"
        purpose = (challenges.get(mid) or {}).get("purpose")
        recent = since is None or (r.get("completed_at") or "") >= since
        for g in sorted(r.get("games") or [], key=lambda g: g.get("n") or 0):
            n = g.get("n")
            if g.get("scored_map") or ho.why(mid, g.get("map"), tid):
                counts["held_out"] += 1
                continue
            lost = g.get("we_won") is False
            reasons = []
            if purpose == "dissect":
                reasons.append("dissect")
            if candidate is not None and r.get("our_version") == candidate:
                reasons.append("candidate")
            note = None
            r_opp = r_us = snap = None
            if ladder_row and lost:
                if ver is not None and (tid, ver) not in first_loss:
                    first_loss.add((tid, ver))
                    reasons.append("new_version")
                r_us = r.get("rating_before")
                snap, ratings = (None, None)
                if r.get("completed_at"):
                    snap, ratings = ladder.at(parse_t(r["completed_at"]))
                r_opp = (ratings or {}).get(tid)
                if r_opp is None or r_us is None:
                    note = "rating unknown"
                    reasons.append("lower_rated")
                elif r_opp < r_us:
                    reasons.append("lower_rated")
            if ladder_row and not recent:
                # ladder reserve starts at `since`; the walk above still fixed which loss was the first one
                reasons = [x for x in reasons if x not in ("new_version", "lower_rated")]
                if not reasons:
                    continue
            k = key(mid, n)
            if k in seen:
                continue
            if not reasons and not (ladder_row and lost):
                continue
            item = {"key": k, "match_id": mid, "game": n, "kind": r.get("kind"), "map": g.get("map"),
                    "opp_team": opp.get("team_name"), "opp_team_id": tid, "opp_version": ver, "our_version": r.get("our_version"),
                    "we_won": g.get("we_won"), "win_condition": g.get("win_condition"), "completed_at": r.get("completed_at"),
                    "created": created, "status": "open"}
            if ladder_row:
                item.update(rating_opp=r_opp, rating_us=r_us, rating_snapshot=snap)
            if reasons:
                item["reason"] = reasons[0]
                item["reasons"] = reasons
                if note:
                    item["rating_note"] = note
                    counts["rating_unknown"] += 1
                if "dissect" in reasons:
                    c = challenges[mid]
                    item.update(purpose="dissect", expect_path=c.get("expect_path"), expect_commit=c.get("expect_commit"))
                for x in reasons:
                    counts[x] += 1
                deep.append(item)
            else:
                item["reason"] = "other_ladder_loss"
                skim.append(item)
            seen.add(k)
    return deep, skim, counts


def oldest_open_h(rows, now):
    ages = [(now - parse_t(x["created"])).total_seconds() / 3600.0 for x in rows if x.get("status") == "open" and x.get("created")]
    return max(ages) if ages else None


def cmd_build(since):
    deep, skim, c = build(since)
    if deep:
        append_jsonl(p("ops", "deep_queue.jsonl"), deep)
    if skim:
        append_jsonl(p("ops", "skim_queue.jsonl"), skim)
    now = now_utc()
    dq, sq = read_jsonl(p("ops", "deep_queue.jsonl")), read_jsonl(p("ops", "skim_queue.jsonl"))
    od = [x for x in dq if x.get("status") == "open"]
    osk = [x for x in sq if x.get("status") == "open"]
    h = oldest_open_h(dq, now)
    print("deep_queue: +%d deep (dissect %d, candidate %d, new_version %d, lower_rated %d of which rating unknown %d), +%d skim; "
          "open deep %d%s, open skim %d; %d held-out or sealed games not queued" % (
              len(deep), c["dissect"], c["candidate"], c["new_version"], c["lower_rated"], c["rating_unknown"], len(skim),
              len(od), "" if h is None else " (oldest %.1f h)" % h, len(osk), c["held_out"]))


def find(rows, mid, n):
    for i, x in enumerate(rows):
        if x.get("match_id") == mid and str(x.get("game")) == str(n):
            return i
    return None


def cmd_close(queue, mid, n, note, result):
    path = p("ops", "%s_queue.jsonl" % queue)
    rows = read_jsonl(path)
    i = find(rows, mid, n)
    if i is None:
        raise SystemExit("no %s item %s game %s" % (queue, mid, n))
    if rows[i].get("status") != "open":
        raise SystemExit("%s item %s game %s is already %s" % (queue, mid, n, rows[i].get("status")))
    full = os.path.realpath(os.path.join(ROOT, note))
    if not (full.startswith(os.path.realpath(ROOT) + os.sep) and os.path.isfile(full)):
        raise SystemExit("note %s is not a file inside the repo" % note)
    if queue == "skim" and not result:
        raise SystemExit("a skim item is closed with --result (e.g. 'known: <cause>'); a new cause is promoted instead")
    rows[i].update(status="closed", closed_at=iso(now_utc()), note=os.path.relpath(full, os.path.realpath(ROOT)))
    if result:
        rows[i]["result"] = result
    write_jsonl(path, rows)
    print("closed %s item %s game %s" % (queue, mid, n))


def cmd_promote(mid, n, why):
    sp, dp = p("ops", "skim_queue.jsonl"), p("ops", "deep_queue.jsonl")
    rows = read_jsonl(sp)
    i = find(rows, mid, n)
    if i is None or rows[i].get("status") != "open":
        raise SystemExit("no open skim item %s game %s" % (mid, n))
    t = iso(now_utc())
    item = dict(rows[i])
    rows[i].update(status="promoted", closed_at=t, result="new: " + why)
    item.update(reason="skim_new", reasons=["skim_new"], skim_note=why, created=t, status="open")
    write_jsonl(sp, rows)
    append_jsonl(dp, [item])
    print("promoted %s game %s to the deep queue" % (mid, n))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("close", "promote"):
        ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
        sub = ap.add_subparsers(dest="cmd", required=True)
        a = sub.add_parser("close")
        a.add_argument("queue", choices=("deep", "skim"))
        a.add_argument("match")
        a.add_argument("n")
        a.add_argument("--note", required=True)
        a.add_argument("--result", default=None)
        a = sub.add_parser("promote")
        a.add_argument("match")
        a.add_argument("n")
        a.add_argument("--why", required=True)
        args = ap.parse_args(argv)
        if args.cmd == "close":
            cmd_close(args.queue, args.match, args.n, args.note, args.result)
        else:
            cmd_promote(args.match, args.n, args.why)
        return
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--since", default=None, help="queue ladder items only for matches completed at or after this ISO time")
    args = ap.parse_args(argv)
    cmd_build(args.since)


if __name__ == "__main__":
    main()
