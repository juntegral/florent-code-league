"""Residual puppet breakage in the spike-reactive branches: failed opponent SPIKE builds (PUPPET_FAIL lines whose
action is ['build', 'spike', ...]) and failed moves, in the window (R, R+25], and how the remaining loss gain splits
between games with and without a failed opponent spike build. Also the same counts for the judge's own branches.
  python3 -I residual.py > residual.out.txt"""
import json
import os
import re
import sys

ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import situations  # noqa: E402

WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/judge"
HERE = os.path.dirname(os.path.abspath(__file__))
H = 25
PF = re.compile(r"PUPPET_FAIL r(\d+) id\d+ \['(\w+)'(?:, '(\w+)')?")


def fails(path, R):
    rp = decode.read_replay(path)
    c = {"spike_build": 0, "other_build": 0, "move": 0, "other": 0}
    for r, t in enumerate(rp.get("turns", [])):
        for u in t.get("updates", []):
            if "bot_output" in u:
                for m in PF.finditer(u["bot_output"].get("stdout", "") or ""):
                    if not (R < int(m.group(1)) <= R + H):
                        continue
                    if m.group(2) == "build":
                        c["spike_build" if m.group(3) == "spike" else "other_build"] += 1
                    elif m.group(2) == "move":
                        c["move"] += 1
                    else:
                        c["other"] += 1
    return c


def main():
    games = json.load(open(os.path.join(HERE, "games.json")))
    rb = {}
    for l in open(os.path.join(HERE, "react_branches.jsonl")):
        o = json.loads(l)
        rb[(o["gid"], o["alt"])] = o
    for alt in ("local_guard", "home_clear"):
        tj, tr = {}, {}
        with_sb, without = [], []
        for g in games:
            cj = fails(os.path.join(WORK, g["gid"], "R%d" % g["R"], alt + ".replay26"), g["R"])
            cr = fails(os.path.join(HERE, "react", g["gid"], alt + ".replay26"), g["R"])
            for c, t in ((cj, tj), (cr, tr)):
                for k, v in c.items():
                    t[k] = t.get(k, 0) + v
            gain = rb[(g["gid"], "none")]["m"]["losses"] - rb[(g["gid"], alt)]["m"]["losses"]
            (with_sb if cr["spike_build"] > 0 else without).append(gain)
        print("%-12s judge-puppet fails in window %s | spike-reactive fails %s" % (alt, tj, tr))
        print("  spike-reactive gain in games WITH a failed opp spike build: n %d, mean %.2f, sum %d" % (
            len(with_sb), sum(with_sb) / max(1, len(with_sb)), sum(with_sb)))
        print("  spike-reactive gain in games WITHOUT: n %d, mean %.2f, sum %d, gains %s, sign-flip p %s" % (
            len(without), sum(without) / max(1, len(without)), sum(without), without,
            "%.4f" % situations.signflip_p(without) if len(without) >= 2 else "-"))


if __name__ == "__main__":
    main()
