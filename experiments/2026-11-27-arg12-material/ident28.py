"""Item 1 (identity) from runs/<gid>.json of run28.py: the uploaded folder pkg3 (3cb0dfb6a75c2a8e, code 9c3b0b9) rerun with the record puppet (server seat, mapSeed, --tle 10)
against the server replay (branch.fidelity: first divergence, result, rounds), the log copy pkg3log against the server and against pkg3, CPU of our units, caught exceptions;
held-out games and forbidden maps refused before decoding (counts).
  python3 -I experiments/2026-11-27-arg12-material/ident28.py > experiments/2026-11-27-arg12-material/ident28_log.txt"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402


def main():
    rs, gs = L.runs(), L.games()
    print("$ python3 -I experiments/2026-11-27-arg12-material/ident28.py")
    print("server games (tickets with our_version_at_send 28): %d; runs recorded %d; refused as held out %d; on a forbidden map %d; run errors %d" % (
        len(gs), len(rs), sum(1 for r in rs.values() if r.get("refused")), sum(1 for g in gs.values() if g["map"] in L.common.SEEN_FORBID), sum(1 for r in rs.values() if r.get("error"))))
    rows = []
    for lab, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS), ("all ten", L.common.TEN)) + tuple((t, (t,)) for t in L.common.TEN):
        sel = [r for r in rs.values() if r["team"] in teams and not r.get("refused") and not r.get("error")]
        if not sel:
            continue
        n = len(sel)
        first_none = sum(1 for r in sel if r["identity_pkg3"][0]["first_divergence"] is None)
        rer = sum(1 for r in sel if len(r["identity_pkg3"]) > 1)
        res_same = sum(1 for r in sel if r["identity_pkg3"][-1]["result"][0] == r["identity_pkg3"][-1]["result"][1] and r["identity_pkg3"][-1]["rounds"][0] == r["identity_pkg3"][-1]["rounds"][1])
        fin = sum(1 for r in sel if r["identity_pkg3"][-1]["first_divergence"] is None)
        lg = sum(1 for r in sel if r["identity_pkg3log"]["first_divergence_vs_server"] is None)
        lp = sum(1 for r in sel if r["identity_pkg3log"]["first_divergence_vs_pkg3"] is None)
        tle = sum(r["identity_pkg3"][-1]["cpu"]["tle"] for r in sel)
        v3 = sum(r["identity_pkg3"][-1]["v3err"] for r in sel)
        p99 = [r["identity_pkg3"][-1]["cpu"]["p99"] for r in sel]
        mx = [r["identity_pkg3"][-1]["cpu"]["max"] for r in sel]
        rows.append((lab, n, first_none, rer, fin, res_same, lg, lp, tle, v3, L.med(p99), max(p99), max(mx)))
    print(L.table(("group", "games", "pkg3 first divergence none (1st run)", "reruns needed", "pkg3 first divergence none (final)", "result and rounds same", "pkg3log = server", "pkg3log = pkg3", "timed-out turns", "V3ERR lines", "per-game p99 us median", "p99 max", "single turn max us"), rows))
    bad = [(r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["identity_pkg3"], r["identity_pkg3log"]) for r in rs.values() if not r.get("refused") and not r.get("error") and (r["identity_pkg3"][-1]["first_divergence"] is not None or r["identity_pkg3log"]["first_divergence_vs_server"] is not None or r["identity_pkg3log"]["first_divergence_vs_pkg3"] is not None)]
    print("\ngames with any divergence: %d" % len(bad))
    for b in bad:
        print(b)
    print("\nper game (opponent map seat | pkg3 first divergence | pkg3log vs server | result server/local | rounds server/local | p99 | max)")
    for r in sorted(rs.values(), key=lambda r: (r["team"], r["map"])):
        if r.get("refused") or r.get("error"):
            print(r["gid"], r.get("refused") or r.get("error")); continue
        i = r["identity_pkg3"][-1]
        print("%s %s %s %s | %s | %s | %s | %s | %s | %s" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["seat"], i["first_divergence"], r["identity_pkg3log"]["first_divergence_vs_server"], i["result"], i["rounds"], i["cpu"]["p99"], i["cpu"]["max"]))


if __name__ == "__main__":
    main()
