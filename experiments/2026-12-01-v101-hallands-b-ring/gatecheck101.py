"""v101: when would the gate_tur gate open in a game (ground truth from the replay, not the ring builder's vision)?
First enemy turret (spike / sentinel / gunner) within Chebyshev K_ANY of my core block, and first sentinel / gunner within
K_GUN, with the round. Use on base (v75) replays: a gated arm plays the base game until its gate opens.
  python3 -I gatecheck101.py US K_ANY K_GUN REPLAY ..."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

us, ka, kg = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
th = "B" if us == "A" else "A"
for p in sys.argv[4:]:
    d = decode.decode(p, with_entities=True)
    lt = d["lifetimes"]
    c = [L for L in lt if L["team"] == us and L["kind"] == "core"][0]
    cx, cy = c["x"], c["y"]
    fa = fg = None
    for L in sorted(lt, key=lambda L: L["born"]):
        if L["team"] != th or L["kind"] not in ("spike", "sentinel", "gunner"):
            continue
        dd = max(cx - L["x"], L["x"] - cx - 1, cy - L["y"], L["y"] - cy - 1, 0)
        if fa is None and dd <= ka:
            fa = (L["born"], L["kind"], L["x"], L["y"], dd)
        if fg is None and dd <= kg and L["kind"] in ("sentinel", "gunner"):
            fg = (L["born"], L["kind"], L["x"], L["y"], dd)
    print("%-45s %s any<=%d %s  gun<=%d %s" % (os.path.basename(p), d["result"]["winner"], ka, fa, kg, fg))
