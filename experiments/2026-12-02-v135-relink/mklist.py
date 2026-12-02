"""Server games to measure: v90+ against the top teams, replays from the scratch caches, held-out games skipped.
python3 -I mklist.py OUT.jsonl [MINVER]"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402

TOP = ("Clankers", "TF", "Fable Maximus", "O(1)", "Pantheon")
H = holdout.Holdout(ROOT)
minv = int(sys.argv[2]) if len(sys.argv) > 2 else 90
have = {}
for d in glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays"):
    for f in os.listdir(d):
        have.setdefault(f, os.path.join(d, f))
seen = set()
n = 0
with open(sys.argv[1], "w") as out:
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        r = json.loads(line)
        if (r.get("version") or 0) < minv or r["opp"] not in TOP:
            continue
        fn = "%s_game_%d.replay26" % (r["match_id"], r["game"])
        if fn in seen or fn not in have:
            continue
        seen.add(fn)
        if H.why(r["match_id"], r["map"], r.get("opp_id")):
            continue
        out.write(json.dumps({"key": fn, "path": have[fn], "side": r["seat"], "map": r["map"], "opp": r["opp"],
                              "ver": r["version"], "us": r["result"]}) + "\n")
        n += 1
print(n)
