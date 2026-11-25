"""Argument 9: after the results arrive, check that (a) each argument-9 match's our-side version equals the version of its window
(experiments/2026-11-25-arg9-send/versions.txt, written by send.sh; windows in send order base, holdn, ring, fold) and equals our_version_at_send,
(b) the opponent side is the same submission as in the argument-8 matches against the same pinned opponent. The platform does not record a
version for a pinned opponent (teamXVersion is null, checked on all argument-8 matches 2026-11-25), so the opponent identity is: the opponent team id
equals, and the opponent-side sourceMatch id equals the pin (the match whose submissions are replayed), in the argument-9 match AND in every argument-8
match of that pin; if a version is recorded on the opponent side it must equal the argument-8 one.
Fields are read programmatically from ops/cache/match_info/*.json (never printed). Output only match ids (8 chars), versions, verdicts.
  python3 -I experiments/2026-11-25-arg9-send/verify_versions.py
Exit 0 when every logged argument-9 match passes and none is missing/incomplete; 1 otherwise."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "ops"))
import challenge  # noqa: E402

ops = challenge.Ops()
OUR = ops.our
WINDOWS = ["base", "holdn", "ring", "fold"]
wv = {}
vf = os.path.join(HERE, "versions.txt")
if os.path.isfile(vf):
    for l in open(vf):
        if "=" in l and not l.startswith("versions"):
            k, v = l.strip().split("=", 1); wv[k] = int(v)
print("window versions:", wv)

def info(mid):
    try:
        return json.load(open(ops.info_path(mid)))
    except Exception:
        return None

def sides(m):
    """(our version, opponent version, our seat, opponent team id, opponent-side source match id)"""
    if m.get("teamAId") == OUR:
        return m.get("teamAVersion"), m.get("teamBVersion"), "A", m.get("teamBId"), m.get("sourceMatchBId")
    if m.get("teamBId") == OUR:
        return m.get("teamBVersion"), m.get("teamAVersion"), "B", m.get("teamAId"), m.get("sourceMatchAId")
    return None, None, None, None, None

rows = [json.loads(l) for l in open("ops/challenges.jsonl")]
a8 = [r for r in rows if r.get("expect_path") == "docs/selection-argument-8.md" and r.get("outcome") == "sent" and r.get("our_version_at_send") in (15, 16, 17, 18)]
a9 = [r for r in rows if r.get("expect_path") == "docs/selection-argument-9.md" and r.get("outcome") == "sent"]
# opponent identity per pin in argument 8: (version, team id, source match id)
opp8 = {}
for r in a8:
    i = info(r["match_id"])
    if not i or i.get("match", {}).get("status") != "complete":
        continue
    _, ov, _, tid, src = sides(i["match"])
    opp8.setdefault(r.get("pin_match"), set()).add((ov, tid, src))
bad = []
print("argument-8 opponent identity per pin (version, team id ok, source==pin):")
for pin, s_ in sorted(opp8.items(), key=lambda x: str(x[0])):
    print("  pin %s: versions %s, distinct identities %d, source==pin %s" % (str(pin)[:8], sorted({x[0] for x in s_}, key=str), len(s_), all(x[2] == pin for x in s_)))
    if len(s_) != 1 or not all(x[2] == pin for x in s_):
        bad.append(("a8 opponent identity differs", pin))
# order windows by send time for argument 9 when version file is missing
byv = {}
for r in a9:
    byv.setdefault(r.get("our_version_at_send"), []).append(r)
ver2win = {v: k for k, v in wv.items()}
print("\nargument-9 matches logged: %d; per our_version_at_send: %s" % (len(a9), {v: len(x) for v, x in byv.items()}))
for r in sorted(a9, key=lambda r: r["t"]):
    mid = r["match_id"]; i = info(mid)
    tag = "%s %-12s" % (mid[:8], str(r.get("team"))[:12])
    if not i or i.get("match", {}).get("status") != "complete":
        print(tag, "INCOMPLETE/NO INFO"); bad.append(("incomplete", mid)); continue
    ov_us, ov_opp, seat, tid, src = sides(i["match"])
    win = ver2win.get(r.get("our_version_at_send"))
    ok_us = ov_us == r.get("our_version_at_send") and win is not None and ov_us == wv[win]
    exp = opp8.get(r.get("pin_match"))
    ok_opp = exp is not None and len(exp) == 1 and (ov_opp, tid, src) in exp and src == r.get("pin_match")
    maps = sorted(g.get("mapName") for g in i.get("games", []))
    print(tag, "window=%s our=%s (sent %s) %s | opp version %s, same team+pin as a8: %s | seat %s games %d" % (
        win, ov_us, r.get("our_version_at_send"), "OK" if ok_us else "MISMATCH", ov_opp, "OK" if ok_opp else "MISMATCH", seat, len(maps)))
    if not ok_us: bad.append(("our version", mid))
    if not ok_opp: bad.append(("opponent version", mid))
if len(a9) != 20:
    bad.append(("expected 20 logged matches, found %d" % len(a9), None))
print("\nVERDICT:", "all pass" if not bad else "FAIL %s" % bad)
sys.exit(1 if bad else 0)
