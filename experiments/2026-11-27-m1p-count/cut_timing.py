"""M1' count, part E (docs/selection-argument-11.md 15): for the 18 (ㄱ) blocked cases, when the harvester lost its connection to the core (truth,
graphfeat), in the arm run and in the base run, against R = the base's spike death; and the first of our line buildings next to the harvester
(Chebyshev 1) removed before that, with the enemy spike that fired at it (tile, Chebyshev distance to H, whether that spike is a PUPPET_RETRY
placement in the arm, and whether the base run ever had an enemy spike on that tile: "arm-only" = a spike the base never had). Also the
arm's last connected round against r_place (the base's deciding spike placement): cut before the placement = stranded in the recorded game. Facts only.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/cut_timing.py > experiments/2026-11-27-m1p-count/cut_timing.md"""
import json, os, re, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
import truth  # noqa: E402
import decode  # noqa: E402
import lib27 as L  # noqa: E402
from m1p_count import reach_series, conn  # noqa: E402

WORK = os.path.join(common.WORK27, "g")
RXR = re.compile(r"PUPPET_RETRY r(\d+) id(\d+) spike at \((\d+), (\d+)\) for \((\d+), (\d+)\)")


def last_conn_before(rs, tile, a, R):
    q = None
    for r in range(a, R + 1):
        if conn(rs, tile, r):
            q = r
    return q


def cut_cause(T, us, H, a, b):
    """our conveyors/splitters within Chebyshev 2 of H removed in [a, b], each with the enemy spikes that fired at it in its last 2 rounds."""
    out = []
    fires = {}
    for e in T.events:
        if e[1] == "fire":
            fires.setdefault((e[0], e[4], e[5]), []).append((e[2], e[3]))
    for (x, y), recs in T.blds.items():
        if L.cheb((x, y), H) > 2:
            continue
        for r0, rr, kind, team, i in recs:
            if team != us or kind not in ("conveyor", "splitter") or rr is None or not (a <= rr <= b):
                continue
            src = set()
            for q in (rr, rr - 1):
                for f in fires.get((q, x, y), ()):
                    bb = T.at(f[0], f[1], q)
                    if bb and bb[0] == "spike" and bb[1] != us:
                        src.add(f)
            out.append({"tile": (x, y), "cheb_H": L.cheb((x, y), H), "removed": rr, "spikes": sorted(src),
                        "spike_cheb_H": sorted(set(L.cheb(s, H) for s in src))})
    return sorted(out, key=lambda d: d["removed"])


def main():
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/cut_timing.py > experiments/2026-11-27-m1p-count/cut_timing.md\n")
    rows = json.load(open(os.path.join(MAT, "ga27.json")))
    print("| game | opponent | map | H | R | r_place | arm: last conn <= R (vs r_place) | base: last conn <= R | base conn at R-1 | arm: our line pieces within Cheb 2 of H removed in (last conn - 3, R + 40], with killing spike tiles (Cheb to H; retry?) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    C = Counter()
    res = []
    for row in rows:
        k = row["kill"]
        if not k or not row["death"]["blocked"]:
            continue
        x, y, r0, rd = k[0], k[1], k[2], k[3]
        g = json.load(open(os.path.join(MAT, "runs_g", row["gid"] + ".json")))
        assert g["map"] not in common.SEEN_FORBID
        pp = g["pair"]
        arm = os.path.join(WORK, row["gid"], pp["arm_run"] + ".replay26")
        base = os.path.join(WORK, row["gid"], pp["ref_run"] + ".replay26")
        us = 0 if row["seat"] == "A" else 1
        ra = reach_series(arm, row["seat"])
        rb = reach_series(base, row["seat"])
        TA = truth.Truth(arm)
        hs = [h for h in TA.blds.get((x, y), ()) if h[2] == "harvester" and h[3] == us and h[0] <= rd and (h[1] is None or h[1] > rd)]
        born = hs[0][0]
        la = last_conn_before(ra, (x, y), born, rd)
        lb = last_conn_before(rb, (x, y), r0, rd)
        ov = decode.overlays(arm)
        ret = set()
        for r, i, txt in ov["stdout"]:
            for m in RXR.finditer(txt):
                ret.add((int(m.group(3)), int(m.group(4))))
        c = row["death"]["cost"]
        zero = c["arm_connected_rounds"] == 0 and c["base_connected_rounds"] == 0
        cuts = cut_cause(TA, us, (x, y), (la if la is not None else born) - 3, rd + 40)
        TB = truth.Truth(base)
        bsp = set(v for v, recs in TB.blds.items() for rec in recs if rec[2] == "spike" and rec[3] != us)
        cells = "; ".join("%s r%d [%s]" % (d["tile"], d["removed"], ",".join("%s c%d%s%s" % (s, L.cheb(s, (x, y)), "R" if s in ret else "",
                                                                                            "" if s in bsp else " arm-only") for s in d["spikes"]))
                          for d in cuts[:4]) or "-"
        rp = k[5]
        when = "never" if la is None else ("before r_place" if la < rp else "after r_place")
        print("| %s | %s | %s | %s | %d | %d | %s (%s) | %s | %s | %s |" % (row["gid"][:8] + row["gid"][-2:], row["team"], row["map"], (x, y), rd, rp, la,
                                                                       when, lb, conn(rb, (x, y), rd - 1), cells))
        C["blocked"] += 1
        C["horizon_0_0"] += zero
        if zero:
            C["z_arm_cut_before_R"] += la is not None and la < rd
            C["z_base_cut_before_R"] += lb is None or lb < rd - 1
            C["z_first_cut_by_spike"] += bool(cuts and cuts[0]["spikes"])
            C["z_first_cut_spike_cheb2"] += bool(cuts and 2 in cuts[0]["spike_cheb_H"])
            C["z_first_cut_spike_retry"] += bool(cuts and any(s in ret for s in cuts[0]["spikes"]))
            C["z_cut_before_place"] += when == "before r_place"
            C["z_cut_after_place"] += when == "after r_place"
            C["z_never"] += when == "never"
            C["z_after_place_by_arm_only_spike"] += when == "after r_place" and bool(cuts and any(s not in bsp for s in cuts[0]["spikes"]))
        res.append({"gid": row["gid"], "team": row["team"], "R": rd, "arm_last_conn": la, "base_last_conn": lb, "zero": zero, "cuts": cuts[:6]})
    print("\ncounts:", dict(C))
    json.dump(res, open(os.path.join(HERE, "cut_timing.json"), "w"), indent=0, default=list)


if __name__ == "__main__":
    main()
