"""v49 build summary from measure.py lines: per opponent and seat, result and round (W/L; core = enemy core destroyed,
ti = round-1000 titanium), our shots by turret kind, r200 connected Ti harvesters us/them, finishing sentinels built
(DL strike.finish sentinel lines), then totals. The player under test is the entry whose name starts with argv[1]
(v49 or v44). Usage: python3 -I summary.py PREFIX MEASURE_TXT..."""
import re
import sys


def main():
    pre = sys.argv[1]
    tot = {}
    kills = []
    for f in sys.argv[2:]:
        for line in open(f):
            name = line.split(" |")[0]
            a, b, mp, sd = re.match(r"(\S+)-(\S+)-(\S+)-s(\d)\.replay", name).groups()
            seat = "A" if a.startswith(pre) and not (b.startswith(pre) and a == b and False) else "B"
            if a == b:
                seat = "A"
            opp = b if seat == "A" else a
            w, rr, cond = re.search(r"win=(\w) r=(\d+) (\w+)", line).groups()
            me = [p for p in line.split(" | ") if p.startswith(seat + ":")][0]
            th = [p for p in line.split(" | ") if p.startswith(("B:" if seat == "A" else "A:"))][0]
            sh = re.search(r"shots=(\S+)", me).group(1)
            c1 = re.search(r"conn200=(\S+)", me).group(1)
            c2 = re.search(r"conn200=(\S+)", th).group(1)
            fs = re.search(r"finish:sentinel=(\d+)", me)
            res = ("W" if w == seat else "L") + rr + ("core" if cond.startswith("core") else "ti")
            print("%-6s s%s %-4s %s %-12s shots=%-22s conn200=%s/%s fin=%s" % (opp, sd, mp[:4] + seat, "", res, sh, c1, c2,
                                                                         fs.group(1) if fs else 0))
            t = tot.setdefault(opp, [0, 0])
            t[0] += w == seat
            t[1] += 1
            if w == seat and cond.startswith("core"):
                kills.append(int(rr))
    for o, (wn, n) in tot.items():
        print("total", o, "%d/%d" % (wn, n))
    print("enemy core kills", len(kills), "rounds", sorted(kills))


if __name__ == "__main__":
    main()
