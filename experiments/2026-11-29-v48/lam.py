"""econ.lambda marks of the v48 LOG games (V3CLOG lam lines of the core, every 10 rounds; builder V3 stats).
Per game: lambda level share (r100-r400), R* at r100/r200, threat share, cut / fix counts, gated counts at the end,
builder heal holds and tier holds. python3 -I lam.py S G BOT"""
import collections, glob, json, os, re, sys
S, G, BOT = sys.argv[1], sys.argv[2], sys.argv[3]
LAM = re.compile(r"V3CLOG r=(\d+) lam lam=([\d.]+) lvl=(\d) R=(\d+) ti=(\d+) top=(\S+) thr=(\d) have=([\d.]+) h=([\d.]+) "
                 r"q=([\d.]+) cut=(\d+) fix=(\d+) gate=(\S*)")
tot = collections.Counter()
for f in sorted(glob.glob(os.path.join(S, G, "*-*-*.err"))):
    n = os.path.basename(f)[:-4]
    a, b, m = n.split("-")
    if BOT not in (a, b):
        continue
    me = "A" if a == BOT else "B"
    rows, bst = [], collections.Counter()
    for ln in open(f, errors="replace"):
        x = LAM.search(ln)
        if x and (a != b):
            rows.append(x.groups())
        if ln.startswith("V3 {") and ('"team": "%s"' % me) in ln and "builder_bot" in ln:
            st = json.loads(ln[3:]).get("stats") or {}
            for k in ("lam_heal_hold", "bank_hold", "lam_relink"):
                bst[k] = max(bst[k], st.get(k, 0))
    # the log lines of both teams are mixed only when both sides log (never here: the opponent is not BOT)
    if not rows:
        print("%-22s no lam lines" % n)
        continue
    mid = [r for r in rows if 100 <= int(r[0]) <= 400]
    lv = collections.Counter(int(r[2]) for r in mid)
    at = {int(r[0]): r for r in rows}
    last = rows[-1]
    g = dict(kv.split(":") for kv in last[12].split(",") if kv)
    print("%-22s end r%-4s lvl(r100-400)=%s R*100=%s R*200=%s thr=%.2f cut=%s fix=%s gates=%s heal_hold=%d bank_hold=%d" % (
        n, last[0], dict(sorted(lv.items())), at.get(100, ("",) * 4)[3], at.get(200, ("",) * 4)[3],
        sum(int(r[6]) for r in mid) / max(1, len(mid)), last[10], last[11], g, bst["lam_heal_hold"], bst["bank_hold"]))
    for k, v in g.items():
        tot[k] += int(v)
    tot["cut"] += int(last[10])
    tot["fix"] += int(last[11])
print("total", dict(sorted(tot.items())))
