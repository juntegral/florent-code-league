"""v108 TF puppets from our server samso / fano seat-A losses (server v78, the newest two scripts per map) to TF (scripted with the gauntlet's mkpup_new.script, as
experiments/2026-11-30-v78-cells/mkpup78.py). Writes puppets/<team>_tjorn_<our seat>.json.gz here.
  python3 -I experiments/2026-12-01-v108-samso-fano-a-tf/mkpup108.py REPLAYDIR"""
import gzip, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
NT = os.path.join(ROOT, "experiments", "2026-11-30-v77-newtf")
sys.path.insert(0, NT)
sys.path.insert(0, ROOT + "/tools/replay")
src = open(os.path.join(NT, "mkpup_new.py")).read()
src = src[:src.index("\ndef main()")]
G = {"__file__": os.path.join(NT, "mkpup_new.py"), "__name__": "mkpup_new"}
exec(compile(src, "mkpup_new.py", "exec"), G)
script, endnums = G["script"], G["endnums"]

# slug -> (game id, our seat, server version); the newest loss per (team, our seat), v55-v60 (scoreboard_rows)
CELLS = {
    "tf78_samso_A": ("7d1d4735-6e9d-497a-9173-a915c3461232_game_1", "A", 78),
    "tf78b_samso_A": ("262055f9-5804-4974-aae3-19e9fc594a0e_game_3", "A", 78),
    "tf78_fano_A": ("7d1d4735-6e9d-497a-9173-a915c3461232_game_2", "A", 78),
    "tf78b_fano_A": ("262055f9-5804-4974-aae3-19e9fc594a0e_game_4", "A", 78),
}
rep = sys.argv[1]
os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
for slug, (g, seat, ver) in sorted(CELLS.items()):
    p = os.path.join(rep, g + ".replay26")
    sc = script(p, seat)
    # v86 fidelity fix: TF destroys its used launcher after a same-round step (server samso r5 (20,20), r7 (18,15)); the
    # script lists the destroy first, from a tile not beside it, so pup_main skipped it and the launcher blocked TF's
    # conveyor (local TF economy ~10 rounds late). Put such a destroy after the same-round move that brings it adjacent.
    nfix = 0
    for bt in sc["bots"]:
        x, y = bt["born"][1], bt["born"][2]
        st = bt["steps"]
        i = 0
        while i < len(st):
            s = st[i]
            if s[1] == "destroy" and abs(x - s[2]) + abs(y - s[3]) > 1:
                j = i + 1
                while j < len(st) and st[j][0] == s[0] and st[j][1] != "move":
                    j += 1
                if j < len(st) and st[j][0] == s[0] and abs(st[j][2] - s[2]) + abs(st[j][3] - s[3]) <= 1:
                    st.insert(j, st.pop(i))
                    nfix += 1
                    continue
            if s[1] == "move":
                x, y = s[2], s[3]
            i += 1
    # TF's used launchers go 2 rounds after they are built (samso r5 / r7 / r9), destroyed from farther than the
    # orthogonal neighbour mkpup looks at: give each such remove to the nearest TF builder as a "far" destroy
    # (pup_main: only can_destroy and vision are checked).
    dd = G["decode"].decode(p, with_entities=True)
    th = "B" if seat == "A" else "A"
    dmg = {(e[0], e[5], e[6]) for e in dd["events"] if e[1] == "damage"}
    have = {(s[0], s[2], s[3]) for bt in sc["bots"] for s in bt["steps"] if s[1] == "destroy"}
    for e in dd["events"]:
        if e[1] != "remove" or e[3] != th or e[4] != "launcher":
            continue
        r, lx, ly = e[0], e[5], e[6]
        if (r, lx, ly) in have or (r, lx, ly) in dmg or (r - 1, lx, ly) in dmg:
            continue
        best = None
        for bt in sc["bots"]:
            if bt["born"][0] > r:
                continue
            x, y = bt["born"][1], bt["born"][2]
            for s in bt["steps"]:
                if s[0] >= r:
                    break
                if s[1] == "move":
                    x, y = s[2], s[3]
                if s[1] == "throw":
                    x, y = s[2], s[3]
            dist = max(abs(x - lx), abs(y - ly))
            if best is None or dist < best[0]:
                best = (dist, bt)
        if best:
            st = best[1]["steps"]
            k = 0
            while k < len(st) and st[k][0] < r:
                k += 1
            st.insert(k, [r, "destroy", lx, ly, "far"])
            nfix += 1
    sc["v86_destroy_fix"] = nfix
    sc["mineaware"] = True    # v108: TF senses our hidden mines next to it (server v69 samso A, v78 fano A)
    sc.update({"team": slug.split("_")[0], "map": slug.split("_")[1], "seat": seat, "version": ver, "src": g[:8] + "_g" + g[-1]})
    z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
    open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
    e, res = endnums(p)
    th = "B" if seat == "A" else "A"
    print("%s v%d %s %s r%d | us %s | them %s | bots=%d %dKB" % (slug, ver, sc["src"], res["win_condition"], res["turns"],
                                                                 e[seat], e[th], len(sc["bots"]), len(z) // 1024))
