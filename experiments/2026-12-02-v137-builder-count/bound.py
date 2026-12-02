"""v137: is our builder count the binding limit? 25-round windows from r100 (bcount.py "wins").

Usage: python3 -I bound.py BC.jsonl
Per window of a team:
  hands   every living builder acted >= 3 rounds in the window (all busy) and the window's min stock >= 100
          (a builder + a harvester at early scale): one more builder would have had money and, likely, work
  money   min stock >= 300 and at most half the builders busy: money and hands were there, the work was not
  poor    min stock < 100
  short   min stock >= 100 and fewer than 4 builders alive at r0 (bots.n_open = 4): the stock paid a builder the
          whole window and the team was below its own opening count
  other   the rest
Printed per group (opponent, map seat, result): share of windows by label, ours and theirs, and the mean count of
enemy builders near my core in "money" windows.
"""
import collections
import json
import sys

SEALED = ("inari", "varanger", "oresund")    # docs/mapclass-2026-12-01.md: race maps, the builder count is set by design


def label(w):
    r0, alive, busy, smin, harv, ne = w
    if smin < 100:
        return "poor"
    if alive < 4:
        return "short"
    if alive and busy == alive:
        return "hands"
    if smin >= 300 and busy * 2 <= alive:
        return "money"
    return "other"


def main():
    G = [json.loads(l) for l in open(sys.argv[1])]
    for title, key in (("opponent", lambda g: g["opp"]), ("our result", lambda g: "W" if g["result"] == 1.0 else "L"),
                       ("map seat", lambda g: "%s %s" % (g["map"], g["seat"])),
                       ("all (sealed maps apart)", lambda g: "sealed" if g["map"] in SEALED else "not sealed")):
        groups = collections.defaultdict(list)
        for g in G:
            groups[key(g)].append(g)
        print("\n## by", title)
        print("| group | n | windows us | hands % us/op | money % us/op | poor % us/op | short % us/op | other % us/op | "
              "money: stock mean us | money: alive/busy us |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for k in sorted(groups):
            gs = groups[k]
            cnt = {}
            extra = []
            for side in ("us", "op"):
                c = collections.Counter()
                for g in gs:
                    for w in g[side]["wins"]:
                        if w[0] < 100:
                            continue
                        lb = label(w)
                        c[lb] += 1
                        if side == "us" and lb == "money":
                            extra.append(w)
                cnt[side] = c
            nu = sum(cnt["us"].values())
            no = sum(cnt["op"].values())

            def pc(side, lb):
                n = nu if side == "us" else no
                return "-" if not n else "%.0f" % (100.0 * cnt[side][lb] / n)
            ms = "%.0f" % (sum(w[3] for w in extra) / len(extra)) if extra else "-"
            ab = "%.1f/%.1f" % (sum(w[1] for w in extra) / len(extra), sum(w[2] for w in extra) / len(extra)) \
                if extra else "-"
            print("| %s | %d | %d | %s / %s | %s / %s | %s / %s | %s / %s | %s / %s | %s | %s |" % (
                k, len(gs), nu, pc("us", "hands"), pc("op", "hands"), pc("us", "money"), pc("op", "money"),
                pc("us", "poor"), pc("op", "poor"), pc("us", "short"), pc("op", "short"), pc("us", "other"),
                pc("op", "other"), ms, ab))


if __name__ == "__main__":
    main()
