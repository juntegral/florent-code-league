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


GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


class TestPurposeAndExpectation(Base):
    """--purpose tags every row; purpose dissect is sent only with a committed expectation (docs/decisions.md 2026-11-20 20:55)."""

    def setUp(self):
        super().setUp()
        self.sets({"s": {"entries": [{"team": "T0", "team_id": "t0", "pin_match": "p0", "maps": MAPS[:2]}]},
                   "x_holdout": {"entries": [{"team": "T9", "team_id": "t9", "maps": ["m3"]}]}})
        self.git("init", "-q")
        os.makedirs(os.path.join(self.root, "experiments", "expect"))
        self.exp = os.path.join("experiments", "expect", "e1.md")

    def git(self, *args, date="2026-11-19T17:00:00Z"):
        env = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date, **GIT_ENV)
        r = subprocess.run(["git", "-C", self.root] + list(args), capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def write_exp(self, text="expect: the strike line is cut before r60\n"):
        with open(os.path.join(self.root, self.exp), "w") as f:
            f.write(text)

    def commit_exp(self, date="2026-11-19T17:00:00Z"):
        self.write_exp()
        self.git("add", self.exp, date=date)
        self.git("commit", "-q", "-m", "expectation", date=date)
        return self.git("log", "-1", "--format=%H")

    def dissect(self, *extra):
        return self.run_cli("dissect", "--team-id", "t0", "--team", "T0", "--match", "p0", "--maps", "m1,m2",
                            "--expect", self.exp, *extra)

    def assert_refused(self, r, words):
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn(words, r.stderr)
        self.assertEqual(self.calls(), [])          # refused before any platform call
        self.assertEqual(self.read_log(), [])

    def test_default_purpose_is_verdict(self):
        r = self.run_cli("run", "s")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x["purpose"] for x in self.read_log()], ["verdict"])

    def test_purpose_is_logged(self):
        r = self.run_cli("run", "s", "--purpose", "scout")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read_log()[0]["purpose"], "scout")
        # the verdict row has not been played by a scout row: the set still has its entry pending for verdict
        r = self.run_cli("plan", "s")
        self.assertIn("1 not yet played", r.stdout)

    def test_missing_file_refused(self):
        self.assert_refused(self.dissect(), "is not a file inside the repo")

    def test_untracked_file_refused(self):
        self.write_exp()
        self.assert_refused(self.dissect(), "not tracked by git")

    def test_uncommitted_change_refused(self):
        self.commit_exp()
        self.write_exp("changed after the commit\n")
        self.assert_refused(self.dissect(), "uncommitted changes")

    def test_staged_but_not_committed_refused(self):
        self.write_exp()
        self.git("add", self.exp)
        self.assert_refused(self.dissect(), "uncommitted changes")

    def test_committed_after_now_refused(self):
        self.commit_exp(date="2026-11-19T19:00:00Z")      # OPS_NOW is 18:00
        self.assert_refused(self.dissect(), "not before now")

    def test_outside_repo_refused(self):
        out = os.path.join(self.tmp, "outside.md")
        open(out, "w").write("x\n")
        r = self.run_cli("dissect", "--team-id", "t0", "--maps", "m1", "--expect", out)
        self.assert_refused(r, "is not a file inside the repo")

    def test_run_dissect_needs_expect(self):
        self.assert_refused(self.run_cli("run", "s", "--purpose", "dissect"), "needs --expect")

    def test_committed_file_accepted(self):
        h = self.commit_exp()
        r = self.dissect()
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = self.read_log()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["purpose"], row["outcome"], row["expect_path"], row["expect_commit"]), ("dissect", "sent", self.exp, h))
        self.assertEqual((row["team_id"], row["pin_match"], row["maps"], row["set"]), ("t0", "p0", ["m1", "m2"], None))
        self.assertIn("match unrated t0 --match p0 --map m1 --map m2", [c for c in self.calls() if c.startswith("match unrated")][0])

    def test_run_set_with_dissect_purpose_accepted(self):
        h = self.commit_exp()
        r = self.run_cli("run", "s", "--purpose", "dissect", "--expect", self.exp)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([(x["purpose"], x["expect_commit"]) for x in self.read_log()], [("dissect", h)])

    def test_dissect_keeps_map_refusals_and_held_out(self):
        self.commit_exp()
        self.assert_refused(self.run_cli("dissect", "--team-id", "t0", "--maps", "m1,sealed1", "--expect", self.exp),
                            "sealed scoring map")
        self.assert_refused(self.run_cli("dissect", "--team-id", "t0", "--maps", ",".join(MAPS[:8]), "--expect", self.exp),
                            "1..7 maps required")
        self.assert_refused(self.run_cli("dissect", "--team-id", "t9", "--maps", "m1,m3", "--expect", self.exp),
                            "held-out (opponent, map) pairs")
        self.assert_refused(self.run_cli("run", "x_holdout", "--purpose", "dissect", "--expect", self.exp), "is held out")

    def test_dissect_respects_rate_window(self):
        self.commit_exp()
        self.log([{"t": "2026-11-19T17:55:00.000Z", "kind": "unrated", "outcome": "sent", "team_id": "x", "maps": ["m1"],
                   "match_id": "old-%d" % i, "our_version_at_send": 2} for i in range(5)])
        r = self.dissect()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("0 free slots", r.stdout)
        self.assertFalse(any(c.startswith("match unrated") for c in self.calls()))

    def test_expect_only_for_dissect(self):
        self.commit_exp()
        self.assert_refused(self.run_cli("run", "s", "--expect", self.exp), "--expect is for purpose dissect only")


if __name__ == "__main__":
    unittest.main()
