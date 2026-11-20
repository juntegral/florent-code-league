"""Tests of the health recheck, the off-switch check and the release evaluation (fake back end). From the repo root:
python3 -I -m unittest discover -s loop/tests -t ."""
import os
import unittest

from loop.tests import helpers as H
from loop.tests.test_loop import Base, STRENGTHS, slurp
from loop import common, protect, referee, release_eval, run_iteration as ri, backends


def decl_of(base, n=1, cand="bots/cand_001"):
    cfg = common.load_config(base.paths)
    return cfg, referee.build_declaration(base.paths, cfg, base.state(), base.ops(), n, cand, "alpha")


class TestHealthRecheck(Base):
    def test_time_cut_that_does_not_come_back_is_cleared_and_written_down(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), defects={"bots/cand_001": {"A": "tle_once"}})
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.PASS)
        e = common.ledger_entries(self.paths)[-1]
        rc = e["health_rechecks"]
        self.assertGreaterEqual(len(rc), 1)
        self.assertTrue(all(x["outcome"] == "cleared" and x["second_tle"] == 0 for x in rc))
        self.assertEqual(e["stages"][0]["runs"], e["stages"][0]["games"] + len(rc))

    def test_time_cut_that_comes_back_rejects(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), defects={"bots/cand_001": {"B": "tle"}})
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.REJECT)
        self.assertEqual(r["result"]["stage_of_verdict"], "health")
        self.assertTrue(all(x["outcome"] == "kept" for x in r["result"]["health_rechecks"]))

    def test_other_defects_are_not_rechecked(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), defects={"bots/cand_001": {"A": "ti0"}})
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.REJECT)
        # since iteration 006 an idle flag is compared with the champion in the same set-up; the champion collects here, so kept
        self.assertTrue(all(x.get("kind") == "champion_same_flags" and x["outcome"] == "kept" for x in r["result"]["health_rechecks"]))


class TestOffSwitch(Base):
    def go(self, strengths=None, line="off_candidate: bots/cand_001_off", make_off=True, **fake):
        H.add_cand(self.paths, 1)
        if make_off:
            H.write(self.paths.root, "bots/cand_001_off/main.py", "# the candidate with its switch off\n")
        H.write(self.paths.root, "loop/proposals/001.md", "# proposal 1\n%s\n" % line)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), **fake)
        return ri.run(self.paths, kit, n=1, changed=[], log=lambda s: None)

    def test_no_line_says_so_in_the_ledger(self):
        r, _ = H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9})), 1) if H.add_cand(self.paths, 1) else None
        self.assertEqual(r["verdict"], referee.PASS)
        e = common.ledger_entries(self.paths)[-1]
        self.assertEqual(e["offswitch"], {"verdict": "skipped", "why": "끈 스위치 점검 없음"})
        self.assertNotIn("offswitch", [s["stage"] for s in e["stages"]])

    def test_equal_games_pass(self):
        r = self.go(aliases={"bots/cand_001_off": "bots/v1"})
        self.assertEqual(r["verdict"], referee.PASS)
        e = common.ledger_entries(self.paths)[-1]
        self.assertEqual(e["offswitch"]["verdict"], "pass")
        self.assertEqual([s["stage"] for s in e["stages"]][:2], ["health", "offswitch"])
        self.assertEqual(len(e["stages"][1:]), 5 - 1 + 1)           # offswitch, select, confirm_new, confirm_pool, gauntlet
        d = common.read_json(os.path.join(self.paths.declarations, "001.json"))
        self.assertEqual(d["off_switch"]["candidate"], "bots/cand_001_off")
        self.assertEqual(len(d["off_switch"]["maps"]), 3)
        self.assertEqual(d["off_switch"]["opponent"], "bots/v1")

    def test_different_games_void_the_iteration(self):
        r = self.go()                                              # no alias: the off configuration plays differently
        self.assertEqual(r["verdict"], referee.VOID)
        st = self.state()
        self.assertEqual(st["champion"], "bots/v1")
        self.assertEqual(st["consecutive_invalid"], 1)
        self.assertEqual(st["bank_used"], {})
        e = common.ledger_entries(self.paths)[-1]
        self.assertEqual(e["stage_of_verdict"], "offswitch")
        self.assertEqual(e["offswitch"]["verdict"], "void")
        self.assertEqual([s["stage"] for s in e["stages"]], ["health", "offswitch"])

    def test_a_champion_that_does_not_reproduce_is_named_in_the_reason(self):
        r = self.go(unstable=["bots/v1"], aliases={"bots/cand_001_off": "bots/v1"})
        self.assertEqual(r["verdict"], referee.VOID)
        e = common.ledger_entries(self.paths)[-1]
        self.assertIn("did not reproduce", e["offswitch"]["why"])

    def test_missing_or_misplaced_off_candidate_voids(self):
        r = self.go(make_off=False)
        self.assertEqual(r["verdict"], referee.VOID)
        self.assertTrue(any("does not exist" in p for p in r["problems"]))

    def test_off_candidate_outside_bots(self):
        r = self.go(line="off_candidate: loop/state.json")
        self.assertEqual(r["verdict"], referee.VOID)
        self.assertTrue(any("not under bots/" in p for p in r["problems"]))


class TestReleaseEval(Base):
    def kit(self):
        return H.kit_with(dict(STRENGTHS))

    def test_first_use_is_allowed_with_no_passes_and_records_everything(self):
        log = []
        r = release_eval.run(self.paths, self.kit(), changed=[], log=log.append)
        self.assertEqual(r["id"], "001", log)
        st = self.state()
        self.assertEqual(st["score_uses"], 1)
        d = os.path.join(self.paths.releases, "001")
        for f in ("declaration.json", "record.json", "table.md", "pairs.jsonl"):
            self.assertTrue(os.path.exists(os.path.join(d, f)), f)
        self.assertEqual([q["opponent"] for q in r["per_opponent"]], ["starter", "rush"])      # every opponent of the pool
        self.assertTrue(all(q["valid"] == 20 and q["clusters"] == 5 for q in r["per_opponent"]))
        ents = common.ledger_entries(self.paths)
        self.assertEqual([e["event"] for e in ents], ["release_declared", "release_result"])
        self.assertEqual(common.ledger_verify(self.paths), [])
        # the sealed names never reach the files
        for f in ("declaration.json", "record.json", "table.md", "pairs.jsonl"):
            self.assertNotIn("zzscore", slurp(os.path.join(d, f)).lower(), f)
        self.assertIn("S5", slurp(os.path.join(d, "table.md")))
        self.assertEqual(common.read_json(self.paths.state)["releases"][0]["champion"], "bots/v1")

    def test_second_use_needs_twenty_passes(self):
        release_eval.run(self.paths, self.kit(), changed=[], log=lambda s: None)
        st = self.state()
        st["passes"] = 19
        common.write_json(self.paths.state, st)
        r = release_eval.run(self.paths, self.kit(), changed=[], log=lambda s: None)
        self.assertIn("refused", r)
        self.assertEqual(self.state()["score_uses"], 1)
        self.assertFalse(os.path.exists(os.path.join(self.paths.releases, "002")))
        st["passes"] = 20
        common.write_json(self.paths.state, st)
        r = release_eval.run(self.paths, self.kit(), changed=[], log=lambda s: None)
        self.assertEqual(r["id"], "002")
        self.assertEqual(self.state()["score_uses"], 2)
        self.assertEqual(common.ledger_verify(self.paths), [])

    def test_refused_when_protection_fails_or_era_changed(self):
        H.write(self.paths.root, "loop/referee.py", "# edited\n")
        r = release_eval.run(self.paths, self.kit(), changed=[], log=lambda s: None)
        self.assertTrue(any("loop/referee.py changed" in p for p in r["refused"]))
        self.assertEqual(self.state()["score_uses"], 0)
        self.assertFalse(os.path.exists(self.paths.releases))

    def test_era_change_refuses(self):
        r = release_eval.run(self.paths, backends.FakeKit({"version": "fake 2"}), changed=[], log=lambda s: None)
        self.assertEqual(r["refused"], ["new era"])
        self.assertEqual(self.state()["score_uses"], 0)

    def test_declaration_edit_is_caught_by_the_chain(self):
        release_eval.run(self.paths, self.kit(), changed=[], log=lambda s: None)
        with open(os.path.join(self.paths.releases, "001", "declaration.json"), "a") as f:
            f.write(" ")
        self.assertTrue(common.ledger_verify(self.paths))

    def test_only_the_release_script_may_name_the_sealed_maps(self):
        H.write(self.paths.root, "loop/helper.py", "MAPS = ['zzscore2']\n")
        self.assertTrue(any("sealed map name #2 appears in loop/helper.py" in p for p in protect.scan_score_names(self.paths)))
        os.remove(os.path.join(self.paths.root, "loop", "helper.py"))
        H.write(self.paths.root, "loop/release_eval.py", "MAPS = ['zzscore2']\n")
        self.assertEqual(protect.scan_score_names(self.paths), [])

    def test_release_script_is_protected(self):
        H.write(self.paths.root, "loop/release_eval.py", "# stand-in\n")
        protect.init(self.paths)
        H.write(self.paths.root, "loop/release_eval.py", "# edited by the proposer\n")
        self.assertTrue(any("loop/release_eval.py changed" in p for p in protect.check_hashes(self.paths)))

    def test_releases_folder_is_an_allowed_path(self):
        self.assertEqual(protect.check_paths(["loop/releases/001/table.md"]), [])


if __name__ == "__main__":
    unittest.main()
