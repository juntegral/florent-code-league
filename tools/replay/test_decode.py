"""Decoder test (docs/operations-v1.md section 6, card K2: the decoder must recompute the game's own result exactly).

Run: python3 -I tools/replay/test_decode.py      (or: python3 -I -m unittest discover -s tools/replay -p test_decode.py)
  1. ProbeFieldTest: bots/_probe/decode_probe.py builds known things at known rounds; the decoded events must say the same
     (id, kind, position, facing, round) and the unit/building counts must follow the counting rule found in decode.py.
  2. ResultMatchTest: plays GAMES (dev maps + the `select` maps of harness/pool_split.json; bots v1, starter, rush probe),
     at most 4 processes, --tle 10, replays in the scratch folder (FLORENT_SCRATCH). For each game the decoder's final state
     must equal the numbers of `fcode run --json`: winner, win_condition, a/b_titanium_collected, a/b_titanium,
     a/b_units, a/b_buildings (and the number of rounds). At least one game must end by core_destroyed.
The game list and each game's comparison go to a temporary file (env DECODE_CHECK_OUT=experiments/2026-11-19-replay/decode_check.txt to refresh the record on purpose).
The scoring maps of the pool split are never read or run."""
import json
import os
import tempfile
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import decode  # noqa: E402
import matchrun  # noqa: E402

ROOT = matchrun.ROOT
# default to a temporary file: re-running the test must not overwrite the recorded experiment (loop/mistakes.md row 6)
OUT = os.environ.get("DECODE_CHECK_OUT") or os.path.join(tempfile.gettempdir(), "florent_decode_check.txt")
KEYS = ["winner", "win_condition", "a_titanium_collected", "b_titanium_collected", "a_titanium", "b_titanium",
        "a_units", "b_units", "a_buildings", "b_buildings", "turns"]
V1, ST, RUSH = "bots/v1", "bots/starter", "bots/_probe/rush.py"
PROBE_ROWS = []  # filled by ProbeFieldTest, written to the check file by ResultMatchTest


def select_maps():
    with open(os.path.join(ROOT, "harness", "pool_split.json")) as f:
        sp = json.load(f)
    return list(sp["split"]["select"])  # only the 'select' list is used


def game_list():
    games = []
    dev = ["dev/gen_mx_12x12", "dev/dev_big20", "dev/dev_walls16", "dev/dev_open12", "dev/gen_rot_16x16", "dev/gen_my_24x14"]
    pairs = [(V1, ST), (ST, V1), (V1, RUSH), (RUSH, V1), (RUSH, ST), (ST, RUSH)]
    seed = 1
    for m in dev:
        for a, b in pairs:
            games.append(dict(a=a, b=b, map=m, seed=seed))
            seed += 1
    for m in select_maps():
        for a, b in ((V1, ST), (ST, V1), (RUSH, ST), (V1, RUSH)):
            games.append(dict(a=a, b=b, map=m, seed=seed))
            seed += 1
    return games


class ProbeFieldTest(unittest.TestCase):
    def test_probe(self):
        scratch = matchrun.SCRATCH
        os.makedirs(scratch, exist_ok=True)
        rp = os.path.join(scratch, "decode_probe.replay26")
        env = dict(os.environ, RUSH_K="0")  # the rush bot with K=0 does nothing: a passive opponent
        p = subprocess.run([matchrun.FCODE, "run", "bots/_probe/decode_probe.py", RUSH, "maps/dev/dev_open12.map26", "--seed", "1",
                            "--tle", "10", "--mark", "0", "--json", "--replay", rp], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr[-300:])
        res = json.loads(p.stdout.strip().splitlines()[-1])
        said = []
        for ln in p.stderr.splitlines():
            if ln.startswith("DP "):
                said.append(ln.split()[1:])
        d = decode.decode(rp, True)
        placed = {e[2]: e for e in d["events"] if e[1] == "place"}
        removed = {e[2]: e for e in d["events"] if e[1] == "remove"}
        life = {l["id"]: l for l in d["lifetimes"]}
        kinds_checked = []
        for s in said:
            if s[1] == "destroyed":
                continue
            if s[1] == "GameError":
                self.fail(" ".join(s))
            rnd, eid, kind = int(s[0]), int(s[1]), s[2]
            if kind == "core":
                continue
            x, y, face = int(s[3]), int(s[4]), s[5]
            ev = placed.get(eid)
            self.assertIsNotNone(ev, "building %s not in decoded events" % eid)
            self.assertEqual((ev[0], ev[4], ev[5], ev[6]), (rnd, kind, x, y), s)
            if face != "-":
                self.assertEqual(life[eid]["dir"], face.lower(), s)
            kinds_checked.append(kind)
            PROBE_ROWS.append("round %d %s at (%d,%d) facing %s: bot said id %d; decoder says id %d place event %s, dir %s" % (
                rnd, kind, x, y, face, eid, eid, ev[0:1] + ev[4:7], life[eid]["dir"]))
        self.assertEqual(sorted(kinds_checked), sorted(["conveyor", "splitter", "mine", "barrier", "gunner", "sentinel", "launcher", "spike"]))
        conveyor = [s for s in said if len(s) > 2 and s[2] == "conveyor"][0]
        self.assertIn(int(conveyor[1]), removed)  # the bot destroyed it, the decoder sees the removal
        self.assertEqual(removed[int(conveyor[1])][0], [int(s[0]) for s in said if s[1] == "destroyed"][0])
        for k in ("winner", "win_condition", "a_units", "b_units", "a_buildings", "b_buildings", "a_titanium", "b_titanium"):
            self.assertEqual(d["result"][k], res[k], k)
        self.assertEqual((res["a_units"], res["a_buildings"]), (5, 4))  # 1 builder + 4 turrets; core + splitter + mine + barrier


class ResignProbeTest(unittest.TestCase):
    def test_resign_and_stdout(self):
        rp = os.path.join(matchrun.SCRATCH, "resign_probe.replay26")
        os.makedirs(matchrun.SCRATCH, exist_ok=True)
        p = subprocess.run([matchrun.FCODE, "run", "bots/_probe/resign_probe.py", ST, "maps/dev/dev_open12.map26", "--seed", "1", "--tle", "10",
                            "--mark", "0", "--json", "--replay", rp], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr[-300:])
        res = json.loads(p.stdout.strip().splitlines()[-1])
        d = decode.decode(rp)
        for k in ("winner", "win_condition", "resign_message", "turns", "a_units", "b_units", "a_buildings", "b_buildings", "a_titanium", "b_titanium"):
            self.assertEqual(d["result"][k], res[k], k)
        self.assertEqual((res["win_condition"], res["resign_message"]), ("resigned", "probe resign"))
        outs = [e for e in d["events"] if e[1] == "stdout"]
        self.assertEqual([(e[0], e[3], e[4], e[5]) for e in outs[:1]], [(2, "A", "core", "DPOUT hello from the core\n")])
        PROBE_ROWS.append("resign probe: resign_message=%r win_condition=%r turns=%d equal the result JSON; stdout text of round 2 seen in BotOutput.stdout" % (
            res["resign_message"], res["win_condition"], res["turns"]))


class HeaderTest(unittest.TestCase):
    def test_header_equals_map_file(self):
        """The replay's map header must equal the map file (a Map message): size, rows, cores, game mode, pit."""
        names = ["dev/dev_open12", "dev/gen_mx_12x12", "dev/gen_rot_16x16"] + select_maps()   # includes oresund (economy mode + pit)
        for m in names:
            with self.subTest(map=m):
                with open(os.path.join(ROOT, "maps", m + ".map26"), "rb") as f:
                    b = f.read()
                mp = decode.parse(b, 0, len(b), "Map")
                run = matchrun.run_game(dict(a=V1, b=ST, map=m, seed=900))
                self.assertEqual(run["exit"], 0)
                h = decode.decode(run["replay"])["header"]
                if mp.get("pit") and not any("5" in "".join(str(t) for t in r.get("tiles", [])) for r in mp["rows"]):
                    # an old-format pit map: the engine widens it by the pit width when it loads it (proto comment on Pit.at)
                    self.assertEqual((h["width"], h["height"]), (mp["width"] + mp["pit"]["width"], mp["height"]))
                    self.assertEqual((h["game_mode"], h["pit"]), (mp.get("game_mode", 0), mp.get("pit")))
                    PROBE_ROWS.append("header of %s: map file %dx%d without void tiles + pit %s -> replay %dx%d (widened by the pit width, as the Pit comment says); game_mode and pit equal" % (
                        m, mp["width"], mp["height"], mp["pit"], h["width"], h["height"]))
                    continue
                self.assertEqual((h["width"], h["height"]), (mp["width"], mp["height"]))
                self.assertEqual(h["rows"], ["".join(str(t) for t in r.get("tiles", [])) for r in mp["rows"]])
                self.assertEqual(sorted((c["id"], c["team"], tuple(c["pos"])) for c in h["cores"]),
                                 sorted((c["id"], decode.team_name(c.get("team", 0)), decode._pos(c.get("position"))) for c in mp["cores"]))
                self.assertEqual(h["game_mode"], mp.get("game_mode", 0))
                self.assertEqual(h["pit"], mp.get("pit"))
                PROBE_ROWS.append("header of %s equals the map file (size, rows, cores, game_mode=%s, pit=%s)" % (m, h["game_mode"], h["pit"]))


SERVER_GAMES = [  # (replay file, match id, game number): read-only server data; maps are not scoring maps
    ("ladder_innovex_g1.replay26", "983a67d2-f65a-4d7a-b72a-6bc833eadeb5", 1),
    ("top_g1.replay26", "7c86ed3c-8810-4396-8775-c58f61f0696c", 1)]


class PreServerReplayTest(unittest.TestCase):  # named so that it runs before ResultMatchTest, which writes the check file
    """Server replays (folder in env FLORENT_SERVER_REPLAYS): winner side, win condition and rounds must equal `fcode match info <id> --json`
    (games[].winnerSide, winCondition, turnsPlayed). There is no `fcode run` result for them, so the numbers are not compared."""

    def test_server_games(self):
        folder = os.environ.get("FLORENT_SERVER_REPLAYS")
        if not folder:
            self.skipTest("FLORENT_SERVER_REPLAYS not set")
        for fn, mid, num in SERVER_GAMES:
            path = os.path.join(folder, fn)
            if not os.path.exists(path):
                self.skipTest(path + " missing")
            with self.subTest(replay=fn):
                p = subprocess.run([matchrun.FCODE, "match", "info", mid, "--json"], cwd=ROOT, capture_output=True, text=True)
                if p.returncode != 0:
                    self.skipTest("fcode match info unavailable: " + p.stderr[-100:])
                info = json.loads(p.stdout)
                game = [g for g in info["games"] if g["gameNumber"] == num][0]
                with open(os.path.join(ROOT, "harness", "pool_split.json")) as f:
                    scoring = json.load(f)["split"]["score"]   # names only, to refuse scoring maps
                self.assertNotIn(game["mapName"], scoring)
                d = decode.decode(path)
                self.assertEqual(d["result"]["winner"], game["winnerSide"].upper())
                self.assertEqual(d["result"]["win_condition"], game["winCondition"])
                self.assertEqual(d["result"]["turns"], game["turnsPlayed"])
                self.assertEqual(d["result"].get("resign_message"), game["resignMessage"])
                for side in "AB":   # the server's turret counts per side equal the turrets the decoder saw placed
                    built = {k: v for k, v in d["result"]["built"][side].items() if k in decode.TURRETS}
                    self.assertEqual(built, game["turrets" + side], side)
                PROBE_ROWS.append("server game %s game %d (map %s, %dx%d): winner %s, win_condition %s, rounds %d equal fcode match info" % (
                    mid[:8], num, game["mapName"], d["header"]["width"], d["header"]["height"], d["result"]["winner"], d["result"]["win_condition"], d["result"]["turns"]))


class ResultMatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games = game_list()
        cls.runs = matchrun.run_games(cls.games, procs=4)
        cls.rows = []

    @classmethod
    def tearDownClass(cls):
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        n_ok = sum(1 for r in cls.rows if r["ok"])
        lines = ["# Decoder check: decoder final state vs `fcode run --json` (docs/operations-v1.md K2). Test: tools/replay/test_decode.py",
                 "# Command: python3 -I tools/replay/test_decode.py   (games run with --tle 10, at most 4 processes, replays in a scratch folder)",
                 "# Compared fields: " + ", ".join(KEYS),
                 "# Select maps (harness/pool_split.json `select`) and dev maps only; the scoring maps are not used.",
                 "# Counting rule for units/buildings found by this comparison (differs from docs/florent-docs.md:854-862):",
                 "#   units = builder bots + turrets (core not counted); buildings = core + conveyor/splitter/harvester/barrier/mine (turrets not counted).",
                 "# Games are not deterministic (the same command can give a different game), so each row compares the one run it lists.",
                 ""]
        header = "%-3s %-22s %-24s %-4s %-13s %-17s %s" % ("ok", "a", "b", "seed", "map", "win_condition", "mismatch")
        lines.append(header)
        for r in cls.rows:
            g = r["game"]
            lines.append("%-3s %-22s %-24s %-4d %-13s %-17s %s" % ("yes" if r["ok"] else "NO", g["a"], g["b"], g["seed"], g["map"],
                                                              r["win_condition"], r["diff"] or "-"))
        lines.append("")
        lines.append("SUMMARY games=%d matched=%d mismatched=%d core_destroyed_games=%d draws=%d" % (
            len(cls.rows), n_ok, len(cls.rows) - n_ok,
            sum(1 for r in cls.rows if r["win_condition"] == "core_destroyed"), sum(1 for r in cls.rows if r["winner"] in (None, "draw"))))
        kinds = {}
        for r in cls.rows:
            for k, v in r["kinds_seen"].items():
                kinds[k] = kinds.get(k, 0) + v
        lines.append("ENTITY KINDS PLACED over all games (from the decoded replays): " + json.dumps(kinds, sort_keys=True))
        lines.append("WIN CONDITIONS: " + json.dumps({k: sum(1 for r in cls.rows if r["win_condition"] == k)
                                                       for k in sorted({r["win_condition"] for r in cls.rows})}))
        lines.append("")
        lines.append("PROBE (bots/_probe/decode_probe.py vs passive rush bot, dev_open12 seed 1): bot-reported builds equal decoded events")
        lines.extend("  " + x for x in PROBE_ROWS)
        lines.append("  final counts equal the game's result JSON: a_units=5 (1 builder + 4 turrets), a_buildings=4 (core, splitter, mine, barrier)")
        lines.append("")
        lines.append("# Commands (one per game):")
        for r in cls.runs:
            lines.append("$ " + r["cmd"].replace(matchrun.SCRATCH, "<scratch>") + (("   # RUSH_K default 4") if "rush" in r["cmd"] else ""))
        with open(OUT, "w") as f:
            f.write("\n".join(lines) + "\n")

    def test_every_game(self):
        for run in self.runs:
            g = run["game"]
            with self.subTest(game="%s vs %s %s s%d" % (g["a"], g["b"], g["map"], g["seed"])):
                self.assertEqual(run["exit"], 0, run.get("stderr"))
                res = run["result"]
                self.assertIsNotNone(res, run.get("stderr"))
                D = decode.decode(run["replay"])
                got = dict(D["result"])
                diffs = []
                for k in KEYS:
                    want = res.get(k)
                    if k == "winner" and want in (None, "draw"):
                        want = None
                    if got.get(k) != want:
                        diffs.append("%s: game=%r decoder=%r" % (k, res.get(k), got.get(k)))
                kinds = {}
                for e in D["events"]:
                    if e[1] == "place":
                        kinds[e[4]] = kinds.get(e[4], 0) + 1
                self.structure_checks(D, g, res)
                self.rows.append({"game": g, "ok": not diffs, "diff": "; ".join(diffs), "win_condition": res.get("win_condition"),
                                  "winner": res.get("winner"), "kinds_seen": kinds})
                self.assertEqual(diffs, [])

    def structure_checks(self, D, g, res):
        ev = D["events"]
        # every build action is on a tile orthogonally adjacent to the builder (position from MoveBuilderBot events)
        for e in ev:
            if e[1] == "build_action":
                self.assertEqual(abs(e[4] - e[6]) + abs(e[5] - e[7]), 1, e)
        # every fire event has a turret of some team on its `from` tile
        self.assertTrue(all(e[2] is not None for e in ev if e[1] == "fire"))
        # core_destroyed: the loser's core is removed in the last round with hp 0
        if res["win_condition"] == "core_destroyed":
            loser = "B" if res["winner"] == "A" else "A"
            last = D["rounds"][-1]
            self.assertEqual(last[loser]["core_hp"], 0)
            self.assertTrue(any(e[1] == "remove" and e[4] == "core" and e[3] == loser and e[0] == res["turns"] - 1 for e in ev))
        # the rush probe writes the core position + 1 into store slots 0 and 1: decoded UpdatePlayers.communication must show it
        for side, bot in (("A", g["a"]), ("B", g["b"])):
            if bot == RUSH and g.get("env", {}).get("RUSH_K") != "0":
                c = [c for c in D["header"]["cores"] if c["team"] == side][0]["pos"]
                comm = D["result"]["communication_last"][side]
                self.assertEqual(comm[:2], [c[0] + 1, c[1] + 1])

    def test_a_core_destroyed_game_is_included(self):
        self.assertTrue(any(r["result"] and r["result"].get("win_condition") == "core_destroyed" for r in self.runs))


if __name__ == "__main__":
    unittest.main(verbosity=1)
