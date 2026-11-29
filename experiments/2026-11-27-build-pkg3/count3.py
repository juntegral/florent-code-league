"""Counts of the package-3 build (machine work, no verdict) over runs/<gid>.json of run3.py and the stderr files in scratch
WORK/<gid>/: identity S1 (off = server; baselog = server), S2 (one part alone = server before the part's first line), S3
(C3 alone = server in a game with no `lau known`), the log copy = the upload copy (plain_vs_log), caught exceptions, CPU, and
the smoke facts of the PKG3 counted run (react puppet from r_div - 1; and, for comparison, the record run) per opponent
against the bands of docs/selection-argument-12.md 12.8 (stated as facts, not a verdict).
  FLORENT_SCRATCH=<scratch>/florent python3 -I experiments/2026-11-27-build-pkg3/count3.py > experiments/2026-11-27-build-pkg3/count.md"""
import collections, glob, json, os, re, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.dirname(os.environ.get("FLORENT_SCRATCH") or "")
WORK = os.path.join(SCR, "pkg3", "srv")
RX = re.compile(r"^DL pkg3 (\S+) (\S+)?\s*r(\d+) (\S+) u(\d+) (-?\d+),(-?\d+) ?(.*)$")
OPP = ("EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus")


def lines(path):
    out = []
    for l in open(path):
        if not l.startswith("DL pkg3 "):
            continue
        p = l.split()
        # DL pkg3 <a> [<b>] r<round> ...
        if p[3].startswith("r") and p[3][1:].isdigit():
            kind, rest = p[2], p[3:]
        else:
            kind, rest = p[2] + " " + p[3], p[4:]
        out.append((kind, int(rest[0][1:]), rest[1], " ".join(rest[2:])))
    return out


def facts(ls):
    f = {}
    first = {}
    for kind, r, who, rest in ls:
        first.setdefault(kind, r)
    f["first"] = first
    f["name"] = first.get("raid name")
    f["name_roam"] = next((1 if "roam=1" in x else 0 for k, r, w, x in ls if k == "raid name"), None)
    f["raid_spike"] = first.get("raid spike")
    f["raid_spikes"] = sum(1 for k, r, w, x in ls if k == "raid spike")
    f["raid_spikes150"] = sum(1 for k, r, w, x in ls if k == "raid spike" and r <= 150)
    ends = [(k, x) for k, r, w, x in ls if k in ("raid end", "raid closed", "raid stop")]
    f["ends"] = ["%s:%s" % (k.split()[1], re.search(r"why=(\S+)", x).group(1)) for k, x in ends]
    f["pass_spike"] = first.get("pass spike")
    f["pass_spikes"] = sum(1 for k, r, w, x in ls if k == "pass spike")
    f["pass_spike300"] = min([r for k, r, w, x in ls if k == "pass spike" and r <= 300], default=None)
    f["pass_skip"] = first.get("pass skip")
    f["pass_none_reach"] = sum(int(re.search(r"reach=(\d+)", x).group(1)) for k, r, w, x in ls if k == "pass none")
    for k in ("lau known", "lau avoid", "lau forced", "lau refuse", "lau stepoff", "lau noexit", "lau stand_drop"):
        f[k.split()[1]] = sum(1 for kk, r, w, x in ls if kk == k)
    f["wait"] = [x for k, r, w, x in ls if k == "raid wait"]
    ws = [x for k, r, w, x in ls if k == "raid waitsum"]
    f["waitsum_last"] = ws[-1] if ws else None
    f["pauses"] = collections.Counter(re.search(r"why=(\S+)", x).group(1) for k, r, w, x in ls if k == "raid pause")
    return f


def main():
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-build-pkg3/count3.py")
    rows = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(HERE, "runs", "*.json")))]
    print("\ngames %d (refused %d, errors %d)" % (len(rows), sum(1 for r in rows if r.get("refused")), sum(1 for r in rows if r.get("error"))))
    rows = [r for r in rows if not r.get("refused") and not r.get("error")]
    # ---- identity
    s1 = sum(1 for r in rows if r["off"]["first_divergence"] is None and r["off"]["result"][0] == r["off"]["result"][1]
             and r["off"]["rounds"][0] == r["off"]["rounds"][1])
    bl = sum(1 for r in rows if r["rec"]["baselog"]["r_div"] is None)
    print("\n## S1 (bundle off = base26 = the server game)\n")
    print("- off (PKG3_BASE + MARK) record run = server game (no first divergence, same result and rounds): %d / %d" % (s1, len(rows)))
    print("- baselog (PKG3_BASE + MARK + LOG) record run, r_div None: %d / %d" % (bl, len(rows)))
    print("- plain upload copy (PKG3 + MARK) = log copy (PKG3 + MARK + LOG) on the counted run (no first divergence): %d / %d" % (
        sum(1 for r in rows if r["on"]["plain_vs_log_first_divergence"] is None), len(rows)))
    print("\n## S2 (one part alone = base until its first line) and S3 (C3 alone, no `lau known` = base all game)\n")
    print("| part | first line | games with the line | r_div None | r_div = first | r_div = first + k (k>0) | r_div before the first line (violation) | r_div with no line (violation) |")
    print("|---|---|---|---|---|---|---|---|")
    FIRST = {"c1log": ("C1", "raid name"), "c2log": ("C2", "pass spike"), "c3log": ("C3", "lau known")}
    bad = []
    for tag, (part, fl) in FIRST.items():
        n_line = n_none = n_eq = n_after = n_before = n_noline = 0
        for r in rows:
            rc = r["rec"][tag]
            f = rc["first"].get(fl)
            d = rc["r_div"]
            if f is not None:
                n_line += 1
            if d is None:
                n_none += 1
            elif f is None:
                n_noline += 1
                bad.append((tag, r["gid"], d, None))
            elif d < f:
                n_before += 1
                bad.append((tag, r["gid"], d, f))
            elif d == f:
                n_eq += 1
            else:
                n_after += 1
        print("| %s | `%s` | %d | %d | %d | %d | %d | %d |" % (part, fl, n_line, n_none, n_eq, n_after, n_before, n_noline))
    print("\nviolations: %s" % (bad or "none"))
    # argument 12 14.1: C1's heartbeat flag (HB_ROAM, `raid roam`) changes the store before the first name; what a unit does
    # (entities and team numbers, the store left out) must stay the base's until the first `raid name`
    n1 = n1b = n1s = 0
    bad1 = []
    for r in rows:
        rc = r["rec"]["c1log"]
        f = rc["first"].get("raid name")
        fr = rc["first"].get("raid roam")
        de = rc.get("r_div_ents")
        d = rc["r_div"]
        if de is not None and (f is None or de < f):
            bad1.append((r["gid"], de, f))
        if d is not None:
            n1 += 1
            split = min(x for x in (f, fr) if x is not None) if (f is not None or fr is not None) else None
            if split is None or d < split:
                n1s += 1
                bad1.append((r["gid"], "store", d, split))
    print("C1 (14.1): record runs with a store divergence %d; store divergence before the first `raid roam` / `raid name` %d; "
          "entity divergence before the first `raid name`: %s" % (n1, n1s, [b for b in bad1 if b[1] != "store"] or "none"))
    s3 = [(r["team"], r["map"], r["rec"]["c3log"]["r_div"]) for r in rows if r["rec"]["c3log"]["first"].get("lau known") is None]
    print("\nS3: games with no `lau known` in the C3-alone record run: %d; of them r_div None: %d; by opponent: %s" % (
        len(s3), sum(1 for t, m, d in s3 if d is None), dict(collections.Counter(t for t, m, d in s3))))
    ck = [r for r in rows if r["team"] == "Cookie SE"]
    print("S3 Cookie SE window: %d games, C3-alone `lau known` in %d, r_div None in %d" % (
        len(ck), sum(1 for r in ck if r["rec"]["c3log"]["first"].get("lau known") is not None), sum(1 for r in ck if r["rec"]["c3log"]["r_div"] is None)))
    # ---- exceptions
    print("\n## caught exceptions (V3ERR lines / V3 `errors`, debug.report copies)\n")
    for tag in ("baselog", "c1log", "c2log", "c3log", "pkg3log"):
        print("- %s record: V3ERR %d, errors %d" % (tag, sum(r["rec"][tag]["v3err"] for r in rows), sum(r["rec"][tag]["report_errors"] for r in rows)))
    cr = [r["counted"] for r in rows if r["counted"].get("react_from") is not None]
    print("- pkg3log counted (react) runs %d: V3ERR %d, errors %d; plain pkg3 V3ERR %d; off V3ERR %d" % (
        len(cr), sum(c["v3err"] for c in cr), sum(c["report_errors"] for c in cr), sum(r["on"]["v3err_plain"] for r in rows),
        sum(r["off"]["v3err"] for r in rows)))
    # ---- CPU
    print("\n## CPU (our unit turns, --tle 10, local machine, two games at a time)\n")
    for k, lab in (("off", "off (server-game record run)"), ("on", "pkg3 upload copy (counted run)")):
        p99 = [r[k]["cpu"]["p99"] for r in rows]
        mx = [r[k]["cpu"]["max"] for r in rows]
        print("- %s: per-game p99 median %d, max %d; per-game max median %d, max %d; timed-out turns %d" % (
            lab, statistics.median(p99), max(p99), statistics.median(mx), max(mx), sum(r[k]["cpu"]["tle"] for r in rows)))
    # ---- smoke facts
    for label, which in (("counted run (react puppet from r_div - 1)", "counted"), ("record run (record puppet all game)", "rec")):
        print("\n## smoke facts, PKG3, %s\n" % label)
        per = []
        for r in rows:
            w = os.path.join(WORK, r["gid"])
            run = r["counted"]["run"] if which == "counted" else "rec_pkg3log"
            f = facts(lines(os.path.join(w, run + ".err")))
            per.append((r, f))
        print("| opponent | games | non-oresund | C1 name | C1 name <= r150 | C1 name round median | C1 first raid spike | C1 spike <= r150 | C2 pass spike | C2 pass spike <= r300 | C3 lau known | avoid | forced | stepoff | stand_drop | C3 avoid/stepoff/stand_drop |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        tot = collections.Counter()
        for opp in OPP + ("all",):
            sel = [(r, f) for r, f in per if opp == "all" or r["team"] == opp]
            nn = [(r, f) for r, f in sel if r["map"] != "oresund"]
            c = collections.OrderedDict()
            c["games"] = len(sel)
            c["nonores"] = len(nn)
            c["name"] = sum(1 for r, f in nn if f["name"] is not None)
            c["name150"] = sum(1 for r, f in nn if f["name"] is not None and f["name"] <= 150)
            c["name_med"] = statistics.median([f["name"] for r, f in nn if f["name"] is not None]) if c["name"] else "-"
            c["rspike"] = sum(1 for r, f in nn if f["raid_spike"] is not None)
            c["rspike150"] = sum(1 for r, f in nn if f["raid_spikes150"])
            c["pass"] = sum(1 for r, f in nn if f["pass_spike"] is not None)
            c["pass300"] = sum(1 for r, f in nn if f["pass_spike300"] is not None)
            for k in ("known", "avoid", "forced", "stepoff", "stand_drop"):
                c[k] = sum(1 for r, f in nn if f[k])
            c["c3any"] = sum(1 for r, f in nn if f["avoid"] or f["stepoff"] or f["stand_drop"])
            print("| %s | %s |" % (opp, " | ".join(str(v) for v in c.values())))
        print("\n14.1 prediction: C1 name before r150 in >= 21 of 30. bands (12.8, 30 non-oresund games of the five pinned): C1 `raid name` >= 21, C2 `pass spike` (<= r300) >= 19, C3 avoid/stepoff/stand_drop >= 5")
        nn = [(r, f) for r, f in per if r["map"] != "oresund"]
        named = [(r, f) for r, f in nn if f["name"] is not None]
        reach = [f["raid_spike"] - f["name"] for r, f in named if f["raid_spike"] is not None]
        print("\nC1 reach (12.8): named %d, first raid spike %d (%s), name -> first spike median %s rounds; ends %s; pause reasons (rounds where it changed) %s" % (
            len(named), len(reach), "%.2f" % (len(reach) / len(named)) if named else "-", statistics.median(reach) if reach else "-",
            dict(collections.Counter(e for r, f in nn for e in f["ends"])), dict(sum((f["pauses"] for r, f in nn), collections.Counter()))))
        print("C1 name round per game: %s; named through HB_ROAM (14.1, not R_IDLE): %d" % (
            sorted(f["name"] for r, f in named), sum(1 for r, f in named if f["name_roam"])))
        nonamed = [(r["team"][:8], r["map"], f["waitsum_last"]) for r, f in nn if f["name"] is None]
        print("C1 games with no name (opponent, map, last waitsum): %s" % nonamed)
        print("C2 games with no pass spike: %s" % [(r["team"][:8], r["map"], "skip" if f["pass_skip"] else "-", "reach=%d" % f["pass_none_reach"]) for r, f in nn if f["pass_spike"] is None])
        # misfire-shaped facts read off the lines themselves (12.6 w4, v5; the replay-truth ones are the verdict's tools)
        w4 = v5 = vown = 0
        for r, f in per:
            w = os.path.join(WORK, r["gid"])
            run = r["counted"]["run"] if which == "counted" else "rec_pkg3log"
            for k, rr, who, x in lines(os.path.join(w, run + ".err")):
                kv = dict(t.split("=", 1) for t in x.split() if "=" in t)
                if k == "raid spike" and int(kv["ti"]) < int(kv["hv"]):
                    w4 += 1
                if k == "pass spike" and int(kv["ti"]) < int(kv["hv"]) + int(kv["salvo"]):
                    v5 += 1
        print("lines with Ti after the spike below the harvester price: C1 (w4) %d, C2 (v5, + salvo) %d" % (w4, v5))
        print("C3 per game (non-oresund, lau known > 0): %s" % [(r["team"][:8], r["map"], {k: f[k] for k in ("known", "avoid", "forced", "refuse", "stepoff", "noexit", "stand_drop") if f[k]}) for r, f in nn if f["known"]])


if __name__ == "__main__":
    main()
