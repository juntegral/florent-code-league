"""v82 sognefjord variants (docs/build-v82-sognefjord-2026-12-01.md). Both seats play Fable Maximus' economy builders
(its builders 1 and 2: the core-side Ti pair + barriers + mines in front, then the far Ti pairs) from the two server
sognefjord games it won against us (seat A: 3118cb40 game 5, seat B: ca6e028a game 6), cut at round `upto`, with the
seat's own race settings (race_sched.rp) and race.adopt; Fable's builder 0 (launchers + thrown spikes) is left out.
With land: order builder 0 is the land.mines builder (land.first: it leaves the order at birth and lays the landing
mines as before); without: land.mines off on sognefjord.
  python3 -I experiments/2026-12-01-v82-sognefjord/mk82.py EXDIR SRC UPDIR NAME ...   (EXDIR: extract_sched.py outputs)
  python3 -I experiments/2026-12-01-v82-sognefjord/mk82.py EXDIR --write NAME"""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.argv, _a = sys.argv[:1], sys.argv[1:]
EX = _a[0]
_src = open(os.path.join(ROOT, "experiments", "2026-11-29-v61-race", "make_data.py")).read()
G = {"__name__": "md"}
exec(compile(_src[:_src.index("\ndef main()")], "make_data.py", "exec"), G)
fold = G["fold"]

# seat core -> (extract file, Fable builders kept, land builder spawn (r, x, y))
SRC = {(2, 11): ("fableA.json", (1, 2), (0, 3, 10)), (32, 11): ("fableB.json", (1, 2), (0, 32, 13))}

V = {
    # name: (upto, race settings, land builder first?, extra mapcfg)
    "F70": (70, {"sched_cap": 70, "sched_hold": 70}, True, {}),
    "F40": (40, {"sched_cap": 40, "sched_hold": 40}, True, {}),
    "F70n": (70, {"sched_cap": 70, "sched_hold": 70}, False, {"land.mines": False}),
    "F100": (100, {"sched_cap": 100, "sched_hold": 100}, True, {}),
    # G*: as F* but throw.raid stays on (botcore: the raider / launcher dispatch before the race unit, CoreHook on a race
    # core; the F arms had no raid at all, because a race core never got the CoreHook)
    "G70": (70, {"sched_cap": 70, "sched_hold": 70}, True, {}),
    "G70n": (70, {"sched_cap": 70, "sched_hold": 70}, False, {"land.mines": False}),
    "G40": (40, {"sched_cap": 40, "sched_hold": 40}, True, {}),
    # H*: as G70 but the land builder is the last of the order's spawns (r3, k = 2, land.n 2): in G70 / F70 the land
    # builder born r0 beside the core stood in the way of the order's builders (seat B: Ti harvester r31, not r10-13)
    "H70": (70, {"sched_cap": 70, "sched_hold": 70}, "last", {}),
    # G70s: G70n + lam.starve (2, ()): local G70n seat B vs the V75 mirror lost every Ti harvester to thrown spikes r266-r346
    # and stood none r346-r689 (Ti collected flat at 3,710 for 340 rounds; the tjorn starvation of v81)
    "G70s": (70, {"sched_cap": 70, "sched_hold": 70}, False, {"land.mines": False, "lam.starve": (2, ())}),
}

BC = ("""                race = race_sched.make_unit(ct, cfg, _fallback)
                thr = throwraid.make_unit(ct, cfg) if race is None else None
""", """                # v82 (docs/build-v82-sognefjord-2026-12-01.md): a raider born on a throw.raid round and my launcher on
                # its L tile go first, so throw.raid also runs beside a race order (sognefjord); off-raid maps: unchanged
                thr = throwraid.make_unit(ct, cfg) if et != EntityType.CORE else None
                race = race_sched.make_unit(ct, cfg, _fallback) if thr is None else None
""", """                    self.unit = race
                    self.kind = "race"
""", """                    self.unit = race
                    if et == EntityType.CORE and cfg["throw"]["raid"]:
                        self.unit = throwraid.CoreHook(race, ct, cfg)   # v82: the raider spawns beside the race core
                    self.kind = "race"
""")


def patch_bc(d):
    p = os.path.join(d, "botcore.py")
    s = open(p).read()
    if "v82" in s:
        return
    for i in (0, 2):
        assert s.count(BC[i]) == 1, BC[i]
        s = s.replace(BC[i], BC[i + 1])
    open(p, "w").write(s)


def seat_order(core, upto, race, land):
    f, keep, lsp = SRC[core]
    s = json.load(open(os.path.join(EX, f)))
    spawns, ops = [], {}
    if land is True:
        spawns.append(tuple(lsp))
        ops[0] = []
    for b in keep:
        o = [a for a in fold(s["sched"][str(b)]) if (a[2] if a[0] == "p" else a[1]) <= upto]
        last = max([i for i, a in enumerate(o) if a[0] != "m"], default=-1)
        ops[len(spawns)] = o[:last + 1]
        spawns.append(tuple(s["spawns"][b]))
    if land == "last":
        ops[len(spawns)] = []
        spawns.append((3,) + tuple(lsp[1:]))
    return {"src": "%s Fable Maximus seat %s builders %s to r%d%s" % (s["replay"], s["team"], "/".join(map(str, keep)),
                                                                       upto, (" + land builder %d" % (0 if land is True else len(keep))) if land else ""),
            "team": s["team"], "final": s["final"]["collected"], "spawns": spawns, "deaths": [None] * len(spawns),
            "ops": ops, "race": dict(race)}


HEAD = '''"""v82 sognefjord orders (docs/build-v82-sognefjord-2026-12-01.md; generated by
experiments/2026-12-01-v82-sognefjord/mk82.py, variant %s; do not edit by hand).
In 30 server sognefjord games v55-v61 against the top teams (29 lost) our first Ti harvester on the core-side Ti pair
((6,11)/(6,12) seat A, (29,11)/(29,12) seat B) came at r50-r76 or never, while the opening spent the stock on 14 landing
mines; every winner had it by r8-r13 (Ti collected r100: us 0-670, them 380-1,090). Both seats now play Fable Maximus'
economy builders from its two wins over us (seat A 3118cb40 game 5, seat B ca6e028a game 6: 18,630 / 18,710 Ti), its
raider (launchers + thrown spikes) left out; order builder 0 is the land.mines builder (land.first). Exit: the seat's
cap / hold; race.adopt takes over what the order built. Marks: "race sognefjord ...", "race-drop ...", "race-adopt ..."."""
SCHEDS_V82 = {"sognefjord": %r}
'''


def text(n):
    upto, race, land, _ = V[n]
    t = HEAD % (n, {c: seat_order(c, upto, race, land) for c in SRC})
    if not land:
        t = t.replace("order builder 0 is the land.mines builder (land.first)",
                      "land.mines is off on sognefjord (no landing mines)")
    return t


PATCH = ("from race_sched_v80 import SCHEDS_V80\n",
         "from race_sched_v80 import SCHEDS_V80\nfrom race_sched_v82 import SCHEDS_V82\n",
         "SCHEDS.update(SCHEDS_V80)\n",
         "SCHEDS.update(SCHEDS_V80)\n"
         "# v82 (docs/build-v82-sognefjord-2026-12-01.md): sognefjord, both seats, Fable Maximus' economy builders.\n"
         "SCHEDS.update(SCHEDS_V82)\n")

MC_OLD = '"sognefjord": {"raid.ferry": 60, "land.watch": 3,'


def mc_new(n):
    extra = {"race.sched": "sognefjord", "race.adopt": True}
    if V[n][2]:
        extra["land.first"] = True
    if V[n][2] == "last":
        extra["land.n"] = 2
    return '"sognefjord": {"raid.ferry": 60, "land.watch": 3, ' + ", ".join("%r: %r" % kv for kv in extra.items()).replace("'", '"') + ","


MC_TAIL = "\n# v82 variant %s (experiments/2026-12-01-v82-sognefjord/mk82.py)\nMAPCFG[\"sognefjord\"].update(%r)\n"


def patch(d, n):
    p = os.path.join(d, "race_sched.py")
    s = open(p).read()
    if "SCHEDS_V82" not in s:
        for i in (0, 2):
            assert s.count(PATCH[i]) == 1, PATCH[i]
            s = s.replace(PATCH[i], PATCH[i + 1])
        open(p, "w").write(s)
    p = os.path.join(d, "mapcfg.py")
    s = open(p).read()
    assert s.count(MC_OLD) == 1
    open(p, "w").write(s.replace(MC_OLD, mc_new(n)) + MC_TAIL % (n, V[n][3]) if V[n][3] else s.replace(MC_OLD, mc_new(n)))


def main():
    if _a[1] == "--write":
        n = _a[2]
        open(os.path.join(ROOT, "bots", "v15", "race_sched_v82.py"), "w").write(text(n))
        patch(os.path.join(ROOT, "bots", "v15"), n)
        if n[0] in "GH":
            patch_bc(os.path.join(ROOT, "bots", "v15"))
        return
    src, up = _a[1:3]
    for n in _a[3:]:
        dst = os.path.join(up, n)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)
        open(os.path.join(dst, "race_sched_v82.py"), "w").write(text(n))
        patch(dst, n)
        if n[0] in "GH":
            patch_bc(dst)
        print(dst)


main()
