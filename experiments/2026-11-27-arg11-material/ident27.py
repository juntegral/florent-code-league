"""Item 1: identity summary of the 35 PKG2 server games from runs/*.json (run27.py): the upload folder pkg2 (hash fb6bb7d646d37fc1, mkup27_log.txt) rerun
against the opponent's record puppet with the server seat and mapSeed, --tle 10, first divergence vs the server replay; pkg2log (the logging copy) vs the server and
vs pkg2; CPU of our units (us per unit turn); V3ERR lines.
  python3 -I experiments/2026-11-27-arg11-material/ident27.py > ident27.md"""
import glob, json, os, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "runs", "*_game_*.json")))]
print("$ python3 -I experiments/2026-11-27-arg11-material/ident27.py > experiments/2026-11-27-arg11-material/ident27.md\n")
print("games", len(rows))
print("pkg2 first divergence null:", sum(1 for r in rows if r["identity_pkg2"][-1]["first_divergence"] is None), "; reruns needed:", sum(1 for r in rows if len(r["identity_pkg2"]) > 1))
print("pkg2 result same & rounds same:", sum(1 for r in rows if r["identity_pkg2"][-1]["result"][0] == r["identity_pkg2"][-1]["result"][1] and len(set(r["identity_pkg2"][-1]["rounds"])) == 1))
print("pkg2log vs server null:", sum(1 for r in rows if r["identity_pkg2log"]["first_divergence_vs_server"] is None), "; pkg2log vs pkg2 null:", sum(1 for r in rows if r["identity_pkg2log"]["first_divergence_vs_pkg2"] is None), "; result_same:", sum(1 for r in rows if r["identity_pkg2log"]["result_same"]))
print("tle sum (our units, pkg2 run):", sum(r["identity_pkg2"][-1]["cpu"]["tle"] for r in rows), "; v3err sum:", sum(r["identity_pkg2"][-1]["v3err"] for r in rows))
p99 = [r["identity_pkg2"][-1]["cpu"]["p99"] for r in rows]
mx = [r["identity_pkg2"][-1]["cpu"]["max"] for r in rows]
print("unit-turn exec us: per-game p99 median %s, max over games of p99 %s, max single turn %s (local machine, two to four games at once)" % (statistics.median(p99), max(p99), max(mx)))
print("\n| game | opponent | map | seat | rounds server / local | result | first divergence (pkg2 / pkg2log vs server / pkg2log vs pkg2) | p99 us | max us | tle |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    i = r["identity_pkg2"][-1]
    l = r["identity_pkg2log"]
    print("| %s | %s | %s | %s | %s | %s | %s / %s / %s | %s | %s | %s |" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["seat"], i["rounds"], i["result"], i["first_divergence"],
          l["first_divergence_vs_server"], l["first_divergence_vs_pkg2"], i["cpu"]["p99"], i["cpu"]["max"], i["cpu"]["tle"]))
