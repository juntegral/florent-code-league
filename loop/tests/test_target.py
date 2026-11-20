"""Tests of the target-opponent mode (docs/operations-v1.md section 6, K8; loop/PROTOCOL.md `target:` line), fake back end.
python3 -I -m unittest discover -s loop/tests -t ."""
import json
import os
import unittest

from loop.tests import helpers as H
from loop.tests.test_loop import Base, STRENGTHS, HERE
from loop import common, referee

RUSH = "bots/_probe/rush.py"
CAND = "bots/cand_001"


class TestTarget(Base):
    def go(self, strengths, target=RUSH, **fake):
        from loop import run_iteration as ri
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "loop/proposals/001.md", "# proposal 1\ntarget: %s\n" % target)
        kit = H.kit_with(dict(STRENGTHS, **strengths), **fake)
        log = []
        r = ri.run(self.paths, kit, n=1, changed=[], log=log.append)
        return r, log

    def test_improved_against_target_only_passes(self):                       # (ㄱ)
        r, log = self.go({CAND: 0.0}, map_sd=0.0, matchups={CAND + "|" + RUSH: 0.9})
        self.assertEqual(r["verdict"], referee.PASS, "\n".join(log))
        self.assertEqual(self.state()["champion"], CAND)
        e = common.ledger_entries(self.paths)[-1]
        self.assertEqual(e["target"], RUSH)
        self.assertTrue(e["local_target"])
        sel = [s for s in e["stages"] if s["stage"] == "select"][0]
        self.assertEqual(sel["mode"], "target")
        self.assertEqual(len(sel["per_map_delta"]), 10)            # the per-map deltas are in the ledger
        self.assertGreater(sel["m_mean"], 0)
        self.assertEqual([s["stage"] for s in e["stages"]], ["health", "select", "champion_guard", "confirm_new", "confirm_pool", "gauntlet"])
        d = common.read_json(os.path.join(self.paths.declarations, "001.json"))
        self.assertEqual(d["target"]["path"], RUSH)
        self.assertIn("champion_guard", d["stages"])
        with open(os.path.join(self.paths.reports, "latest.md"), encoding="utf-8") as f:
            self.assertIn("표적 상대 모드", f.read())

    def test_better_on_target_but_clearly_worse_against_champion_is_rejected(self):      # (ㄴ)
        r, log = self.go({CAND: -0.6}, map_sd=0.0, matchups={CAND + "|" + RUSH: 1.5})
        self.assertEqual(r["verdict"], referee.REJECT, "\n".join(log))
        self.assertEqual(r["result"]["stage_of_verdict"], "champion_guard")
        sel = [s for s in r["result"]["stages"] if s["stage"] == "select"][0]
        self.assertEqual(sel["verdict"], "pass")                    # it did improve against the target
        self.assertEqual(self.state()["champion"], "bots/v1")

    def test_same_against_target_is_rejected_in_select(self):                 # (ㄷ)
        r, log = self.go({CAND: 0.0}, map_sd=0.0, m_sd=0.0)
        self.assertEqual(r["verdict"], referee.REJECT, "\n".join(log))
        self.assertEqual(r["result"]["stage_of_verdict"], "select")
        self.assertEqual(self.state()["bank_used"], {})

    def test_target_not_in_pool_is_void(self):                                # (ㄹ)
        r, log = self.go({CAND: 0.9}, target="bots/nowhere")
        self.assertEqual(r["verdict"], referee.VOID)
        self.assertTrue(any("not in the opponent pool" in p for p in r["problems"]))
        self.assertEqual(self.state()["consecutive_invalid"], 1)
        self.assertEqual(self.state()["champion"], "bots/v1")

    def test_target_that_is_the_champion_is_void(self):
        r, _ = self.go({CAND: 0.9}, target="bots/v1")                   # v1 is the champion but not in this pool: void either way
        self.assertEqual(r["verdict"], referee.VOID)

    def test_non_probe_target_is_not_local(self):                             # (ㅁ) the other side
        r, _ = self.go({CAND: 0.0}, target="bots/starter", map_sd=0.0, matchups={CAND + "|bots/starter": 0.9})
        e = common.ledger_entries(self.paths)[-1]
        self.assertEqual(e["target"], "bots/starter")
        self.assertFalse(e["local_target"])

    def test_no_target_line_keeps_the_old_rules(self):
        H.add_cand(self.paths, 1)
        r, _ = H.run(self.paths, H.kit_with(dict(STRENGTHS, **{CAND: 0.9})), 1)
        e = common.ledger_entries(self.paths)[-1]
        self.assertNotIn("target", e)
        self.assertEqual([s["stage"] for s in e["stages"]], ["health", "select", "confirm_new", "confirm_pool", "gauntlet"])


class TestTargetSameStrength(unittest.TestCase):
    def test_same_strength_pass_rate_in_target_mode(self):
        paths = H.make_root()
        self.addCleanup(H.cleanup, paths)
        H.add_cand(paths, 1)
        H.write(paths.root, "loop/proposals/001.md", "# p\ntarget: %s\n" % RUSH)
        cfg = common.load_config(paths)
        st = common.read_json(paths.state)
        ops = common.read_json(paths.opponents)["opponents"]
        d = referee.build_declaration(paths, cfg, st, ops, 1, CAND, "alpha")
        self.assertEqual(d["target"]["path"], RUSH)
        passes, stage = 0, {}
        for seed in range(100):
            kit = H.kit_with(dict(STRENGTHS, **{CAND: 0.3, "bots/v1": 0.3}), seed=seed, map_sd=0.1)
            res = referee.judge(paths, d, kit, cfg, os.path.join(paths.runs, "t%d" % seed))
            passes += res["verdict"] == referee.PASS
            for s in res["stages"]:
                stage[s["stage"]] = stage.get(s["stage"], 0) + (s["verdict"] == "pass")
        out = {"trials": 100, "mode": "target (rush probe)", "map_sd": 0.1, "m_model": {"m_scale": 0.25, "m_sd": 0.05},
               "same_strength_pass_rate": passes / 100, "same_strength_stage_passes": stage}
        with open(os.path.join(HERE, "null_rate_target.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print("\nNULL_RATE_TARGET same-strength candidate passed %d of 100 (stage passes %s)" % (passes, stage))
        self.assertLessEqual(passes / 100, 0.10)


if __name__ == "__main__":
    unittest.main()


class TestHealthDecisiveWin(unittest.TestCase):
    """docs/rules-audit.md finding 1: a core-kill win with nothing collected must not be flagged idle."""

    def test_flags(self):
        from loop import referee
        st = {"tle_over10_max": 0}
        base = {"ran": True, "ti": 0, "buildings": 1, "exceptions": 0, "tle": 0, "detail": ""}
        self.assertEqual(referee._health_flags(dict(base), st), ["ti=0", "bld<3"])
        self.assertEqual(referee._health_flags(dict(base, won_decisive=False), st), ["ti=0", "bld<3"])
        self.assertEqual(referee._health_flags(dict(base, won_decisive=True), st), [])
        # exceptions and time-outs are still flagged on a win
        self.assertEqual(referee._health_flags(dict(base, won_decisive=True, exceptions=1), st), ["exc"])


class TestUnparsedTargetLine(unittest.TestCase):
    """docs/decisions.md 2026-11-20: '- target: path  (comment)' was read as 'no target'; it must void instead."""

    def test_loose_line_is_not_silently_ignored(self):
        import tempfile
        from loop import referee
        d = tempfile.mkdtemp()

        class P:
            proposals = d
        for text, want in (("target: bots/_probe/x.py\n", "bots/_probe/x.py"),
                           ("- target: bots/_probe/x.py  (why)\n", "<unparsed target line>"),
                           ("no target here\n", None)):
            open(os.path.join(d, "007.md"), "w").write(text)
            self.assertEqual(referee.target_line(P, 7), want)
        plan = referee.target_plan(P, {}, [{"name": "x", "path": "bots/_probe/x.py"}], 7)
        self.assertIsNone(plan)
        open(os.path.join(d, "007.md"), "w").write("- target: bots/_probe/x.py  (why)\n")
        plan = referee.target_plan(P, {}, [{"name": "x", "path": "bots/_probe/x.py"}], 7)
        self.assertFalse(plan["in_pool"])


class TestHealthChampionSameFlags(unittest.TestCase):
    """Iteration 006: a map on which the champion itself collects 0 Ti in a seat must not reject the candidate."""

    def run_stage(self, champ_ti):
        import tempfile
        from loop import referee

        class Kit:
            def health(self, bot, opp, mp, seed, seat):
                ti = champ_ti if bot == "bots/champ" else 0
                return {"ran": True, "ti": ti, "buildings": 7, "exceptions": 0, "tle": 0, "detail": "", "won_decisive": False}
        decl = {"candidate": "bots/cand", "champion": "bots/champ",
                "stages": {"health": {"maps": ["m1"], "seats": ["B"], "opponent": "bots/champ", "seed": 1, "tle_over10_max": 0}}}
        res, rows = referee.stage_health(Kit(), decl, {}, tempfile.mkdtemp())
        return res

    def test_cleared_when_champion_same(self):
        self.assertEqual(self.run_stage(0)["verdict"], "pass")

    def test_kept_when_champion_collects(self):
        self.assertEqual(self.run_stage(500)["verdict"], "reject")


class TestEntryConsistency(unittest.TestCase):
    """2026-11-20: the loop plays c_report.py, the platform main.py; a folder whose two entries differ must be rejected."""

    def run_stage(self, same):
        import tempfile
        from loop import referee
        root = tempfile.mkdtemp()
        for b in ("bots/cand", "bots/champ"):
            os.makedirs(os.path.join(root, b))
            open(os.path.join(root, b, "main.py"), "w").write("class Player:\n    def run(self, ct):\n        pass\n")
            open(os.path.join(root, b, "c_report.py"), "w").write("class Player:\n    def run(self, ct):\n        pass\n")

        class Kit:
            def game(self, bot, opp, mp, seed):
                ti = 100 if (same or not bot.endswith("c_report.py") or "champ" in bot) else 50
                return {"ran": True, "winner": "A", "a_ti": ti, "b_ti": 10, "detail": ""}

            def health(self, bot, opp, mp, seed, seat):
                return {"ran": True, "ti": 100, "buildings": 9, "exceptions": 0, "tle": 0, "detail": "", "won_decisive": False}
        decl = {"candidate": "bots/cand", "champion": "bots/champ",
                "stages": {"health": {"maps": ["m1"], "seats": ["A"], "opponent": "bots/champ", "seed": 1, "tle_over10_max": 0}}}
        import unittest.mock as um
        with um.patch.object(referee.upload_lint, "lint", return_value=[]):
            res, _ = referee.stage_health(Kit(), decl, {}, tempfile.mkdtemp(), root=root)
        return res

    def test_same_passes(self):
        self.assertEqual(self.run_stage(True)["verdict"], "pass")

    def test_mismatch_rejects(self):
        r = self.run_stage(False)
        self.assertEqual(r["verdict"], "reject")
        self.assertIn("entry mismatch", r["why"])
