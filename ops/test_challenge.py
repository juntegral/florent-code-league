#!/usr/bin/env python3
"""Tests for ops/challenge.py with a fake fcode (no platform calls).  Run: python3 -I ops/test_challenge.py"""
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SAMPLE = os.path.join(REPO, "ops", "fixtures", "sample.replay26")   # ops/fixtures/make_sample.sh
if not os.path.isfile(SAMPLE):
    subprocess.run([os.path.join(REPO, "ops", "fixtures", "make_sample.sh")], capture_output=True)

US = "us-id"
MAPS = ["m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8", "m9", "m10", "m11", "m12"]

FAKE = r'''#!/usr/bin/env python3
import json, os, shutil, sys
d = os.environ["FAKE_DIR"]
a = sys.argv[1:]
with open(os.path.join(d, "calls.log"), "a") as f:
    f.write(" ".join(a) + "\n")
def out(name):
    p = os.path.join(d, name)
    if not os.path.isfile(p):
        sys.stderr.write("fake: no fixture " + name + "\n"); sys.exit(3)
    sys.stdout.write(open(p).read()); sys.exit(0)
if a[:2] == ["submission", "list"]:
    out("submissions.json")
if a[:2] == ["match", "list"]:
    out("list_unrated.json")
if a[:2] == ["match", "tests"]:
    out("tests.json")
if a[:2] == ["match", "unrated"]:
    if os.path.isfile(os.path.join(d, "RATE")):
        sys.stderr.write("Error: rate limit exceeded (5 per 20 minutes)\n"); sys.exit(1)
    c = os.path.join(d, "counter")
    n = int(open(c).read()) + 1 if os.path.isfile(c) else 1
    open(c, "w").write(str(n))
    print(json.dumps({"matchId": "new-%d" % n})); sys.exit(0)
if a[:2] == ["match", "info"]:
    out("info_%s.json" % a[2])
if a[:2] == ["match", "replay"]:
    shutil.copy(os.environ["FAKE_REPLAY"], a[a.index("--output") + 1]); sys.exit(0)
sys.stderr.write("fake: unexpected command\n"); sys.exit(9)
'''


def load_module():
    spec = importlib.util.spec_from_file_location("challenge_mod", os.path.join(HERE, "challenge.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def info(mid, our_seat, our_version, opp, results, conds=None, status="complete"):
    """results: list of 'W'/'L' per game (from our side)."""
    opp_id, opp_name = opp
    a = (US, "meowsaurus", our_version) if our_seat == "A" else (opp_id, opp_name, None)
    b = (opp_id, opp_name, None) if our_seat == "A" else (US, "meowsaurus", our_version)
    games = []
    for i, r in enumerate(results):
        w = US if r == "W" else opp_id
        games.append({"gameNumber": i + 1, "mapName": MAPS[i], "winnerId": w, "winnerSide": "a",
                      "winCondition": (conds[i] if conds else "core_destroyed"), "turnsPlayed": 200})
    return {"match": {"id": mid, "status": status, "teamAId": a[0], "teamAName": a[1], "teamAVersion": a[2],
                      "teamBId": b[0], "teamBName": b[1], "teamBVersion": b[2]}, "games": games}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "repo")
        self.fake = os.path.join(self.tmp, "fake")
        for d in ("ops", "harness", "maps", "tools", self.fake):
            os.makedirs(os.path.join(self.root, d) if not os.path.isabs(d) else d, exist_ok=True)
        os.symlink(os.path.join(REPO, "tools", "replay"), os.path.join(self.root, "tools", "replay"))
        for m in MAPS + ["sealed1"]:
            open(os.path.join(self.root, "maps", m + ".map26"), "w").close()
        json.dump({"split": {"select": [], "confirm": [], "score": ["sealed1"]}},
                  open(os.path.join(self.root, "harness", "pool_split.json"), "w"))
        json.dump({"our_team_id": US, "sleep_s": 0}, open(os.path.join(self.root, "ops", "config.json"), "w"))
        self.sets({"s": {"entries": [{"team": "T%d" % i, "team_id": "t%d" % i, "pin_match": "p%d" % i, "maps": MAPS[:7]}
                                     for i in range(7)]}})
        self.fixture("submissions.json", [{"version": 1, "isActive": False}, {"version": 2, "isActive": True}])
        self.fixture("list_unrated.json", {"matches": []})
        self.fixture("tests.json", [])
        fb = os.path.join(self.tmp, "fcode")
        open(fb, "w").write(FAKE)
        os.chmod(fb, os.stat(fb).st_mode | stat.S_IEXEC)
        self.env = dict(os.environ, OPS_ROOT=self.root, FCODE_BIN=fb, FAKE_DIR=self.fake, FAKE_REPLAY=SAMPLE,
                        FLORENT_SCRATCH=os.path.join(self.tmp, "scratch"), OPS_NOW="2026-11-19T18:00:00.000Z", OPS_SLEEP="0")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def sets(self, sets):
        json.dump({"sets": sets}, open(os.path.join(self.root, "ops", "gauntlets.json"), "w"))

    def fixture(self, name, obj):
        json.dump(obj, open(os.path.join(self.fake, name), "w"))

    def log(self, rows):
        with open(os.path.join(self.root, "ops", "challenges.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")

    def read_log(self):
        p = os.path.join(self.root, "ops", "challenges.jsonl")
        return [json.loads(l) for l in open(p)] if os.path.isfile(p) else []

    def calls(self):
        p = os.path.join(self.fake, "calls.log")
        return open(p).read().splitlines() if os.path.isfile(p) else []

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", os.path.join(HERE, "challenge.py")] + list(args),
                              capture_output=True, text=True, env=self.env)


class TestSets(Base):
    def test_sealed_map_refused(self):
        self.sets({"s": {"entries": [{"team": "T", "team_id": "t", "maps": ["m1", "sealed1"]}]}})
        r = self.run_cli("plan", "s")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("sealed scoring map", r.stderr)
        self.assertNotIn("sealed1", r.stderr)   # the name itself is not printed
        self.assertFalse(any("unrated" in c for c in self.calls()))

    def test_random_maps_refused(self):
        self.sets({"s": {"entries": [{"team": "T", "team_id": "t", "maps": []}]}})
        r = self.run_cli("run", "s")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("random maps are not allowed", r.stderr)

    def test_unknown_map_refused(self):
        self.sets({"s": {"entries": [{"team": "T", "team_id": "t", "maps": ["nowhere"]}]}})
        r = self.run_cli("run", "s")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not in the pool", r.stderr)


class TestRun(Base):
    def test_sends_only_free_slots_with_pin_and_maps(self):
        # two of our unrated matches in the platform list within the last 20 minutes -> 3 free slots
        self.fixture("list_unrated.json", {"matches": [{"createdAt": "2026-11-19T17:50:00.000Z"},
                                                       {"createdAt": "2026-11-19T17:45:00.000Z"},
                                                       {"createdAt": "2026-11-19T17:30:00.000Z"}]})
        r = self.run_cli("run", "s")
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = self.read_log()
        self.assertEqual([x["outcome"] for x in rows], ["sent"] * 3)
        self.assertEqual([x["match_id"] for x in rows], ["new-1", "new-2", "new-3"])
        self.assertTrue(all(x["our_version_at_send"] == 2 for x in rows))
        sent = [c for c in self.calls() if c.startswith("match unrated")]
        self.assertEqual(len(sent), 3)
        self.assertIn("match unrated t0 --match p0 --map m1 --map m2", sent[0])
        # a second run in the same window sends nothing
        r = self.run_cli("run", "s")
        self.assertEqual(len([c for c in self.calls() if c.startswith("match unrated")]), 3)
        self.assertIn("0 free slots", r.stdout)

    def test_log_counts_toward_window(self):
        self.log([{"t": "2026-11-19T17:55:00.000Z", "kind": "unrated", "outcome": "sent", "team_id": "x", "maps": ["m1"],
                   "match_id": "old-%d" % i, "our_version_at_send": 2} for i in range(4)])
        r = self.run_cli("run", "s")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len([c for c in self.calls() if c.startswith("match unrated")]), 1)

    def test_rate_limited_stops_and_is_logged(self):
        open(os.path.join(self.fake, "RATE"), "w").close()
        r = self.run_cli("run", "s")
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = self.read_log()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["outcome"], "rate_limited")

    def test_already_played_entries_are_skipped(self):
        # an unpinned logged challenge whose match is the entry's pin counts as played (the baseline backfill case)
        self.log([{"t": "2026-11-19T10:00:00.000Z", "kind": "unrated", "outcome": "sent", "team_id": "t0", "pin_match": None,
                   "maps": MAPS[:7], "match_id": "p0", "our_version_at_send": 2}])
        r = self.run_cli("plan", "s")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("6 not yet played", r.stdout)
        self.assertNotIn("unrated t0 ", r.stdout)
        r = self.run_cli("plan", "s", "--repeat", "2")
        self.assertIn("7 not yet played", r.stdout)


class TestRefusals(unittest.TestCase):
    def test_forbidden_commands(self):
        mod = load_module()
        fc = mod.Fcode("/bin/false")
        for args in (["submit", "bots/v1"], ["submission", "activate", "2"], ["submission", "upload", "x"],
                     ["match", "test", "a", "b"], ["login"]):
            with self.assertRaises(SystemExit):
                fc.run(args)


class TestCompare(Base):
    def setUp(self):
        super().setUp()
        self.sets({"s": {"entries": [{"team": "T%d" % i, "team_id": "t%d" % i, "pin_match": "base-%d" % i, "maps": MAPS[:7]}
                                     for i in range(2)]}})

    def make(self, base, cand, conds=None, cand_seat="A"):
        rows = []
        for i in range(2):
            opp = ("t%d" % i, "T%d" % i)
            self.fixture("info_base-%d.json" % i, info("base-%d" % i, "B", 1, opp, base[i], conds))
            self.fixture("info_cand-%d.json" % i, info("cand-%d" % i, cand_seat, 2, opp, cand[i], conds))
            rows.append({"t": "2026-11-19T10:00:00.000Z", "kind": "unrated", "outcome": "sent", "team_id": "t%d" % i,
                         "pin_match": None, "maps": MAPS[:7], "match_id": "base-%d" % i, "our_version_at_send": 1})
            rows.append({"t": "2026-11-19T11:00:00.000Z", "kind": "unrated", "outcome": "sent", "team_id": "t%d" % i,
                         "pin_match": "base-%d" % i, "maps": MAPS[:7], "match_id": "cand-%d" % i, "our_version_at_send": 2})
        self.log(rows)
        r = self.run_cli("collect")
        self.assertEqual(r.returncode, 0, r.stderr)
        return self.run_cli("compare", "1", "2", "--set", "s")

    def test_pass_when_better_everywhere(self):
        r = self.make([list("LLLLLLL"), list("LLLLLLL")], [list("WWWLLLL"), list("WWLLLLL")])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("14 paired blocks", r.stdout)
        self.assertIn("verdict: pass", r.stdout)

    def test_fail_when_one_opponent_clearly_worse(self):
        r = self.make([list("LLLLLLL"), list("WWWWWWW")], [list("WWWWWWW"), list("WWWLLLL")])
        self.assertIn("verdict: fail (clearly worse on d against: T1)", r.stdout)

    def test_not_judged_with_few_blocks(self):
        self.sets({"s": {"entries": [{"team": "T0", "team_id": "t0", "pin_match": "base-0", "maps": MAPS[:7]}]}})
        r = self.make([list("LLLLLLL"), list("LLLLLLL")], [list("WLLLLLL"), list("LLLLLLL")])
        self.assertIn("verdict: not judged (7 blocks < 10)", r.stdout)

    def test_titanium_games_use_replay_share(self):
        conds = ["titanium_collected"] * 7
        # both versions in seat B on the same replay -> identical shares -> dm 0 for every block
        r = self.make([list("LLLLLLL"), list("LLLLLLL")], [list("LLLLLLL"), list("LLLLLLL")], conds, cand_seat="B")
        self.assertEqual(r.returncode, 0, r.stderr)
        ti = os.listdir(os.path.join(self.root, "ops", "cache", "challenge_ti"))
        self.assertEqual(len(ti), 28)
        self.assertIn("verdict: fail (mean dm +0.0000 not above 2 SE", r.stdout)


class TestPure(unittest.TestCase):
    def test_sign_test(self):
        mod = load_module()
        self.assertAlmostEqual(mod.sign_test_p(5, 0), 1 / 32.0)
        self.assertAlmostEqual(mod.sign_test_p(0, 0), 1.0)
        self.assertAlmostEqual(mod.sign_test_p(1, 1), 0.75)

    def test_verdict_rules(self):
        mod = load_module()
        rows = [{"team": "A", "dd": 0.0, "dm": 0.1} for _ in range(10)]
        self.assertEqual(mod.k10_verdict(rows)[0], "pass")
        rows[0]["dd"] = -1.0
        self.assertTrue(mod.k10_verdict(rows)[0].startswith("fail"))
        rows = [{"team": "A", "dd": 0.0, "dm": None}] + [{"team": "A", "dd": 0.0, "dm": 0.1}] * 9
        self.assertTrue(mod.k10_verdict(rows)[0].startswith("not judged"))



class TestSeatShare(Base):
    """The titanium share is read from our seat: the same replay seen from the other seat gives the other share."""

    def test_seat_flip(self):
        tc = TestCompare("test_titanium_games_use_replay_share")
        tc.__dict__.update(self.__dict__)
        tc.sets({"s": {"entries": [{"team": "T%d" % i, "team_id": "t%d" % i, "pin_match": "base-%d" % i, "maps": MAPS[:7]}
                                   for i in range(2)]}})
        r = tc.make([list("LLLLLLL")] * 2, [list("LLLLLLL")] * 2, ["titanium_collected"] * 7, cand_seat="A")
        # sample replay: seat A collected 0, seat B 1310 -> version 1 (seat B) share 1, version 2 (seat A) share 0
        self.assertIn("dm mean -1.0000", r.stdout)


if __name__ == "__main__":
    unittest.main()
