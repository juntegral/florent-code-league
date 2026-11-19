#!/usr/bin/env python3
"""Tests for ops/intel.py with a fake fcode (no platform calls).  Run: python3 -I ops/test_intel.py"""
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
SAMPLE = os.path.join(REPO, "ops", "fixtures", "sample.replay26")   # ops/fixtures/make_sample.sh: winner A, core_destroyed, 109 turns

if not os.path.isfile(SAMPLE):
    subprocess.run([os.path.join(REPO, "ops", "fixtures", "make_sample.sh")], capture_output=True)

US, OPP, TOP = "us-id", "opp-id", "top-id"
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
if a[0] == "ladder":
    out("ladder.json")
if a[:2] == ["match", "list"]:
    out("list_%s.json" % a[a.index("--team") + 1])
if a[:2] == ["match", "info"]:
    out("info_%s.json" % a[2])
if a[:2] == ["match", "replay"]:
    mid, game, path = a[2], a[a.index("--game") + 1], a[a.index("--output") + 1]
    if os.path.isfile(os.path.join(d, "badreplay_%s_%s" % (mid, game))):
        sys.stderr.write("fake: download failed\n"); sys.exit(1)
    shutil.copy(os.environ["FAKE_REPLAY"], path)
    sys.exit(0)
sys.stderr.write("fake: unexpected command\n"); sys.exit(9)
'''


def item(mid, a, b, sa, sb, winner, t, va=1, vb=2):
    return {"id": mid, "status": "complete", "winnerId": winner, "scoreA": sa, "scoreB": sb, "rated": True, "triggeredBy": "ladder",
            "eloDeltaA": 5.0, "eloDeltaB": -5.0, "completedAt": t, "createdAt": t, "teamAId": a[0], "teamAName": a[1],
            "teamAVersion": va, "teamBId": b[0], "teamBName": b[1], "teamBVersion": vb, "ratingABefore": 1500, "ratingBBefore": 1500}


def game(n, mp, side, cond="core_destroyed", turns=109):
    return {"gameNumber": n, "mapName": mp, "mapSeed": 100 + n, "winnerSide": side, "winnerId": None, "winCondition": cond,
            "turnsPlayed": turns, "turretsA": {}, "turretsB": {}}


class IntelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "root")
        self.fake = os.path.join(self.tmp, "fake")
        self.scratch = os.path.join(self.tmp, "scratch")
        for d in ("ops", "harness", "tools", self.fake):
            os.makedirs(d if os.path.isabs(d) else os.path.join(self.root, d), exist_ok=True)
        os.symlink(os.path.join(REPO, "tools", "replay"), os.path.join(self.root, "tools", "replay"))
        json.dump({"split": {"score": ["scoremap"]}}, open(os.path.join(self.root, "harness", "pool_split.json"), "w"))
        json.dump({"our_team_id": US, "our_team_name": "us", "top_n": 1, "per_team_m": 3, "recent_opponents": 2, "replay_cap": 40,
                   "sleep_s": 0, "ladder_limit": 5}, open(os.path.join(self.root, "ops", "config.json"), "w"))
        exe = os.path.join(self.tmp, "fcode")
        open(exe, "w").write(FAKE)
        os.chmod(exe, os.stat(exe).st_mode | stat.S_IXUSR)
        self.exe = exe
        # world: we (A) beat OPP on games 1 (normal map), lost game 2 (normal map), game 3 on a scoring map.  TOP plays OPP too.
        m1 = item("m1", (US, "us"), (OPP, "Opp Team!"), 1, 2, OPP, "2026-01-01T10:00:00Z", va=1, vb=7)
        m2 = item("m2", (TOP, "Top"), (OPP, "Opp Team!"), 1, 0, TOP, "2026-01-01T09:00:00Z", va=3, vb=7)
        self.w("ladder.json", [{"teamId": TOP, "teamName": "Top", "rating": 2000, "matchesPlayed": 9, "_rank": 1, "ladderBanned": False,
                                 "members": [{"name": "personal"}]},
                               {"teamId": US, "teamName": "us", "rating": 1500, "matchesPlayed": 2, "_rank": 2}])
        self.w("list_%s.json" % US, {"matches": [m1], "next_cursor": None})
        self.w("list_%s.json" % OPP, {"matches": [m1, m2], "next_cursor": None})
        self.w("list_%s.json" % TOP, {"matches": [m2], "next_cursor": None})
        # sample replay winner is A: game 1 winner A (= us), game 2 winner A (= us); make game 2 a loss for us by seat B in m2? keep simple:
        # in m1 we are A -> games won by A are our wins; game 2 declared winner B (decode would disagree) is avoided; use game 4 (winner A)
        self.w("info_m1.json", {"match": m1, "games": [game(1, "mapx", "A"), game(2, "scoremap", "A"), game(3, "mapy", "A")]})
        self.w("info_m2.json", {"match": m2, "games": [game(1, "mapx", "A")]})

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def w(self, name, obj):
        with open(os.path.join(self.fake, name), "w") as f:
            json.dump(obj, f)

    def run_intel(self):
        env = dict(os.environ, OPS_ROOT=self.root, FCODE_BIN=self.exe, FLORENT_SCRATCH=self.scratch, FAKE_DIR=self.fake, FAKE_REPLAY=SAMPLE)
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "intel.py")], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip().splitlines()[-1]

    def calls(self):
        return open(os.path.join(self.fake, "calls.log")).read().splitlines()

    def snapshot(self):
        snap = {}
        for dp, _, fns in os.walk(os.path.join(self.root, "ops")):
            for fn in fns:
                if fn in ("intel_log.txt",):
                    continue
                path = os.path.join(dp, fn)
                snap[os.path.relpath(path, self.root)] = open(path).read()
        return snap

    def test_basic_and_scored_skipped(self):
        s = self.run_intel()
        self.assertIn("new_matches=1", s)
        self.assertIn("downloaded=3", s)           # m1 games 1,3 + m2 game 1
        self.assertIn("skipped_scored_games=1", s)
        self.assertIn("failures=0", s)
        got = [l for l in self.calls() if l.startswith("match replay")]
        self.assertFalse(any("--game 2" in l and "m1" in l for l in got))      # the scoring map is never downloaded
        self.assertFalse(os.path.exists(os.path.join(self.scratch, "m1_game_2.replay26")))
        self.assertFalse(os.path.exists(os.path.join(self.root, "ops", "features", "m1_2.json")))
        for f in ("m1_1.json", "m1_3.json", "m2_1.json"):
            self.assertTrue(os.path.exists(os.path.join(self.root, "ops", "features", f)), f)
        rows = [json.loads(l) for l in open(os.path.join(self.root, "ops", "results.jsonl"))]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["our_seat"], "A")
        self.assertEqual(rows[0]["games"][1]["scored_map"], True)
        self.assertEqual(rows[0]["games"][0]["we_won"], True)
        self.assertEqual(rows[0]["rating_change"], 5.0)
        ladders = os.listdir(os.path.join(self.root, "loop", "ladder"))
        self.assertEqual(len(ladders), 1)
        self.assertNotIn("members", open(os.path.join(self.root, "loop", "ladder", ladders[0])).read())
        # no non-read-only command was ever issued
        for l in self.calls():
            self.assertTrue(l.split()[0] in ("ladder", "match", "team"), l)
            self.assertNotIn("unrated", l.split()[:2])

    def test_idempotent(self):
        self.run_intel()
        before = self.snapshot()
        n_calls = len(self.calls())
        s = self.run_intel()
        self.assertIn("new_matches=0", s)
        self.assertIn("downloaded=0", s)
        self.assertEqual(self.snapshot(), before)
        extra = [l for l in self.calls()[n_calls:] if l.startswith("match replay") or l.startswith("match info")]
        self.assertEqual(extra, [])                 # info cached, features present: nothing re-fetched

    def test_failure_does_not_stop_and_is_retried(self):
        open(os.path.join(self.fake, "badreplay_m1_1"), "w").close()
        s = self.run_intel()
        self.assertIn("failures=1", s)
        self.assertIn("downloaded=2", s)
        self.assertFalse(os.path.exists(os.path.join(self.root, "ops", "features", "m1_1.json")))
        self.assertTrue(os.path.exists(os.path.join(self.root, "ops", "features", "m1_3.json")))
        log = open(os.path.join(self.root, "ops", "intel_log.txt")).read()
        self.assertIn("FAIL", log)
        self.assertIn("m1", log)
        os.remove(os.path.join(self.fake, "badreplay_m1_1"))
        s = self.run_intel()
        self.assertIn("downloaded=1", s)
        self.assertTrue(os.path.exists(os.path.join(self.root, "ops", "features", "m1_1.json")))

    def test_missing_fixture_is_logged_and_run_goes_on(self):
        os.remove(os.path.join(self.fake, "list_%s.json" % TOP))
        s = self.run_intel()
        self.assertIn("failures=1", s)
        self.assertTrue(os.path.exists(os.path.join(self.root, "ops", "opponents", "Opp_Team.json")))

    def test_decode_check_rejects_disagreement(self):
        self.w("info_m2.json", {"match": item("m2", (TOP, "Top"), (OPP, "Opp Team!"), 0, 1, OPP, "2026-01-01T09:00:00Z"),
                                "games": [game(1, "mapx", "B")]})      # server says B won; replay says A
        s = self.run_intel()
        self.assertIn("failures=1", s)
        self.assertFalse(os.path.exists(os.path.join(self.root, "ops", "features", "m2_1.json")))

    def test_replay_cap(self):
        cfg = json.load(open(os.path.join(self.root, "ops", "config.json")))
        cfg["replay_cap"] = 1
        json.dump(cfg, open(os.path.join(self.root, "ops", "config.json"), "w"))
        s = self.run_intel()
        self.assertIn("downloaded=1", s)
        self.assertIn("replay_cap_hit", s)

    def test_opponent_doc_appends_and_keeps_old_versions(self):
        self.run_intel()
        path = os.path.join(self.root, "ops", "opponents", "Opp_Team.json")
        doc = json.load(open(path))
        self.assertEqual(doc["team_id"], OPP)
        self.assertEqual(sorted(doc["versions"]), ["7"])
        v7 = doc["versions"]["7"]
        self.assertEqual(v7["match_ids"], ["m1", "m2"])
        self.assertEqual(v7["vs_us"]["n_matches"], 1)
        self.assertEqual(v7["summary"]["n_games"], 3)
        # a new version of the same team appears later; the old version's data must survive
        m3 = item("m3", (US, "us"), (OPP, "Opp Team!"), 4, 3, US, "2026-01-02T10:00:00Z", va=1, vb=8)
        self.w("list_%s.json" % US, {"matches": [m3, item("m1", (US, "us"), (OPP, "Opp Team!"), 1, 2, OPP, "2026-01-01T10:00:00Z", 1, 7)],
                                     "next_cursor": None})
        self.w("info_m3.json", {"match": m3, "games": [game(1, "mapx", "A")]})
        self.run_intel()
        doc2 = json.load(open(path))
        self.assertEqual(sorted(doc2["versions"]), ["7", "8"])
        self.assertEqual(doc2["versions"]["7"]["summary"], v7["summary"])
        self.assertEqual(doc2["versions"]["8"]["match_ids"], ["m3"])
        self.assertEqual(doc2["versions"]["8"]["vs_us"]["we_won"], 1)
        rows = [json.loads(l) for l in open(os.path.join(self.root, "ops", "results.jsonl"))]
        self.assertEqual([r["match_id"] for r in rows], ["m1", "m3"])        # appended, not rewritten

    def test_losses_pending_excludes_scored_maps_and_dedups(self):
        # we are B in m4: sample winner A = opponent wins -> a loss on a normal map; and a loss on the scoring map
        m4 = item("m4", (OPP, "Opp Team!"), (US, "us"), 1, 0, OPP, "2026-01-03T10:00:00Z", va=7, vb=1)
        self.w("list_%s.json" % US, {"matches": [m4], "next_cursor": None})
        self.w("info_m4.json", {"match": m4, "games": [game(1, "mapx", "A"), game(2, "scoremap", "A")]})
        self.run_intel()
        path = os.path.join(self.root, "ops", "losses_pending.jsonl")
        rows = [json.loads(l) for l in open(path)]
        self.assertEqual([(r["match_id"], r["game"], r["map"]) for r in rows], [("m4", 1, "mapx")])
        self.run_intel()
        self.assertEqual(len(open(path).read().splitlines()), 1)

    def test_refuses_write_commands(self):
        sys.path.insert(0, HERE)
        os.environ["OPS_ROOT"] = self.root
        import importlib
        import intel
        importlib.reload(intel)
        it = intel.Intel()
        with self.assertRaises(SystemExit):
            it.run_fcode(["match", "unrated", "x"])
        with self.assertRaises(SystemExit):
            it.run_fcode(["submit"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
