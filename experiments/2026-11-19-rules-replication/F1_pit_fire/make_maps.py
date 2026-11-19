"""Build probe maps for F1_pit_fire. 20x10, mirror-x, pit on x=8..11 (width 4).
pit_econ.map26: game_mode=1 (economy), pit 4 wide.
pit_std.map26:  identical except game_mode=0 (control).
pit_econ_w2.map26: game_mode=1, pit x=9..10 (width 2), to see a Gunner shot over a pit within its r2=13.
pit_econ_w5.map26: game_mode=1, 21x10, pit x=8..12 (width 5), to see whether a Sentinel still reaches."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools", "mapgen"))
import mapcodec as mc

H = 10
def build(game_mode, AT=8, PW=4, W=20):
    rows = [[mc.EMPTY] * W for _ in range(H)]
    for y in range(H):
        for x in range(AT, AT + PW):
            rows[y][x] = mc.VOID
    rows[4][4] = mc.VOLT
    rows[4][W - 1 - 4] = mc.VOLT
    return {"width": W, "height": H, "rows": rows, "cores": [(0, 2, 4), (1, W - 2 - 2, 4)],
            "symmetry": 1, "game_mode": game_mode, "pit": {"axis": "x", "at": AT, "width": PW}}

for name, gm, AT, PW in (("pit_econ", 1, 8, 4), ("pit_std", 0, 8, 4), ("pit_econ_w2", 1, 9, 2), ("pit_econ_w5", 1, 8, 5)):
    W = 21 if PW == 5 else 20
    m = build(gm, AT, PW, W)
    p = os.path.join(HERE, "maps", name + ".map26")
    mc.write(p, m)
    back = mc.read(p)
    assert back["rows"] == m["rows"] and back["game_mode"] == gm and back["pit"] == m["pit"], name
    print(name, "game_mode=%d" % back["game_mode"], "pit=%s" % back["pit"], "cores=%s" % back["cores"])
    for r in back["rows"]:
        print("  " + "".join(mc.CHAR[t] if t != mc.VOID else "~" for t in r))
