"""Local-gate vs server-result transfer table (experiments/2026-11-20-band-anatomy/transfer.md).

Reads only files already in the repository: loop/ledger.jsonl, the server compare outputs, local game records of the
threat bots, and the band anatomy summaries. No game is run, no replay is opened.

Units. Local d (harness/core/backend.py:8) is in [-1, 1]: in plain mode it is the candidate's head-to-head score against the
champion, (wins - losses) / 2 per seat-swapped pair, so the head-to-head win share is (1 + d) / 2; in target mode it is
d(cand vs target) - d(champ vs target), so the change in win share against the target is delta_d / 2. Local m is
share - 0.5 (target mode: a difference of shares). Server dd / dm (ops/challenge.py:359-380) are differences of win share /
titanium share per (opponent, map) block, so local delta_d / 2 and delta_m are on the server's scale.

    python3 -I experiments/2026-11-20-band-anatomy/transfer.py > experiments/2026-11-20-band-anatomy/transfer.txt
"""
import json
import os
import re
import statistics as st

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def p(*a):
    print(*a)


def path(*a):
    return os.path.join(ROOT, *a)


# ---- 1. loop ledger ----
def ledger():
    out = {}
    for line in open(path("loop/ledger.jsonl")):
        e = json.loads(line)
        if e.get("event") != "result" or e.get("smoke"):
            continue
        out[e["id"]] = e
    return out


def stage(e, name):
    for s in e["stages"]:
        if s["stage"] == name:
            return s
    return None


# ---- 2. server compare files ----
SUM_RE = re.compile(r"dm mean ([+-][0-9.]+) SE ([0-9.]+).*dd mean ([+-][0-9.]+) SE ([0-9.]+) \| d pairs better (\d+) worse (\d+)")
OPP_RE = re.compile(r"^  opponent (.+?)\s+blocks (\d+)\s+dd mean ([+-][0-9.]+) SE ([0-9.]+)")


def compare(rel):
    txt = open(path(rel)).read().splitlines()
    head = txt[0]
    summ, opps, verdict = None, [], None
    for line in txt:
        m = SUM_RE.search(line)
        if m:
            summ = dict(dm=float(m.group(1)), dm_se=float(m.group(2)), dd=float(m.group(3)), dd_se=float(m.group(4)),
                        better=int(m.group(5)), worse=int(m.group(6)))
        m = OPP_RE.match(line)
        if m:
            opps.append((m.group(1).strip(), int(m.group(2)), float(m.group(3)), float(m.group(4))))
        if line.startswith("verdict:"):
            verdict = line[len("verdict: "):]
    return head, summ, opps, verdict


# ---- 3. threat-bot economy in local games ----
def threat_stats(rel, ours_prefix):
    """Per opponent: our wins, the opponent's titanium collected by r200 (losstag ti200 of its side), our core lost."""
    agg = {}
    for line in open(path(rel)):
        g = json.loads(line)
        a, b = g["a"], g["b"]
        if a.startswith(ours_prefix) and not b.startswith(ours_prefix):
            us, them, opp = "A", "B", b
        elif b.startswith(ours_prefix) and not a.startswith(ours_prefix):
            us, them, opp = "B", "A", a
        else:
            continue
        lt = g.get("lt") or {}
        r = agg.setdefault(os.path.basename(opp.rstrip("/")), {"n": 0, "w": 0, "ti200": [], "our_core_lost": 0})
        r["n"] += 1
        r["w"] += 1 if g["res"]["winner"] == us else 0
        t = (lt.get(them) or {}).get("ti200")
        if t is not None:
            r["ti200"].append(t)
        if (lt.get(us) or {}).get("core_hp_min") == 0:
            r["our_core_lost"] += 1
    return agg


# ---- 4. band opponents' r200 titanium from the anatomy summaries ----
def band_ti200():
    out = {}
    lorem = []
    for line in open(path("experiments/2026-11-20-band-anatomy/lorem-ipsum/summary.txt")):
        if line.startswith("{"):
            d = json.loads(line)
            if d["them_ti"][2] is not None:
                lorem.append(d["them_ti"][2])
    out["Lorem Ipsum"] = lorem
    ti_re = re.compile(r"ti us \{.*?\} final \d+ \| them \{(.*?)\}")
    for team, folder in (("Big O", "big-o"), ("Pantheon", "pantheon")):
        vals = []
        for line in open(path("experiments/2026-11-20-band-anatomy", folder, "summary.txt")):
            m = ti_re.search(line)
            if m:
                d = {k.strip(" '"): int(v) for k, v in (kv.split(":") for kv in m.group(1).split(","))}
                if "200" in d:
                    vals.append(d["200"])
        out[team] = vals
    return out


def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: -v[i])
        r = [0] * len(v)
        for k, i in enumerate(order):
            r[i] = k + 1
        return r
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    return 1 - 6 * sum((a - b) ** 2 for a, b in zip(rx, ry)) / (n * (n * n - 1))


def main():
    L = ledger()
    p("== 1. loop: confirm_new (and the target's win shares) per iteration that passed or was rejected")
    p("   id   cand  champ  mode    target            m (SE)            d (SE)          win share: cand / champ vs target")
    for k in ("002", "003", "004", "005", "007", "008"):
        e = L[k]
        s = stage(e, "confirm_new") or stage(e, "select")
        mode = s.get("mode") or "plain"
        tgt = os.path.basename(e.get("target") or "-")
        ws = "-"
        if s.get("cand_vs_target"):
            ws = "%.3f / %.3f" % ((1 + s["cand_vs_target"]["d_mean"]) / 2, (1 + s["champ_vs_target"]["d_mean"]) / 2)
        elif mode == "plain":
            ws = "head-to-head cand %.3f" % ((1 + s["d_mean"]) / 2)
        p("   %s %-6s %-6s %-6s %-16s %+.4f (%.4f)  %+.3f (%.3f)  [%s, %s] %s" % (
            k, os.path.basename(e["candidate"].replace("/main.py", "")), os.path.basename(e["champion"]), mode, tgt,
            s["m_mean"], s["m_se"], s["d_mean"], s["d_se"], s["stage"], e["verdict"], ws))
    p("")
    p("== 2. loop gauntlet per opponent (cand_mean / champ_mean = win share; passed iterations)")
    for k in ("002", "003", "007", "008"):
        g = stage(L[k], "gauntlet")
        parts = ["%s %.2f/%.2f" % (o["opponent"], o["cand_mean"], o["champ_mean"]) for o in g["per_opponent"]]
        p("   %s: %s" % (k, "; ".join(parts)))
    guard = {k: stage(L[k], "champion_guard") for k in ("007", "008")}
    for k, g in guard.items():
        if g:
            p("   %s champion_guard d %+.3f (SE %.3f) -> head-to-head cand win share %.3f" % (k, g["d_mean"], g["d_se"], (1 + g["d_mean"]) / 2))
    p("")
    p("== 3. server compare outputs (judged sets)")
    server = {
        "v2": "experiments/2026-11-19-v2a-server/compare_all.txt",
        "v2/top5": "experiments/2026-11-19-v2a-server/compare_top5.txt",
        "v2/mid4": "experiments/2026-11-19-v2a-server/compare_mid4.txt",
        "v3 (run 1)/top5": "experiments/2026-11-19-v3-server/compare_top5.txt",
        "v3 (run 1)/mid4": "experiments/2026-11-19-v3-server/compare_mid4.txt",
        "v3 (2 runs)": "experiments/2026-11-19-v3-server/compare_all_repeat.txt",
        "v5b/top5_holdout": "experiments/2026-11-20-v5b-server/compare_top5_holdout.txt",
        "v5b/mid4": "experiments/2026-11-20-v5b-server/compare_mid4.txt",
        "v7a/band": "experiments/2026-11-20-v7a-server/compare_band.txt",
    }
    S = {}
    for name, rel in server.items():
        head, s, opps, verdict = compare(rel)
        S[name] = s
        p("   %-18s dm %+.4f (SE %.4f)  dd %+.4f (SE %.4f)  better %d worse %d  | %s" % (
            name, s["dm"], s["dm_se"], s["dd"], s["dd_se"], s["better"], s["worse"], verdict))
        p("      %s" % "; ".join("%s %+.3f(%.3f)" % (o[0], o[2], o[3]) for o in opps))
    p("")
    p("== 4. local effect vs server effect on one scale (local d/2 = change of win share; m = share)")
    rows = [
        # name, local d (confirm_new), local m, server set name
        ("v2", stage(L["002"], "confirm_new"), "v2"),
        ("v3", stage(L["003"], "confirm_new"), "v3 (2 runs)"),
        ("v5b", stage(L["007"], "confirm_new"), "v5b/top5_holdout"),
        ("v7a", stage(L["008"], "confirm_new"), "v7a/band"),
    ]
    xs_d, ys_d, xs_m, ys_m = [], [], [], []
    for name, s, sv in rows:
        ld, lm = s["d_mean"] / 2, s["m_mean"]
        sd, sm = S[sv]["dd"], S[sv]["dm"]
        xs_d.append(ld); ys_d.append(sd); xs_m.append(lm); ys_m.append(sm)
        p("   %-4s local d/2 %+.3f  server dd %+.3f  ratio %+.2f | local m %+.3f  server dm %+.3f  ratio %+.2f  (%s)" % (
            name, ld, sd, sd / ld, lm, sm, sm / lm, sv))
    p("   Spearman (n=4): d %+.2f, m %+.2f" % (spearman(xs_d, ys_d), spearman(xs_m, ys_m)))
    p("   note: v2 and v3 local numbers are head-to-head (v2 vs v1, v3 vs v2); v3's server number is v3 vs v1.")
    p("")
    p("== 5. eco path (v4b/v4d, not through the loop): local titanium on oresund vs the observed target")
    p("   local (experiments/2026-11-20-v4b-local/gates.txt): v4b 25080 in 12/12 games, v3 24920-24940; observed top-team")
    p("   oresund figure 25070 (experiments/2026-11-19-v2a-local/gates.txt gate (c)). Server (docs/decisions.md 02:58):")
    oa, ob, ia, ib = 4, 10, 4, 4
    p("   oresund wins %d/10 -> %d/10, inari %d/10 -> %d/10: eco_top5 dd over 10 blocks %+.2f (oresund blocks %+.2f)" % (
        oa, ob, ia, ib, ((ob - oa) / 10 * 5 + (ib - ia) / 10 * 5) / 10, (ob - oa) / 10))
    p("   local titanium gain %+.2f%% of v3's" % (100 * (25080 - 24940) / 24940.0))
    p("")
    p("== 6. threat bots in local games: our wins, their titanium by r200 (median), our core lost")
    for rel, ours in (("experiments/2026-11-20-v7-local/b_v4d.jsonl", "bots/v4d"),
                      ("experiments/2026-11-20-v7-local/x_noidle.jsonl", "bots/v7/c_report_audit_noidle"),
                      ("experiments/2026-11-20-v5-local/b_v3.jsonl", "bots/v3"),
                      ("experiments/2026-11-20-v5-local/b_v5.jsonl", "bots/v5")):
        agg = threat_stats(rel, ours)
        p("   %s (ours = %s)" % (rel, ours))
        for opp, r in sorted(agg.items()):
            med = st.median(r["ti200"]) if r["ti200"] else None
            p("      %-24s wins %2d/%2d  their Ti200 median %s  our core lost %d" % (
                opp, r["w"], r["n"], "-" if med is None else "%.0f" % med, r["our_core_lost"]))
    p("")
    p("== 7. band opponents' titanium by r200 against v4d (anatomy summaries; median, n)")
    for team, vals in band_ti200().items():
        p("   %-12s median %s  n %d  range %s-%s" % (team, "%.0f" % st.median(vals) if vals else "-", len(vals),
                                                      min(vals) if vals else "-", max(vals) if vals else "-"))
    p("   top five (experiments/2026-11-20-v5b-transfer/measure.md 4): 1780 per game; spike_raider 280")
    p("")
    p("== 8. Lorem Ipsum entrance walling across games (lorem-ipsum/pins.txt)")
    lines = [l for l in open(path("experiments/2026-11-20-band-anatomy/lorem-ipsum/pins.txt")) if l.startswith("==")]
    games = json.load(open(path("experiments/2026-11-20-band-anatomy/lorem-ipsum/record.json")))["games"]
    p("   games with an entrance conveyor replaced by an enemy barrier: %d of %d anatomised v4d games" % (len(lines), games))
    lost = {"core_destroyed": 0, "titanium_collected": 0}
    for line in open(path("experiments/2026-11-20-band-anatomy/lorem-ipsum/summary.txt")):
        if line.startswith("{"):
            d = json.loads(line)
            if not d["W"]:
                lost[d["wc"]] = lost.get(d["wc"], 0) + 1
    p("   v4d's losses to Lorem Ipsum by end condition: %s" % lost)
    p("")
    p("== 9. how much of each server effect came from oresund (the economy-script map)")
    blk = re.compile(r"^  (.{14}) (\w+)\s+([0-9.]+)\s+([0-9.]+)\s+([+-][0-9.]+)\s")
    for name in ("v2", "v2/top5", "v3 (2 runs)", "v7a/band"):
        rows = []
        for line in open(path(server[name])):
            m = blk.match(line)
            if m:
                rows.append((m.group(1).strip(), m.group(2), float(m.group(4)) - float(m.group(3)), float(m.group(5))))
        n = len(rows)
        dm_all, dd_all = sum(r[3] for r in rows), sum(r[2] for r in rows)
        ore = [r for r in rows if r[1] == "oresund"]
        rest = [r for r in rows if r[1] != "oresund"]
        p("   %-12s blocks %d: dm sum %+.3f of which oresund %+.3f; without oresund dm mean %+.4f, dd mean %+.4f (%d blocks)" % (
            name, n, dm_all, sum(r[3] for r in ore), sum(r[3] for r in rest) / len(rest), sum(r[2] for r in rest) / len(rest), len(rest)))
    p("")
    p("== 10. server-first screening cost (rate limit 5 challenges / 20 min, one challenge = 7 games, docs/florent-docs.md:497)")
    band_teams, mid4_teams = 6, 4
    se2 = S["v7a/band"]["dd_se"]   # band, 42 blocks, candidate 2 runs vs champion 2 runs
    for label, ch in (("band x1 run", band_teams), ("band x2 runs", 2 * band_teams),
                      ("band x2 + mid4 x2", 2 * (band_teams + mid4_teams))):
        p("   %-20s %3d challenges = %4d games = %5.1f windows = %4.0f min of quota" % (label, ch, 7 * ch, ch / 5.0, ch / 5.0 * 20))
    p("   band dd SE with 2+2 runs (v7a): %.4f -> 2.8 SE detectable %.3f" % (se2, 2.8 * se2))
    for target in (0.10, 0.05):
        k = (2.8 * se2 / target) ** 2      # runs scale with 1/SE^2 (champion runs grow with it)
        runs = 2 * k
        ch = runs * band_teams
        p("   detect dd %.2f: x%.1f the games -> %.0f candidate runs (+ as many champion runs) = %.0f challenges each side, %.1f h of quota for both" % (
            target, k, runs, ch, 2 * ch / 5.0 * 20 / 60))
    p("   quota per day: %d challenges = %d games" % (24 * 3 * 5, 24 * 3 * 5 * 7))


if __name__ == "__main__":
    main()
