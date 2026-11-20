#!/usr/bin/env python3
"""Tests for ops/deep_queue.py and the selfcheck 'deep' check, on small fixtures (no platform calls).
Run: python3 -I ops/test_deep_queue.py"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
US = "us-id"


def game(n, mp, won, scored=False):
    return {"n": n, "map": mp, "we_won": won, "scored_map": scored, "win_condition": "core_destroyed", "winner_side": "A"}


def result(mid, kind, opp, ver, t, games, our_version=5, rating_before=2000.0, won=None):
    lost = sum(1 for g in games if g["we_won"] is False)
    w = sum(1 for g in games if g["we_won"] is True)
    return {"match_id": mid, "kind": kind, "opponent": {"team_id": opp, "team_name": opp.upper(), "version": ver},
            "our_version": our_version, "completed_at": t, "games": games, "rating_before": rating_before,
            "won": (w > lost) if won is None else won, "score_us": w, "score_opp": lost}


class DeepQueueTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "repo")
        for d in ("ops", "harness", "tools", os.path.join("loop", "ladder")):
            os.makedirs(os.path.join(self.root, d), exist_ok=True)
        os.symlink(os.path.join(REPO, "tools", "replay"), os.path.join(self.root, "tools", "replay"))
        self.w("harness/pool_split.json", {"split": {"select": [], "confirm": [], "score": ["sealed1"]}})
        # held-out pair (team hold, map m9) and a held-out challenge set
        self.w("ops/gauntlets.json", {"sets": {"x_holdout": {"entries": [{"team_id": "low", "maps": ["m9"]}]}}})
        self.w("ops/state.json", {"candidate_version": None})
        # ladder snapshots: 10:00 (low 1900, high 2500, high2 2600), 14:00 (low 1950); team "unk" is in no snapshot
        self.w("loop/ladder/20261120T100000Z-ladder.json", {"fetched_at": "20261120T100000Z", "teams": [
            {"team_id": "low", "rating": 1900.0}, {"team_id": "high", "rating": 2500.0}, {"team_id": "high2", "rating": 2600.0},
            {"team_id": "beaten", "rating": 1500.0}]})
        self.w("loop/ladder/20261120T140000Z-ladder.json", {"fetched_at": "20261120T140000Z", "teams": [
            {"team_id": "low", "rating": 1950.0}, {"team_id": "high", "rating": 2500.0}, {"team_id": "high2", "rating": 2600.0},
            {"team_id": "beaten", "rating": 1500.0}]})
        self.results = [
            # high2 met first in an unrated challenge, then beats us on the ladder with the same version: not new
            result("u0", "unrated", "high2", 3, "2026-11-20T09:00:00Z", [game(1, "m1", True)]),
            result("l1", "ladder", "low", 7, "2026-11-20T11:00:00Z", [game(1, "m1", False), game(2, "m9", False), game(3, "m2", True),
                                                                    game(4, "sealed1", False, scored=True), game(5, "m3", False)]),
            result("l2", "ladder", "high", 4, "2026-11-20T12:00:00Z", [game(1, "m1", False), game(2, "m2", False)]),
            result("l3", "ladder", "high2", 3, "2026-11-20T13:00:00Z", [game(1, "m1", False), game(2, "m2", False)]),
            result("l4", "ladder", "beaten", 2, "2026-11-20T13:30:00Z", [game(1, "m1", True), game(2, "m2", False), game(3, "m3", True)]),
            result("l5", "ladder", "unk", 1, "2026-11-20T09:30:00Z", [game(1, "m1", False)]),     # before any snapshot
            # a dissect ticket against low: every game queued (wins too) except the held-out pair and the sealed map
            result("d1", "unrated", "low", 7, "2026-11-20T15:00:00Z", [game(1, "m1", True), game(2, "m2", False), game(3, "m9", False),
                                                                     game(4, "sealed1", True, scored=True)]),
            # a verdict game of our version 6
            result("c1", "unrated", "high", 4, "2026-11-20T15:30:00Z", [game(1, "m1", False), game(2, "m2", True)], our_version=6),
        ]
        self.jl("ops/results.jsonl", self.results)
        self.jl("ops/challenges.jsonl", [
            {"match_id": "d1", "outcome": "sent", "purpose": "dissect", "expect_path": "experiments/expect/e.md", "expect_commit": "abc"},
            {"match_id": "c1", "outcome": "sent", "purpose": "verdict"},
            {"match_id": "u0", "outcome": "sent"}])
        self.env = dict(os.environ, OPS_ROOT=self.root, OPS_NOW="2026-11-20T16:00:00Z")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def w(self, rel, obj):
        with open(os.path.join(self.root, rel), "w") as f:
            json.dump(obj, f)

    def jl(self, rel, rows):
        with open(os.path.join(self.root, rel), "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")

    def read(self, rel):
        path = os.path.join(self.root, rel)
        if not os.path.isfile(path):
            return []
        with open(path) as f:
            return [json.loads(l) for l in f if l.strip()]

    def run_dq(self, *args, ok=True):
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "deep_queue.py")] + list(args), env=self.env,
                           capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def deep_keys(self):
        return sorted(x["key"] for x in self.read("ops/deep_queue.jsonl"))

    def test_deep_queue_is_dissect_only_without_candidate(self):
        r = self.run_dq()
        self.assertIn("+2 deep (dissect 2, candidate 0; 2 held-out or sealed left out)", r.stdout)
        self.assertEqual(self.deep_keys(), ["d1_1", "d1_2"])          # m9 is a held-out pair, game 4 a sealed map
        items = {x["key"]: x for x in self.read("ops/deep_queue.jsonl")}
        it = items["d1_1"]
        self.assertEqual((it["reason"], it["status"], it["expect_path"], it["expect_commit"], it["we_won"]),
                         ("dissect", "open", "experiments/expect/e.md", "abc", True))
        self.assertEqual((it["opp_team"], it["opp_version"], it["map"], it["our_version"], it["created"]),
                         ("LOW", 7, "m1", 5, "2026-11-20T16:00:00Z"))
        # ladder games are never queued for reading, and there is no skim queue
        self.assertFalse(any(x["kind"] == "ladder" for x in items.values()))
        self.assertFalse(os.path.exists(os.path.join(self.root, "ops", "skim_queue.jsonl")))

    def test_candidate_version_games(self):
        self.w("ops/state.json", {"candidate_version": 6})
        r = self.run_dq()
        self.assertIn("candidate 2", r.stdout)
        self.assertEqual(self.deep_keys(), ["c1_1", "c1_2", "d1_1", "d1_2"])

    def test_idempotent_and_dedup(self):
        self.run_dq()
        r = self.run_dq()
        self.assertIn("+0 deep", r.stdout)
        self.assertEqual(len(self.read("ops/deep_queue.jsonl")), 2)

    def test_target_candidates(self):
        self.run_dq()
        t = {x["team_id"]: x for x in self.read("ops/target_candidates.jsonl")}
        self.assertEqual(sorted(t), ["high", "low", "unk"])
        # low: rated 1900 at the 10:00 snapshot (taken before 11:00), we were 2000; first meeting with version 7
        self.assertEqual(t["low"]["reasons"], ["lower_rated", "new_version"])
        ev = t["low"]["events"][0]
        self.assertEqual((ev["rating_opp"], ev["rating_us"], ev["rating_snapshot"]), (1900.0, 2000.0, "20261120T100000Z-ladder.json"))
        # the record counts the series; its game counts leave out the held-out pair and the sealed map
        self.assertEqual(t["low"]["record"], {"series_w": 0, "series_l": 1, "series_d": 0, "games_w": 1, "games_l": 2,
                                              "games_excluded": 2})
        self.assertEqual((t["low"]["latest_version"], t["low"]["rating_latest"], t["low"]["status"]), (7, 1950.0, "suggested"))
        # high: rated above us, but beat us at our first meeting with version 4
        self.assertEqual(t["high"]["reasons"], ["new_version"])
        # unk: no snapshot at or before the match -> conservative "rating unknown"
        self.assertEqual(t["unk"]["reasons"][0], "lower_rated")
        self.assertEqual(t["unk"]["events"][0]["rating_note"], "rating unknown")
        self.assertEqual(t["unk"]["rating_unknown_events"], 1)
        # high2 (higher rated, version met before) and beaten (lost a game but won the series) are not candidates

    def test_target_status_kept_and_rewritten(self):
        self.run_dq()
        rows = self.read("ops/target_candidates.jsonl")
        for r in rows:
            if r["team_id"] == "low":
                r["status"] = "ticketed"
                r["note"] = "dissect plan 1"
        self.jl("ops/target_candidates.jsonl", rows)
        self.run_dq()
        t = {x["team_id"]: x for x in self.read("ops/target_candidates.jsonl")}
        self.assertEqual(len(t), 3)                       # one row per team, not appended twice
        self.assertEqual((t["low"]["status"], t["low"]["note"]), ("ticketed", "dissect plan 1"))
        self.assertEqual(t["high"]["status"], "suggested")

    def test_close(self):
        self.run_dq()
        r = self.run_dq("close", "d1", "1", "--note", "experiments/deep-reads/2026-11-20/d1_1.md", ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("is not a file inside the repo", r.stderr)
        note = os.path.join(self.root, "experiments", "deep-reads", "2026-11-20")
        os.makedirs(note)
        with open(os.path.join(note, "d1_1.md"), "w") as f:
            f.write("first deviation r31\n")
        self.run_dq("close", "d1", "1", "--note", "experiments/deep-reads/2026-11-20/d1_1.md", "--result", "scene appeared")
        items = {x["key"]: x for x in self.read("ops/deep_queue.jsonl")}
        self.assertEqual((items["d1_1"]["status"], items["d1_1"]["note"], items["d1_1"]["result"]),
                         ("closed", "experiments/deep-reads/2026-11-20/d1_1.md", "scene appeared"))
        self.assertEqual(items["d1_2"]["status"], "open")
        r = self.run_dq("close", "d1", "1", "--note", "experiments/deep-reads/2026-11-20/d1_1.md", ok=False)
        self.assertIn("already closed", r.stderr)


class SelfcheckDeepTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "ops"))
        spec = importlib.util.spec_from_file_location("selfcheck_mod", os.path.join(HERE, "selfcheck.py"))
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        self.mod.ROOT = self.tmp

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_flags_items_open_more_than_six_hours(self):
        rows = [{"match_id": "aaaaaaaa-1", "game": 1, "status": "open", "created": "2026-11-20T08:00:00Z"},
                {"match_id": "bbbbbbbb-1", "game": 2, "status": "open", "created": "2026-11-20T13:00:00Z"},
                {"match_id": "cccccccc-1", "game": 3, "status": "closed", "created": "2026-11-20T01:00:00Z"}]
        with open(os.path.join(self.tmp, "ops", "deep_queue.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        now = datetime(2026, 11, 20, 16, 0, tzinfo=timezone.utc)
        out = self.mod.check_deep(now)
        self.assertEqual(len(out), 1)
        self.assertIn("1 deep-reading item(s) open more than 6 h (oldest 8.0 h: aaaaaaaa game 1)", out[0])
        self.assertEqual(self.mod.check_deep(datetime(2026, 11, 20, 13, 0, tzinfo=timezone.utc)), [])

    def test_no_queue_is_ok(self):
        self.assertEqual(self.mod.check_deep(), [])


if __name__ == "__main__":
    unittest.main()
