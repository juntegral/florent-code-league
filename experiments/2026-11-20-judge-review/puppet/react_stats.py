"""Paired effects (alternative - baseline) of local_guard / home_clear on the 23 spike-cell games against the
spike-reactive puppet (react_branches.jsonl), next to the judge's original numbers (rows.jsonl), with the judge's own
summary (t interval) and sign-flip test (tools/replay/judge.py summary, situations.signflip_p). Also counts reactive
spike shots and the reactive baseline's fidelity to the server game.
  python3 -I react_stats.py > react_stats.out.txt"""
import json
import os
import re
import sys

ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import judge  # noqa: E402
import situations  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
H = 25


def react_shots(path, R):
    rp = decode.read_replay(path)
    n = 0
    fails = 0
    pf = 0
    for r, t in enumerate(rp.get("turns", [])):
        if R < r <= R + H:
            for u in t.get("updates", []):
                if "bot_output" in u:
                    so = u["bot_output"].get("stdout", "") or ""
                    n += len(re.findall(r"PUPPET_REACT r", so))
                    fails += len(re.findall(r"PUPPET_REACT_FAIL", so))
                    pf += len(re.findall(r"PUPPET_FAIL r", so))
    return n, fails, pf


def main():
    rb = {}
    for l in open(os.path.join(HERE, "react_branches.jsonl")):
        o = json.loads(l)
        rb[(o["gid"], o["alt"])] = o
    orig = {}
    for l in open(os.path.join(ROOT, "experiments", "2026-11-20-judge", "rows.jsonl")):
        x = json.loads(l)
        if x["cell"] == judge.SPIKE_CELL:
            orig[(x["gid"], x["alt"])] = x
    games = json.load(open(os.path.join(HERE, "games.json")))
    # reactive baseline vs server
    fd = [rb[(g["gid"], "none")]["fid_vs_server"] for g in games]
    inwin = sum(1 for g, f in zip(games, fd) if f is not None and f <= g["R"] + H)
    pre = sum(1 for g, f in zip(games, fd) if f is not None and f <= g["R"])
    print("reactive baseline vs server game: diverges at or before R+25 in %d of %d games (at or before R: %d)" % (
        inwin, len(games), pre))
    print("  first divergence minus R per game: %s" % [None if f is None else f - g["R"] for g, f in zip(games, fd)])
    for alt in ("none", "local_guard", "home_clear"):
        tot = [react_shots(os.path.join(HERE, "react", g["gid"], alt + ".replay26"), g["R"]) for g in games]
        print("%-12s reactive spike shots in window %d (react fails %d), PUPPET_FAIL lines %d" % (
            alt, sum(t[0] for t in tot), sum(t[1] for t in tot), sum(t[2] for t in tot)))
    for alt in ("local_guard", "home_clear"):
        print("\n== %s (sign: + = better for us; losses sign -1, d_enemy_core sign -1, as judge.JUDGED)" % alt)
        for k, (sign, margin) in judge.JUDGED.items():
            d_new = [sign * (rb[(g["gid"], alt)]["m"][k] - rb[(g["gid"], "none")]["m"][k]) for g in games]
            d_old = [sign * (orig[(g["gid"], alt)]["alt_m"][k] - orig[(g["gid"], alt)]["base"][k]) for g in games]
            sn, so = judge.summary(d_new), judge.summary(d_old)
            print("  %-12s judge puppet: mean %+.3f [%+.3f, %+.3f] p %.4f | spike-reactive: mean %+.3f [%+.3f, %+.3f] "
                  "p %.4f" % (k, so["mean"], so["lo"], so["hi"], situations.signflip_p(d_old), sn["mean"], sn["lo"],
                              sn["hi"], situations.signflip_p(d_new)))
        bl = [rb[(g["gid"], "none")]["m"]["losses"] for g in games]
        al = [rb[(g["gid"], alt)]["m"]["losses"] for g in games]
        print("  spike-reactive losses: baseline mean %.2f, %s mean %.2f; per-game gain %s" % (
            sum(bl) / len(bl), alt, sum(al) / len(al), [b - a for b, a in zip(bl, al)]))
        ob = [orig[(g["gid"], alt)]["base"]["losses"] for g in games]
        print("  judge-puppet baseline losses mean %.2f (reactive baseline adds %.2f per game)" % (
            sum(ob) / len(ob), (sum(bl) - sum(ob)) / len(ob)))


if __name__ == "__main__":
    main()
