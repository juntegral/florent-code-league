"""Index top-7 games on all 15 rotation maps; READ-ONLY fcode (match list / match info / match replay).

Usage: python3 -I fetch.py [--per-team 40] [--max-replays 200] [--index-only]
Reuses the top-7 study's info/replay cache in the scratch dir (never in git).  Keeps matches where both sides are top-7 or one
side is us and the other top-7.  Replays are fetched only for the 8 maps the top-7 study could not open (OLD7 games are
already decoded in experiments/2026-11-29-top7-study/sides.jsonl) plus our own games.  Held-out games are never downloaded.
Writes games_index.jsonl here (one row per allowed game)."""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_mp import HERE, OLD7, ROOT, SCR, TOP7, US, blocked  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
ALLOWED = {("match", "list"), ("match", "info"), ("match", "replay")}


def fc(args, timeout=180):
    if tuple(args[:2]) not in ALLOWED:
        raise SystemExit("refused: not read-only")
    time.sleep(0.4)
    r = subprocess.run([FCODE] + args, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        sys.stderr.write("FAIL %s\n" % " ".join(args[:3]))
        return None
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-team", type=int, default=40)
    ap.add_argument("--max-replays", type=int, default=200)
    ap.add_argument("--index-only", action="store_true")
    a = ap.parse_args()
    os.makedirs(os.path.join(SCR, "info"), exist_ok=True)
    os.makedirs(os.path.join(SCR, "replays"), exist_ok=True)
    matches = {}
    for fn in os.listdir(os.path.join(SCR, "info")):
        m = json.load(open(os.path.join(SCR, "info", fn)))["match"]
        matches[m["id"]] = m
    if a.index_only:
        a.max_replays = 0
    for tid in ([] if a.index_only else list(TOP7) + [US]):
        out = fc(["match", "list", "--team", tid, "--limit", str(a.per_team if tid != US else 2 * a.per_team), "--json"])
        if not out:
            continue
        for m in json.loads(out).get("matches", []):
            if m.get("status") != "complete":
                continue
            ids = {m.get("teamAId"), m.get("teamBId")}
            if (ids <= set(TOP7)) or (US in ids and ids & set(TOP7)):
                matches.setdefault(m["id"], m)
    print("matches kept", len(matches))
    rows, n_dl = [], 0
    for m in sorted(matches.values(), key=lambda m: m.get("completedAt") or "", reverse=True):
        ip = os.path.join(SCR, "info", m["id"] + ".json")
        if not os.path.isfile(ip):
            if a.index_only:
                continue
            out = fc(["match", "info", m["id"], "--json"])
            if not out:
                continue
            open(ip, "w").write(out)
        inf = json.load(open(ip))
        m = inf["match"]
        for g in inf.get("games", []):
            mp = g.get("mapName")
            if blocked(m["id"], mp, [m.get("teamAId"), m.get("teamBId")]):
                continue
            ws = g.get("winnerSide")
            ws = ws.upper() if isinstance(ws, str) else None
            if ws not in ("A", "B") and g.get("winnerId"):
                ws = "A" if g["winnerId"] == m["teamAId"] else "B"
            rp = os.path.join(SCR, "replays", "%s_game_%s.replay26" % (m["id"], g["gameNumber"]))
            want = mp not in OLD7 or US in (m["teamAId"], m["teamBId"])
            if want and not (os.path.isfile(rp) and os.path.getsize(rp) > 0) and n_dl < a.max_replays:
                if fc(["match", "replay", m["id"], "--game", str(g["gameNumber"]), "--output", rp], timeout=300) is not None:
                    n_dl += 1
            rows.append({"match_id": m["id"], "game": g["gameNumber"], "map": mp, "completed_at": m.get("completedAt"),
                         "rated": m.get("rated"), "A": {"id": m["teamAId"], "name": m["teamAName"], "v": m.get("teamAVersion")},
                         "B": {"id": m["teamBId"], "name": m["teamBName"], "v": m.get("teamBVersion")},
                         "winner_side": ws, "win_condition": g.get("winCondition"), "rounds": g.get("turnsPlayed"),
                         "replay": rp if os.path.isfile(rp) and os.path.getsize(rp) > 0 else None})
    with open(os.path.join(HERE, "games_index.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print("games", len(rows), "with replay", sum(1 for r in rows if r["replay"]), "downloaded now", n_dl)


if __name__ == "__main__":
    main()
