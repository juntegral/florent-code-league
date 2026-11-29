"""Fetch recent matches of the top-7 teams with READ-ONLY fcode commands (match list / match info / match replay).

Usage: python3 -I experiments/2026-11-29-top7-study/fetch.py [--per-team 40] [--max-replays 160]
Keeps: complete matches where both sides are top-7 teams, or one side is us.  Games on scoring/verdict maps or held out
(tools/replay/holdout.py) are never downloaded.  Infos and replays go to the scratch dir only (never into git).
Writes experiments/2026-11-29-top7-study/games_index.jsonl (one row per allowed game: ids, map, versions, winner, rounds)."""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, TOP7, US, blocked  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
SCR = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/top7"
ALLOWED = {("match", "list"), ("match", "info"), ("match", "replay")}


def fc(args, timeout=180):
    if tuple(args[:2]) not in ALLOWED:
        raise SystemExit("refused: not read-only")
    time.sleep(0.5)
    r = subprocess.run([FCODE] + args, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        sys.stderr.write("FAIL %s\n" % " ".join(args[:3]))
        return None
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-team", type=int, default=40)
    ap.add_argument("--max-replays", type=int, default=160)
    ap.add_argument("--index-only", action="store_true", help="no network: index the cached infos and replays")
    a = ap.parse_args()
    os.makedirs(os.path.join(SCR, "info"), exist_ok=True)
    os.makedirs(os.path.join(SCR, "replays"), exist_ok=True)
    matches = {}
    if a.index_only:
        for fn in os.listdir(os.path.join(SCR, "info")):
            m = json.load(open(os.path.join(SCR, "info", fn)))["match"]
            matches[m["id"]] = m
        a.max_replays = 0
    for tid in ([] if a.index_only else TOP7):
        out = fc(["match", "list", "--team", tid, "--limit", str(a.per_team), "--json"])
        if not out:
            continue
        for m in json.loads(out).get("matches", []):
            if m.get("status") != "complete":
                continue
            ids = {m.get("teamAId"), m.get("teamBId")}
            if (ids <= set(TOP7)) or (US in ids and ids & set(TOP7)):
                matches[m["id"]] = m
    print("matches kept", len(matches))
    rows, n_dl = [], 0
    # newest first so the cap keeps current versions
    for m in sorted(matches.values(), key=lambda m: m.get("completedAt") or "", reverse=True):
        ip = os.path.join(SCR, "info", m["id"] + ".json")
        if not os.path.isfile(ip):
            out = fc(["match", "info", m["id"], "--json"])
            if not out:
                continue
            open(ip, "w").write(out)
        inf = json.load(open(ip))
        for g in inf.get("games", []):
            mp = g.get("mapName")
            if blocked(m["id"], mp, [m.get("teamAId"), m.get("teamBId")]):
                continue
            ws = g.get("winnerSide")
            ws = ws.upper() if isinstance(ws, str) else None
            if ws not in ("A", "B") and g.get("winnerId"):
                ws = "A" if g["winnerId"] == m["teamAId"] else "B"
            rp = os.path.join(SCR, "replays", "%s_game_%s.replay26" % (m["id"], g["gameNumber"]))
            if not (os.path.isfile(rp) and os.path.getsize(rp) > 0) and n_dl < a.max_replays:
                if fc(["match", "replay", m["id"], "--game", str(g["gameNumber"]), "--output", rp], timeout=300) is not None:
                    n_dl += 1
            rows.append({"match_id": m["id"], "game": g["gameNumber"], "map": mp, "completed_at": m.get("completedAt"),
                         "rated": m.get("rated"), "A": {"id": m["teamAId"], "name": m["teamAName"], "v": m.get("teamAVersion")},
                         "B": {"id": m["teamBId"], "name": m["teamBName"], "v": m.get("teamBVersion")},
                         "winner_side": ws, "win_condition": g.get("winCondition"), "rounds": g.get("turnsPlayed"),
                         "replay": rp if os.path.isfile(rp) else None})
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "games_index.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print("games", len(rows), "with replay", sum(1 for r in rows if r["replay"]), "downloaded now", n_dl)


if __name__ == "__main__":
    main()
