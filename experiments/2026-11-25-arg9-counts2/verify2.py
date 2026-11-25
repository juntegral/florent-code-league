"""Cross-checks of the new extraction against the old one (out/per_game.jsonl.gz of 2026-11-25-arg9-counts)."""
import gzip, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
old = {}
for l in gzip.open(os.path.join(HERE, "..", "2026-11-25-arg9-counts", "out", "per_game.jsonl.gz"), "rt"):
    r = json.loads(l); old[r["gid"]] = r
new = {}
for l in open(os.path.join(HERE, "out", "per_game2.jsonl")):
    r = json.loads(l); new[r["gid"]] = r
print("games old/new", len(old), len(new), "same ids", set(old) == set(new))
agree = dis = 0; h1same = 0; none_both = 0
for g, r in new.items():
    c5 = old[g]["res"]["c5"]; h = r["res"]["h1"]
    if (c5 is None) != (h is None):
        dis += 1; continue
    if c5 is None:
        none_both += 1; continue
    if c5["hid"] == h["hid"] and c5["first_beside"] == h["first_beside_h1"]:
        agree += 1
    else:
        dis += 1
print("H1 id and first_beside_h1 equal to old c5:", agree, "differ:", dis, "no H1 in both:", none_both)
print("walk_mismatch games:", sum(1 for r in new.values() if r["res"]["h1"] and r["res"]["h1"]["walk_mismatch"] > 0))
# conveyor deaths by spike: old expo_rows cause spike / spike+builder for conveyors vs new kills
oc = sum(1 for r in old.values() for q in r["res"]["expo_rows"] if q["kind"] == "conveyor" and q["cause"] and q["cause"].startswith("spike"))
nk = sum(1 for l in open(os.path.join(HERE, "out", "kills.jsonl")))
print("old conveyor spike deaths (expo_rows cause spike*):", oc, " new kills rows:", nk)
