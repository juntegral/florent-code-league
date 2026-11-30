"""Round-by-round stock / collected of one team in a server replay vs one team in a local replay; prints the rounds
where they differ (first N) and the server team's builds / destroys around the first difference.
  python3 -I cmpstock.py SERVER.replay26 TEAM LOCAL.replay26 TEAM [N]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402
sp, st, lp, lt = sys.argv[1:5]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 12
S = decode.decode(sp)
L = decode.decode(lp)
print("keys", sorted(S["rounds"][5][st].keys()))
n = 0
for i, (a, b) in enumerate(zip(S["rounds"], L["rounds"])):
    x, y = a[st], b[lt]
    da = {k: (x.get(k), y.get(k)) for k in x if k in y and x.get(k) != y.get(k) and k in ("titanium", "titanium_collected", "units", "buildings")}
    if da:
        print("row", i, da)
        n += 1
        if n >= N:
            break
fd = None
for i, (a, b) in enumerate(zip(S["rounds"], L["rounds"])):
    if a[st].get("titanium") != b[lt].get("titanium"):
        fd = i
        break
if fd is not None:
    r0 = S["rounds"][fd].get("round", fd)
    for nm, D, t in (("server", S, st), ("local", L, lt)):
        print(nm, [e for e in D["events"] if r0 - 3 <= e[0] <= r0 + 1 and (t in e[2:4] or True) and e[1] in ("place", "remove", "spawn")][:30])
