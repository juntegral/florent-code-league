#!/usr/bin/env python3
"""Tests for ops/process_losses.py and tools/replay/losstag.py with a fake fcode (no platform calls).
Run: python3 -I ops/test_process_losses.py"""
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
sys.path.insert(0, os.path.join(REPO, "tools", "replay"))
import losstag  # noqa: E402

FAKE = r'''#!/usr/bin/env python3
import os, shutil, sys
d = os.environ["FAKE_DIR"]
a = sys.argv[1:]
with open(os.path.join(d, "calls.log"), "a") as f:
    f.write(" ".join(a) + "\n")
if a[:2] == ["match", "replay"]:
    mid, game, path = a[2], a[a.index("--game") + 1], a[a.index("--output") + 1]
    if os.path.isfile(os.path.join(d, "badreplay_%s_%s" % (mid, game))):
        sys.stderr.write("fake: download failed\n"); sys.exit(1)
    shutil.copy(os.environ["FAKE_REPLAY"], path)
    sys.exit(0)
sys.stderr.write("fake: unexpected command\n"); sys.exit(9)
'''
OPP = {"team_id": "opp-id", "team_name": "Opp", "version": 7}


def row(mid, game, mp="mapx", ver=3, seat="B", winner="A", cond="core_destroyed", rounds=109, replay=None, opp=OPP):
    return {"key": "%s_%s" % (mid, game), "match_id": mid, "game": game, "map": mp, "seed": 1, "opponent": opp,
            "our_version": ver, "our_seat": seat, "winner_side": winner, "win_condition": cond, "rounds": rounds,
            "kind": "unrated", "completed_at": "2026-01-01T00:00:00Z", "features_file": None, "replay_path": replay}


class LosstagTest(unittest.TestCase):
    def test_sample_metrics_and_tags(self):
        r = losstag.analyze(SAMPLE, "B")
        m = r["metrics"]
        self.assertEqual((m["winner"], m["win_condition"], m["turns"], m["end_round"]), ("A", "core_destroyed", 109, 108))
        self.assertEqual(m["comms_layout"], "v1")          # bots/v1 head: core x, y and valid bit 12
        self.assertIsNone(m["strike"])                     # v1 has no strike phase
        self.assertEqual(m["ended_before"], [200])
        self.assertIsNotNone(m["sides"]["us"]["core_first_hit"])
        tags = {t["tag"]: t for t in r["tags"]}
        self.assertIn("CORE_RUSHED", tags)
        self.assertEqual(tags["CORE_RUSHED"]["round"], m["sides"]["us"]["core_first_hit"]["round"])
        self.assertNotIn("NO_STRIKE", tags)
        for t in r["tags"]:
            self.assertTrue(set(("tag", "round", "metric", "value", "rule")) <= set(t))

    def test_winner_gets_no_tags(self):
        self.assertEqual(losstag.analyze(SAMPLE, "A")["tags"], [])

    def test_rules_on_synthetic_metrics(self):
        def m(**kw):
            base = {"us": "B", "winner": "A", "end_round": 999, "turns": 1000, "win_condition": "titanium_collected",
                    "combat_damage": 0, "execution": {"tle_turns": 0, "tle_first": None, "stdout_errors": 0, "stdout_error_first": None},
                    "strike": None, "enemy_core_first_hit": None,
                    "sides": {s: {"ti_collected": {"50": 0, "100": 0, "200": 500}, "ti_collected_final": 1000, "spike_kill_rounds": [],
                                  "core_first_hit": None, "core_hp_min": 500} for s in ("us", "them")}}
            base.update(kw)
            return base
        self.assertEqual([t["tag"] for t in losstag.tags(m())], ["ECONOMY_RACE"])
        self.assertEqual([t["tag"] for t in losstag.tags(m(combat_damage=5))], ["LATE_TITANIUM"])
        x = m(combat_damage=5)
        x["sides"]["us"]["spike_kill_rounds"] = [10, 20, 30, 300]
        x["sides"]["us"]["ti_collected"]["200"] = 100
        t = {t["tag"]: t for t in losstag.tags(x)}
        self.assertEqual(t["SPIKE_STRANGLE"]["round"], 30)
        y = m(combat_damage=5, strike={"go": None, "place": None, "fire": None, "max_phase": 0, "changes": []})
        self.assertIn("NO_STRIKE", [t["tag"] for t in losstag.tags(y)])
        z = m(combat_damage=5, strike={"go": 50, "place": 70, "fire": 80, "max_phase": 3, "changes": []},
              enemy_core_first_hit={"round": 85, "by": "sentinel"})
        t = {t["tag"]: t for t in losstag.tags(z)}
        self.assertEqual(t["STRIKE_FAILED"]["round"], 80)
        self.assertNotIn("NO_STRIKE", t)
        e = m(execution={"tle_turns": 2, "tle_first": 40, "stdout_errors": 0, "stdout_error_first": None})
        self.assertEqual({t["tag"]: t["round"] for t in losstag.tags(e)}["EXECUTION"], 40)


class ProcessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "root")
        self.fake = os.path.join(self.tmp, "fake")
        self.scratch = os.path.join(self.tmp, "scratch")
        for d in (os.path.join(self.root, "ops"), os.path.join(self.root, "harness"), os.path.join(self.root, "tools"), self.fake):
            os.makedirs(d, exist_ok=True)
        os.symlink(os.path.join(REPO, "tools", "replay"), os.path.join(self.root, "tools", "replay"))
        json.dump({"split": {"score": ["scoremap"]}}, open(os.path.join(self.root, "harness", "pool_split.json"), "w"))
        json.dump({"active": None, "versions": {"1": {"comms": "v1"}, "3": {"comms": "v3"}}},
                  open(os.path.join(self.root, "ops", "our_versions.json"), "w"))
        with open(os.path.join(self.root, "ops", "results.jsonl"), "w") as f:
            f.write(json.dumps({"match_id": "old", "our_version": 1, "completed_at": "2025-12-01T00:00:00Z"}) + "\n")
            f.write(json.dumps({"match_id": "new", "our_version": 3, "completed_at": "2026-01-02T00:00:00Z"}) + "\n")
        open(os.path.join(self.root, "ops", "gaps.jsonl"), "w").close()
        exe = os.path.join(self.tmp, "fcode")
        open(exe, "w").write(FAKE)
        os.chmod(exe, os.stat(exe).st_mode | stat.S_IXUSR)
        self.exe = exe
        local = os.path.join(self.tmp, "have.replay26")
        shutil.copy(SAMPLE, local)
        self.pending([row("m1", 1, replay=local), row("m1", 2), row("m2", 1), row("m3", 1, mp="scoremap"),
                      row("m3", 2, mp="sognefjord"), row("m4", 1, winner="B"), row("m5", 1, ver=1)])

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def pending(self, rows):
        with open(os.path.join(self.root, "ops", "losses_pending.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")

    def run_it(self):
        env = dict(os.environ, OPS_ROOT=self.root, FCODE_BIN=self.exe, FLORENT_SCRATCH=self.scratch, FAKE_DIR=self.fake,
                   FAKE_REPLAY=SAMPLE)
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "process_losses.py")], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip().splitlines()[-1]

    def jl(self, name):
        path = os.path.join(self.root, "ops", name)
        return [json.loads(l) for l in open(path) if l.strip()] if os.path.exists(path) else []

    def calls(self):
        path = os.path.join(self.fake, "calls.log")
        return open(path).read().splitlines() if os.path.exists(path) else []

    def test_drain_tags_and_gap(self):
        s = self.run_it()
        self.assertIn("ok=4", s)
        self.assertIn("refused_scoring_map=2", s)
        self.assertIn("decode_mismatch=1", s)
        self.assertIn("still_pending=0", s)
        self.assertIn("gaps_opened=1", s)
        self.assertEqual(self.jl("losses_pending.jsonl"), [])
        tags = {t["key"]: t for t in self.jl("loss_tags.jsonl")}
        self.assertEqual(len(tags), 7)
        self.assertEqual(tags["m3_1"]["status"], "refused_scoring_map")
        self.assertEqual(tags["m3_2"]["status"], "refused_scoring_map")
        self.assertEqual(tags["m4_1"]["status"], "decode_mismatch")
        self.assertIn("CORE_RUSHED", [t["tag"] for t in tags["m1_1"]["tags"]])
        # scoring maps are never downloaded or read; only the two games without a replay file were downloaded
        got = [c for c in self.calls() if c.startswith("match replay")]
        self.assertEqual(sorted(c.split()[2] + "_" + c.split()[4] for c in got), ["m1_2", "m2_1", "m4_1", "m5_1"])
        self.assertFalse(any("m3" in c for c in self.calls()))
        self.assertFalse(os.path.exists(os.path.join(self.scratch, "m3_game_1.replay26")))
        # the gap: CORE_RUSHED against Opp in 3 games of our active version 3 (m1_1, m1_2, m2_1); m5_1 is version 1
        gaps = self.jl("gaps.jsonl")
        self.assertEqual(len(gaps), 1)
        g = gaps[0]
        self.assertEqual(g["id"], "auto:opp-id:CORE_RUSHED:v3")
        self.assertEqual(sorted(e["key"] for e in g["evidence"]), ["m1_1", "m1_2", "m2_1"])
        self.assertEqual(g["explains"], "3/3")
        self.assertEqual(g["status"], "열림")
        for e in g["evidence"]:
            self.assertTrue(e["metric"] and e["round"] is not None)

    def test_idempotent_and_status_kept(self):
        self.run_it()
        tags_before = open(os.path.join(self.root, "ops", "loss_tags.jsonl")).read()
        gaps = self.jl("gaps.jsonl")
        gaps[0]["status"] = "후보 만듦(c001)"
        with open(os.path.join(self.root, "ops", "gaps.jsonl"), "w") as f:
            f.write(json.dumps(gaps[0], ensure_ascii=False) + "\n")
        n = len(self.calls())
        s = self.run_it()
        self.assertIn("processed=0", s)
        self.assertIn("gaps_opened=0", s)
        self.assertEqual(open(os.path.join(self.root, "ops", "loss_tags.jsonl")).read(), tags_before)
        self.assertEqual(len(self.calls()), n)
        # a new loss of the same pattern updates the entry and keeps the status someone set
        self.pending([row("m6", 1)])
        s = self.run_it()
        self.assertIn("gaps_updated=1", s)
        g = self.jl("gaps.jsonl")[0]
        self.assertEqual(g["status"], "후보 만듦(c001)")
        self.assertEqual(g["explains"], "4/4")

    def test_failed_download_stays_pending(self):
        open(os.path.join(self.fake, "badreplay_m2_1"), "w").close()
        s = self.run_it()
        self.assertIn("download_failed=1", s)
        self.assertIn("still_pending=1", s)
        self.assertEqual([r["key"] for r in self.jl("losses_pending.jsonl")], ["m2_1"])
        self.assertIn("gaps_opened=0", s)               # only 2 games of the pattern so far
        os.remove(os.path.join(self.fake, "badreplay_m2_1"))
        s = self.run_it()
        self.assertIn("ok=1", s)
        self.assertIn("gaps_opened=1", s)

    def test_holdout_games_are_not_read(self):
        TOP = {"team_id": "top-id", "team_name": "Top", "version": 2}
        json.dump({"sets": {"top5": {"entries": [{"team_id": "top-id", "maps": ["mapx"]}]},
                            "top5_holdout": {"entries": [{"team_id": "top-id", "maps": ["lofoten", "samso", "inari"]}]}}},
                  open(os.path.join(self.root, "ops", "gauntlets.json"), "w"))
        with open(os.path.join(self.root, "ops", "challenges.jsonl"), "w") as f:
            f.write(json.dumps({"match_id": "h1", "set": "top5_holdout"}) + "\n")
            f.write(json.dumps({"match_id": "c1", "set": "top5"}) + "\n")
        self.pending([row("h1", 1, mp="mapx"),                 # (a) a holdout challenge, any map, any opponent
                      row("l1", 1, mp="lofoten", opp=TOP),      # (b) held-out map against a top-five team, a ladder game
                      row("l2", 1, mp="inari", opp=TOP),
                      row("l3", 1, mp="lofoten"),               # held-out map, not a top-five team: tagged
                      row("c1", 1, mp="mapx", opp=TOP)])        # a top-five team on another map: tagged
        s = self.run_it()
        # since 1c4f74f (2026-11-25) the verdict maps lofoten, samso, inari are refused for every opponent before the
        # holdout check (never downloaded or decoded): l1, l2 and l3 are refused, h1 is held out, c1 is tagged
        self.assertIn("refused_scoring_map=3", s)
        self.assertIn("skipped_holdout=1", s)
        self.assertIn("ok=1", s)
        tags = {t["key"]: t for t in self.jl("loss_tags.jsonl")}
        self.assertEqual(tags["h1_1"]["skipped"], "holdout")
        self.assertEqual(tags["h1_1"]["we_won"], False)
        self.assertEqual(tags["h1_1"]["win_condition"], "core_destroyed")
        self.assertNotIn("metrics", tags["h1_1"])
        self.assertNotIn("tags", tags["h1_1"])
        self.assertTrue(tags["h1_1"]["holdout_rule"].startswith("a"))
        for k in ("l1_1", "l2_1", "l3_1"):
            self.assertEqual(tags[k]["status"], "refused_scoring_map")
            self.assertNotIn("metrics", tags[k])
            self.assertNotIn("tags", tags[k])
        self.assertEqual(tags["c1_1"]["status"], "ok")
        got = [c.split()[2] for c in self.calls() if c.startswith("match replay")]
        self.assertEqual(sorted(got), ["c1"])                    # held-out and verdict-map games are never downloaded
        for mid in ("h1", "l1", "l2"):
            self.assertFalse(os.path.exists(os.path.join(self.scratch, "%s_game_1.replay26" % mid)))

    def test_refuses_other_commands(self):
        sys.path.insert(0, HERE)
        os.environ["OPS_ROOT"] = self.root
        import importlib
        import process_losses
        importlib.reload(process_losses)
        pr = process_losses.Processor()
        with self.assertRaises(SystemExit):
            pr.run_fcode(["match", "unrated", "x"])
        with self.assertRaises(SystemExit):
            pr.run_fcode(["submit"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
