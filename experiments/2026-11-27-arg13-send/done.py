"""Count finished games of the tickets of one of our versions: python3 -I experiments/2026-11-27-arg13-send/done.py 29 -> 'done/total'."""
import json, subprocess, sys
v = int(sys.argv[1]) if len(sys.argv) > 1 else 29
ids = [r["match_id"] for r in (json.loads(l) for l in open("ops/challenges.jsonl")) if r.get("our_version_at_send") == v]
done = tot = 0
for m in ids:
    out = subprocess.run([".venv/bin/fcode", "match", "info", m, "--json"], capture_output=True, text=True, timeout=60).stdout
    try:
        gs = json.loads(out)["games"]
    except Exception:
        continue
    tot += len(gs); done += sum(1 for g in gs if g.get("winnerId") or g.get("replayS3Key"))
print("%d/%d tickets=%d" % (done, tot, len(ids)))
