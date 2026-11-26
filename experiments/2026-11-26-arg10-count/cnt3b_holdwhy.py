"""Count 3b (selection-argument-10 stage 2): why R3 held a base reopen without acting. For each hold of the RELAY20 window
(relay10.json), the bot's own R3S `near` lines of the same builder and H from the hold round to its end (the diagnostic copy
relay_report run against the record puppet, identical to the server game: arg9b material run10 diag_fidelity) give the
reasons the act did not fire (fail=...: tspike = a known enemy spike threatens a bundle tile or H, busy:<branch> = another
branch took the turn, occ = a tile is occupied, ...). Cross-tab by the hold's class: act during the hold (same H, any
builder), hold miss (relay10 hold_miss_alive_cut), other holds without an act.
  python3 -I experiments/2026-11-26-arg10-count/cnt3b_holdwhy.py > experiments/2026-11-26-arg10-count/cnt3b_holdwhy_log.txt"""
import collections, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/arg9bmat"
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
RX = re.compile(r"^R3S r(\d+) u(\d+) n\S+ p\S+ near h=(\d+),(\d+) fail=(\S+)")
d = json.load(open(os.path.join(ROOT, "experiments", "2026-11-26-arg9b-material", "relay10.json")))
assert len(d) == 35 and not any(g["map"] in FORBID for g in d)
runs = {}
for g in d:
    rr = json.load(open(os.path.join(ROOT, "experiments", "2026-11-26-arg9b-material", "runs", g["gid"] + ".json")))
    assert rr["map"] not in FORBID
    runs[g["gid"]] = rr
tab = collections.defaultdict(collections.Counter)
first = collections.defaultdict(collections.Counter)
nodiag = 0
for g in d:
    if not g["holds"]:
        continue
    df = runs[g["gid"]].get("diag_fidelity") or {}
    path = os.path.join(WORK, g["gid"], "diag.err")
    if not os.path.isfile(path) or df.get("first_divergence") is not None:
        nodiag += len(g["holds"])
        continue
    near = collections.defaultdict(list)
    for ln in open(path, errors="replace"):
        m = RX.match(ln)
        if m:
            r, u, x, y, fail = m.groups()
            near[(int(u), (int(x), int(y)))].append((int(r), fail.split(",")))
    for h in g["holds"]:
        H = tuple(h["h"])
        end = h["end_r"] if h["end_r"] is not None else h["r"] + 20
        acts = [a for a in g["acts"] if tuple(a["h"]) == H and h["r"] - 1 <= a["r0"] <= end]
        cls = "act_during_hold" if acts else ("hold_miss" if h.get("hold_miss_alive_cut") else "no_act_other")
        fl = [f for r, f in near[(h["u"], H)] if h["r"] <= r <= end]
        toks = set(t.split(":")[0] if not t.startswith("busy") else "busy:" + t.split(":")[1] for f in fl for t in f)
        if not fl:
            key = "no_near_line"
        elif "tspike" in toks:
            key = "tspike(+%s)" % ",".join(sorted(t for t in toks if t != "tspike")) if len(toks) > 1 else "tspike"
        else:
            key = ",".join(sorted(toks))
        tab[cls][key] += 1
        if fl:
            first[cls][",".join(fl[0])] += 1
print("cmd: python3 -I experiments/2026-11-26-arg10-count/cnt3b_holdwhy.py\n")
print("holds without a usable diagnostic copy: %d\n" % nodiag)
for cls in ("act_during_hold", "hold_miss", "no_act_other"):
    n = sum(tab[cls].values())
    print("## %s (%d holds)\n" % (cls, n))
    print("| fail reasons seen during the hold (R3S near) | holds |\n|---|---|")
    for k, v in tab[cls].most_common():
        print("| %s | %d |" % (k, v))
    print("\nfirst near line's reasons: %s\n" % dict(first[cls].most_common()))
allk = collections.Counter()
for cls in tab:
    for k, v in tab[cls].items():
        allk["tspike" if k.startswith("tspike") else k] += v
print("all holds, tspike seen vs not:", dict(allk.most_common()))
