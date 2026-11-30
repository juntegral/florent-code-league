"""First round where a local puppet game leaves its server game (per-team titanium, units, buildings, core HP), and the
events of both games around it that differ.
  python3 -I diverge.py CELL LOCAL_REPLAY [N_EVENTS]"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
cell, loc = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 12
sc = json.loads(gzip.open(os.path.join(HERE, "puppets", cell + ".json.gz")).read())
mid, g = sc["src"].split("_g")
srvp = [os.path.join(REP, n) for n in os.listdir(REP) if n.startswith(mid) and n.endswith("_game_%s.replay26" % g)][0]
S, L = decode.decode(srvp), decode.decode(loc)
K = ("titanium", "units", "buildings", "core_hp", "titanium_collected")
first = None
for r in range(min(len(S["rounds"]), len(L["rounds"]))):
    for t in "AB":
        a = [S["rounds"][r][t][k] for k in K]
        b = [L["rounds"][r][t][k] for k in K]
        if a != b:
            first = (r, t, dict(zip(K, a)), dict(zip(K, b)))
            break
    if first:
        break
print("puppet seat", sc["team_seat"], "first divergence", first)
if first:
    r0 = first[0]

    def evs(D):  # entity ids differ between games: dropped
        return [tuple(x for i, x in enumerate(e) if not (i == 2 and isinstance(x, int))) for e in D["events"]
                if r0 - 3 <= e[0] <= r0 and e[1] not in ("stdout", "stdout_error")]
    es, el = evs(S), evs(L)
    print("server only:")
    for e in [e for e in es if e not in el][:N]:
        print("  ", e)
    print("local only:")
    for e in [e for e in el if e not in es][:N]:
        print("  ", e)
