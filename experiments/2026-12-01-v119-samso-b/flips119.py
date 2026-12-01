"""Per-game pairs ARM v BASE (us terms) from run117.py results (docs/build-v119-samso-b-clankers-2026-12-01.md).
  python3 -I flips119.py ARM BASE RES.jsonl [RES.jsonl ...] [--all]
Prints every pair whose us-W/L differs (or every pair with --all): opponent, map, seat, seed, base W/L r Ti, arm W/L r Ti,
guard marks of the arm (spike/mine/go/hold), errors. Last line: pairs, W->L, L->W, games with a Traceback / TLE / puppet error."""
import json
import sys


def main():
    arm, base = sys.argv[1], sys.argv[2]
    show_all = "--all" in sys.argv
    A, B = {}, {}
    for f in [x for x in sys.argv[3:] if not x.startswith("--")]:
        for line in open(f):
            o = json.loads(line)
            if o["us"] not in (arm, base) or o.get("fail"):
                continue
            k = (o["opp"].split("~")[-1].replace("pup:", ""), o["map"], o["seat"], int(o["seed"]))
            (A if o["us"] == arm else B)[k] = o
    n = wl = lw = err = 0
    for k in sorted(A):
        a, b = A[k], B.get(k)
        if b is None:
            continue
        n += 1
        e = sum(bool(x.get("tle") or x.get("tb") or x.get("pup_err")) for x in (a, b))
        err += e
        d = bool(a["us_w"]) != bool(b["us_w"])
        wl += bool(b["us_w"]) and not a["us_w"]
        lw += bool(a["us_w"]) and not b["us_w"]
        if d or show_all:
            f = lambda o: "%s r%s %s/%s" % ("W" if o["us_w"] else "L", o["turns"], o["us_ti"], o["op_ti"])
            print("%-16s %-8s %s s%-2d  base %-22s arm %-22s zg %d/%d/%d/%d%s" % (
                k[0], k[1], k[2], k[3], f(b), f(a), a.get("zg_spike", 0), a.get("zg_mine", 0), a.get("zg_go", 0),
                a.get("zg_hold", 0), "  ERR" if e else ""))
    print("pairs %d  W->L %d  L->W %d  games with errors %d" % (n, wl, lw, err))


if __name__ == "__main__":
    main()
