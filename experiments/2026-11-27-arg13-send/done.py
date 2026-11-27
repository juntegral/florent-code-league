"""Count finished games of the v28 (PKG3) tickets: python3 -I experiments/2026-11-27-arg12-send/done.py -> 'done/total'."""
import json, subprocess
ids = [json.loads(l)["match_id"] for l in open("ops/challenges.jsonl") if json.loads(l).get("our_version_at_send") == int(__import__("sys").argv[1]) if len(__import__("sys").argv) > 1 else 28]
done = tot = 0
for m in ids:
    out = subprocess.run([".venv/bin/fcode", "match", "info", m, "--json"], capture_output=True, text=True, timeout=60).stdout
    try:
        gs = json.loads(out)["games"]
    except Exception:
        continue
    tot += len(gs); done += sum(1 for g in gs if g.get("winnerId") or g.get("replayS3Key"))
print("%d/%d tickets=%d" % (done, tot, len(ids)))
