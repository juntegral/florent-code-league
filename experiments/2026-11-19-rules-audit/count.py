"""Counts for docs/rules-audit.md.  usage: python3 -I -B count.py claims|pairs|lattice"""
import sys
sys.dont_write_bytecode = True
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
mode = sys.argv[1] if len(sys.argv) > 1 else "claims"
if mode == "lattice":
    print("tiles with 0 < d2 <= 26:", sum(1 for x in range(-6, 7) for y in range(-6, 7) if 0 < x * x + y * y <= 26))
    print("tiles with d2 <= 20:", sum(1 for x in range(-6, 7) for y in range(-6, 7) if x * x + y * y <= 20))
elif mode == "claims":
    from claims import CLAIMS
    ids = [c[0] for c in CLAIMS]
    assert len(ids) == len(set(ids)), "duplicate id"
    order = ["C", "X", "U", "EC", "EX"]
    name = {"C": "consistent", "X": "contradicted", "U": "unsupported", "EC": "needs engine: confirmed", "EX": "needs engine: refuted"}
    grp = {"D": "docs/design-v0.md", "O": "docs/operations-v1.md", "K": "docs/decisions.md", "M": "README.md", "S": "tools/replay/schema.md",
           "B": "bots/v1/", "T": "tools/replay/dissect.py", "R": "loop/referee.py", "V": "docs/strategy-v2.md"}
    print("total claims:", len(CLAIMS))
    for k in order:
        print("  %-26s %3d" % (name[k], sum(1 for c in CLAIMS if c[2] == k)))
    print("per source (C X U EC EX | total):")
    for g, f in grp.items():
        row = [sum(1 for c in CLAIMS if c[0][0] == g and c[2] == k) for k in order]
        print("  %-26s %s | %d" % (f, " ".join("%3d" % v for v in row), sum(row)))
    code = sum(1 for c in CLAIMS if c[0][0] in "BTR")
    print("code claims:", code, " doc claims:", len(CLAIMS) - code)
    print("relevance H among X/U/EX:", sum(1 for c in CLAIMS if c[2] in ("X", "U", "EX") and c[3] == "H"), "of", sum(1 for c in CLAIMS if c[2] in ("X", "U", "EX")))
    ec = [c for c in CLAIMS if c[2] == "EC"]
    print("EC re-run by an audit probe (evidence names g<N>):", sum(1 for c in ec if any(("g%d" % n) in c[5] for n in range(1, 11))), "of", len(ec))
    if "--md" in sys.argv:
        for k in ("X", "EX", "U"):
            print("\n### %s" % name[k])
            print("| id | 곳 | 무게 | 주장 | 근거 |\n|---|---|---|---|---|")
            for c in CLAIMS:
                if c[2] == k:
                    print("| %s | `%s` | %s | %s | %s |" % (c[0], c[1], c[3], c[4], c[5]))
        print("\n### EC all")
        print("| id | 곳 | 무게 | 주장 | 근거 |\n|---|---|---|---|---|")
        for c in ec:
            print("| %s | `%s` | %s | %s | %s |" % (c[0], c[1], c[3], c[4], c[5]))
if mode == "pairs":
    import itertools
    from pairs import ELEMENTS, REL, UNITS
    els = [e for v in ELEMENTS.values() for e in v]
    n = len(els)
    print("elements:", n, {k: len(v) for k, v in ELEMENTS.items()})
    print("possible unordered pairs incl. self-pairs:", n * (n + 1) // 2, " without self-pairs:", n * (n - 1) // 2)

    def exp(s):
        s = s.replace("UNITS", UNITS)
        return s.strip("{}").split(",") if s.startswith("{") else [s]
    rels = []
    for ln in REL.strip().splitlines():
        a, b, st, doc, strat, note = ln.replace("UNITS", UNITS).split("|")
        for x, y in itertools.product(exp(a), exp(b)):
            assert x in els and y in els, (x, y)
            rels.append((tuple(sorted((x, y))), st, strat, doc, note))
    print("relation lines:", len(REL.strip().splitlines()), " relations after expansion:", len(rels))
    for st in "SAN":
        print("  relations %s: %d" % (st, sum(1 for r in rels if r[1] == st)))
    pairs = {}
    for p, st, strat, doc, note in rels:
        d = pairs.setdefault(p, {"st": set(), "strat": False})
        d["st"].add(st)
        d["strat"] = d["strat"] or strat == "Y"
    print("non-empty pairs:", len(pairs), "= %.1f%% of %d" % (100.0 * len(pairs) / (n * (n + 1) // 2), n * (n + 1) // 2))
    def worst(s):
        return "A" if "A" in s else ("N" if "N" in s else "S")
    w = {p: worst(d["st"]) for p, d in pairs.items()}
    for st, nm in (("S", "fully stated"), ("A", "has an ambiguous aspect"), ("N", "has an unstated aspect (none ambiguous)")):
        print("  pairs %-40s %3d   strategy-bearing %3d" % (nm, sum(1 for v in w.values() if v == st),
                                                         sum(1 for p, v in w.items() if v == st and pairs[p]["strat"])))
    sb = sum(1 for d in pairs.values() if d["strat"])
    print("strategy-bearing pairs:", sb, " of them not fully stated:", sum(1 for p, d in pairs.items() if d["strat"] and w[p] != "S"))
    cat = {e: k for k, v in ELEMENTS.items() for e in v}
    blocks = {}
    for p in pairs:
        k = tuple(sorted((cat[p[0]], cat[p[1]])))
        blocks[k] = blocks.get(k, 0) + 1
    print("pairs per category block:", dict(sorted(blocks.items())))
    probed = sum(1 for r in rels if any(("g%d" % i) in r[4] for i in range(1, 11)) or "operator" in r[4])
    print("relations A or N:", sum(1 for r in rels if r[1] in "AN"), " of them with an engine observation (gN or operator):",
          sum(1 for r in rels if r[1] in "AN" and (any(("(g%d" % i) in r[4] or (" g%d" % i) in r[4] for i in range(1, 11)) or "operator" in r[4])),
          " still unprobed:", sum(1 for r in rels if r[1] in "AN" and "not probed" in r[4]))
    if "--md" in sys.argv:
        print("| A | B | 상태 | 문서 줄 | 전략 | 내용 |\n|---|---|---|---|---|---|")
        for ln in REL.strip().splitlines():
            a, b, st, doc, strat, note = ln.split("|")
            if st in "AN":
                print("| %s | %s | %s | %s | %s | %s |" % (a, b, st, doc, strat, note))
