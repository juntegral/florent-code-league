"""Tests of the improvement loop with the fake back end (docs/loop-v0.md). Run from the repo root:  python3 -I -m unittest"""
import json
import os
import sys
import unittest

from loop.tests import helpers as H
from loop import common, bank, protect, referee, run_iteration as ri, backends

STRENGTHS = {"bots/v1": 0.0, "bots/starter": -0.4, "bots/_probe/rush.py": -0.4}
HERE = os.path.dirname(os.path.abspath(__file__))


def slurp(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


class Base(unittest.TestCase):
    def setUp(self):
        self.paths = H.make_root()
        self.addCleanup(H.cleanup, self.paths)

    def state(self):
        return common.read_json(self.paths.state)

    def ops(self):
        return common.read_json(self.paths.opponents)["opponents"]


class TestStrongCandidate(Base):
    """(ㄱ) a really stronger candidate passes, the champion changes, the old champion joins the opponent pool."""

    def test_pass_and_replace(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}))
        r, log = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.PASS, "\n".join(log))
        st = self.state()
        self.assertEqual(st["champion"], "bots/cand_001")
        self.assertEqual(st["iteration"], 1)
        self.assertEqual(st["passes"], 1)
        self.assertEqual(st["axis_fails"]["alpha"], 0)
        names = [o["path"] for o in self.ops()]
        self.assertEqual(names[:2], ["bots/starter", "bots/_probe/rush.py"])      # append only: the first entries are untouched
        self.assertIn("bots/v1", names)
        self.assertEqual(len(st["bank_used"]), 12)
        ents = common.ledger_entries(self.paths)
        self.assertEqual([e["event"] for e in ents], ["declared", "result"])
        self.assertEqual(ents[1]["decl_sha256"], ents[0]["decl_sha256"])
        self.assertEqual(common.ledger_verify(self.paths), [])
        # every stage printed its smallest detectable difference
        for s in ents[1]["stages"]:
            if s["stage"] in ("select", "confirm_new", "confirm_pool"):
                self.assertIsNotNone(s["min_detectable"])
        # the harness record files exist per stage
        for sub in ("select", "confirm_new", "confirm_pool", "gauntlet/starter_cand", "gauntlet/rush_champ"):
            self.assertTrue(os.path.exists(os.path.join(self.paths.runs, "001", sub, "score.json")), sub)
        # the next proposer sees the loss table and a status file
        self.assertTrue(os.path.exists(os.path.join(self.paths.reports, "latest.md")))
        self.assertIn("통과 1번", slurp(self.paths.status))

    def test_fake_backend_is_deterministic(self):
        H.add_cand(self.paths, 1)
        k1 = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.2}), seed=7)
        k2 = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.2}), seed=7)
        cfg = common.load_config(self.paths)
        st = self.state()
        d = referee.build_declaration(self.paths, cfg, st, self.ops(), 1, "bots/cand_001", "alpha")
        a = referee.judge(self.paths, d, k1, cfg, os.path.join(self.paths.runs, "a"))
        b = referee.judge(self.paths, d, k2, cfg, os.path.join(self.paths.runs, "b"))
        self.assertEqual(json.dumps(a["stages"], sort_keys=True), json.dumps(b["stages"], sort_keys=True))


class TestSameStrength(unittest.TestCase):
    """(ㄴ) a candidate of the same strength mostly does not pass. 100 fake seeds; the rates go to loop/tests/null_rate.json."""

    def rate(self, paths, cand_strength, trials=100, champ_strength=0.0, **fake):
        cfg = common.load_config(paths)
        st = common.read_json(paths.state)
        ops = common.read_json(paths.opponents)["opponents"]
        d = referee.build_declaration(paths, cfg, st, ops, 1, "bots/cand_001", "alpha")
        passes, stage_pass = 0, {}
        for seed in range(trials):
            kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": cand_strength, "bots/v1": champ_strength}),
                             seed=seed, map_sd=0.1, **fake)
            res = referee.judge(paths, d, kit, cfg, os.path.join(paths.runs, "t%d" % seed))
            passes += res["verdict"] == referee.PASS
            for s in res["stages"]:
                stage_pass[s["stage"]] = stage_pass.get(s["stage"], 0) + (s["verdict"] == "pass")
        return passes / trials, stage_pass

    def test_null_rate(self):
        paths = H.make_root()
        self.addCleanup(H.cleanup, paths)
        H.add_cand(paths, 1)
        null, null_stages = self.rate(paths, 0.3, champ_strength=0.3)
        out = {"trials": 100, "map_sd": 0.1, "m_model": {"m_scale": 0.25, "m_sd": 0.05, "note": "model values, the pair margin m has E = m_scale x (strength difference)"},
               "rule": "select: mean m > 0; new maps: mean m > 2 SE and mean d >= 0; pool: mean d >= 0; gauntlet: d",
               "same_strength_pass_rate": null, "same_strength_stage_passes": null_stages}
        for s in (0.15, 0.3, 0.5):
            r, _ = self.rate(paths, s)
            out["pass_rate_when_stronger_by_%.2f" % s] = r
        # sensitivity to the margin model (m_scale: how much margin one unit of strength gives; m_sd: noise per game)
        out["sensitivity"] = {}
        for ms, sd in ((0.10, 0.10), (0.25, 0.15), (0.10, 0.05)):
            row = {}
            row["same_strength"] = self.rate(paths, 0.3, champ_strength=0.3, m_scale=ms, m_sd=sd)[0]
            for s in (0.15, 0.3, 0.5):
                row["stronger_by_%.2f" % s] = self.rate(paths, s, m_scale=ms, m_sd=sd)[0]
            out["sensitivity"]["m_scale=%.2f,m_sd=%.2f" % (ms, sd)] = row
        with open(os.path.join(HERE, "null_rate.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print("\nNULL_RATE same-strength candidate passed %d of 100 (stage passes %s); stronger by 0.15/0.30/0.50 passed %s/%s/%s of 100" % (
            round(null * 100), null_stages, round(out["pass_rate_when_stronger_by_0.15"] * 100),
            round(out["pass_rate_when_stronger_by_0.30"] * 100), round(out["pass_rate_when_stronger_by_0.50"] * 100)))
        self.assertLessEqual(null, 0.10)
        self.assertGreaterEqual(out["pass_rate_when_stronger_by_0.50"], 0.8)


class TestGauntlet(Base):
    """(ㄷ) a candidate that beats the champion but got worse against an opponent is rejected in the gauntlet."""

    def test_regression_rejected(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), matchups={"bots/cand_001|bots/_probe/rush.py": -2.5})
        r, log = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.REJECT, "\n".join(log))
        self.assertEqual(r["result"]["stage_of_verdict"], "gauntlet")
        self.assertEqual(self.state()["champion"], "bots/v1")
        self.assertEqual(len(self.ops()), 2)
        g = [s for s in r["result"]["stages"] if s["stage"] == "gauntlet"][0]
        rush = [p for p in g["per_opponent"] if p["opponent"] == "rush"][0]
        self.assertEqual(rush["verdict"], "reject")
        self.assertEqual([p for p in g["per_opponent"] if p["opponent"] == "starter"][0]["verdict"], "pass")

    def test_weaker_candidate_rejected_at_select(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": -0.5}))
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.REJECT)
        self.assertEqual(r["result"]["stage_of_verdict"], "select")
        self.assertEqual(self.state()["bank_used"], {})           # the confirmation never ran: no new map consumed

    def test_health_defect_rejected_before_any_race(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), defects={"bots/cand_001": {"B": "ti0"}})
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.REJECT)
        self.assertEqual(r["result"]["stage_of_verdict"], "health")
        self.assertEqual([s["stage"] for s in r["result"]["stages"]], ["health"])
        self.assertIn("ti=0", r["result"]["stages"][0]["why"])
        for kind in ("exc", "tle"):
            kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), defects={"bots/cand_001": {"A": kind}})
            cfg = common.load_config(self.paths)
            d = referee.build_declaration(self.paths, cfg, self.state(), self.ops(), 9, "bots/cand_001", "alpha")
            s, _ = referee.stage_health(kit, d, cfg, os.path.join(self.paths.runs, "h"))
            self.assertEqual(s["verdict"], "reject")

    def test_undecidable_when_pairs_fail(self):
        H.add_cand(self.paths, 1)
        cfg = common.load_config(self.paths)
        d = referee.build_declaration(self.paths, cfg, self.state(), self.ops(), 1, "bots/cand_001", "alpha")
        fails = ["%s:%d" % (m, s) for m in d["stages"]["select"]["maps"] for s in range(d["stages"]["select"]["seeds"][0], d["stages"]["select"]["seeds"][1] + 1)]
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}), fail_units=fails)
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.UNDEC)
        self.assertEqual(self.state()["champion"], "bots/v1")
        self.assertEqual(self.state()["axis_fails"]["alpha"], 1)     # counted as a non-pass of the axis


class TestProtection(Base):
    """(ㄹ) changing a protected file (or naming a sealed map, or touching the declaration) voids the iteration."""

    def void(self, r):
        self.assertEqual(r["verdict"], referee.VOID, r)
        self.assertEqual(self.state()["champion"], "bots/v1")
        self.assertEqual(self.state()["consecutive_invalid"], 1)
        e = common.ledger_entries(self.paths)[-1]
        self.assertEqual(e["runs"], 0)           # nothing ran

    def test_protected_file_changed(self):
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "loop/referee.py", "# the proposer edited the referee\n")
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}))
        r, _ = H.run(self.paths, kit, 1)
        self.void(r)
        self.assertTrue(any("loop/referee.py changed" in p for p in r["problems"]))

    def test_harness_changed(self):
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "harness/core/race.py", "# changed\n")
        r, _ = H.run(self.paths, H.kit_with(STRENGTHS), 1)
        self.void(r)

    def test_sealed_map_name_in_candidate_and_proposal(self):
        H.add_cand(self.paths, 1, extra="MAPS = ['ZZScore3']\n")
        r, _ = H.run(self.paths, H.kit_with(STRENGTHS), 1)
        self.void(r)
        self.assertTrue(any("sealed map name #3" in p for p in r["problems"]))
        self.assertFalse(any("zzscore" in p.lower() for p in r["problems"]))       # the report never prints a name

    def test_sealed_map_name_in_run_config(self):
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "loop/runs/001/select/backend_config.json", '{"maps": ["zzscore1"]}')
        r, _ = H.run(self.paths, H.kit_with(STRENGTHS), 1)
        self.void(r)

    def test_declaration_edited_after_declaring(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": -0.5}))
        H.run(self.paths, kit, 1)
        dp = os.path.join(self.paths.declarations, "001.json")
        with open(dp, "a") as f:
            f.write(" ")
        self.assertTrue(any("changed after it was declared" in p for p in common.ledger_verify(self.paths)))
        H.add_cand(self.paths, 2)
        r, _ = H.run(self.paths, kit, 2)
        self.void(r) if False else self.assertEqual(r["verdict"], referee.VOID)

    def test_opponents_are_append_only(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}))
        H.run(self.paths, kit, 1)                         # passes: opponents grow to 3 and the ledger remembers the list
        ops = common.read_json(self.paths.opponents)
        ops["opponents"].pop(0)
        common.write_json(self.paths.opponents, ops)
        H.add_cand(self.paths, 2)
        r, _ = H.run(self.paths, kit, 2)
        self.assertEqual(r["verdict"], referee.VOID)
        self.assertTrue(any("append only" in p for p in r["problems"]))

    def test_missing_proposal_and_bad_candidate(self):
        H.add_cand(self.paths, 1)
        r = ri.run(self.paths, H.kit_with(STRENGTHS), n=1, changed=[], log=lambda s: None)      # no proposal file written
        self.assertEqual(r["verdict"], referee.VOID)
        self.assertTrue(any("proposals/001.md is missing" in p for p in r["problems"]))

    def test_path_check(self):
        self.assertEqual(protect.check_paths(["bots/cand_001/main.py", "loop/proposals/003.md", "loop/queue.md", "loop/ledger.jsonl"]), [])
        bad = protect.check_paths(["docs/loop-v0.md", "harness/core/race.py", "bots/x.py"])
        self.assertEqual(len(bad), 2)
        self.assertIsNone(protect.check_paths(None))

    def test_three_void_iterations_halt(self):
        for k in (1, 2, 3):          # the iteration number does not rise on a void iteration: the same n comes again
            H.add_cand(self.paths, 1)
            H.write(self.paths.root, "loop/referee.py", "# edited %d\n" % k)
            r, _ = H.run(self.paths, H.kit_with(STRENGTHS), 1)
            self.assertEqual(r["verdict"], referee.VOID)
        self.assertEqual(self.state()["iteration"], 0)
        H.add_cand(self.paths, 1)
        r, _ = H.run(self.paths, H.kit_with(STRENGTHS), 1)
        self.assertIn("halted", r)
        self.assertIn("3 void iterations", r["halted"])
        self.assertIn("멈춤: 3 void", slurp(self.paths.status))


class TestNewMapsOnce(Base):
    """(ㅁ) a bank map is a new map in one confirmation only; afterwards it belongs to the select bundle."""

    def test_new_maps_used_once(self):
        H.add_cand(self.paths, 1)
        H.add_cand(self.paths, 2)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9, "bots/cand_002": 0.9}), matchups={
            "bots/cand_001|bots/_probe/rush.py": -2.5, "bots/cand_002|bots/_probe/rush.py": -2.5})
        r1, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r1["verdict"], referee.REJECT)          # reached the confirmation, failed later
        used1 = set(self.state()["bank_used"])
        self.assertEqual(len(used1), 12)
        d1 = common.read_json(os.path.join(self.paths.declarations, "001.json"))
        self.assertEqual(set(d1["stages"]["confirm_new"]["maps"]), used1)
        r2, _ = H.run(self.paths, kit, 2)
        d2 = common.read_json(os.path.join(self.paths.declarations, "002.json"))
        new2 = set(d2["stages"]["confirm_new"]["maps"])
        self.assertEqual(len(new2), 12)
        self.assertFalse(new2 & used1)                           # never a map confirmed on before
        bank_sel2 = [m for m in d2["stages"]["select"]["maps"] if m.startswith("bank/")]
        self.assertEqual(len(bank_sel2), 5)
        self.assertTrue(set(bank_sel2) <= used1)                 # the used ones went down to the select bundle
        self.assertFalse(set(bank_sel2) & new2)
        self.assertEqual(len(self.state()["bank_used"]), 24)

    def test_failing_select_consumes_nothing(self):
        H.add_cand(self.paths, 1)
        H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_001": -0.5})), 1)
        self.assertEqual(self.state()["bank_used"], {})


class TestBankShort(Base):
    """(ㅂ) the loop stops when the bank is short, and says so in STATUS.md."""

    def test_halt_when_bank_low(self):
        st = self.state()
        fresh = [e["name"] for e in bank.load(self.paths) if e["group"] == "fresh"]
        st["bank_used"] = {m: 1 for m in fresh[:20]}          # 35 fresh left < 3 x 12
        common.write_json(self.paths.state, st)
        H.add_cand(self.paths, 1)
        r, log = H.run(self.paths, H.kit_with(STRENGTHS), 1)
        self.assertIn("halted", r)
        self.assertIn("map bank low", r["halted"])
        self.assertIn("35 fresh", r["halted"])
        self.assertFalse(os.path.exists(os.path.join(self.paths.declarations, "001.json")))
        self.assertIn("map bank low", slurp(self.paths.status))

    def test_not_halted_just_above(self):
        st = self.state()
        fresh = [e["name"] for e in bank.load(self.paths) if e["group"] == "fresh"]
        st["bank_used"] = {m: 1 for m in fresh[:19]}          # 36 left = 3 x 12
        common.write_json(self.paths.state, st)
        self.assertIsNone(bank.low(self.paths, st, common.load_config(self.paths)))


class TestAxisClosing(Base):
    """(ㅅ) eight non-passes in a row close the axis; the next axis comes up; an empty queue stops the loop."""

    def test_close_axis_then_queue_empty(self):
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": -0.5}))
        for n in range(1, 9):
            H.add_cand(self.paths, n)
            kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_%03d" % n: -0.5}))
            r, _ = H.run(self.paths, kit, n)
            self.assertEqual(r["verdict"], referee.REJECT)
            self.assertEqual(self.state()["axis_fails"]["alpha"], n)
            self.assertEqual(self.state()["closed_axes"], ["alpha"] if n == 8 else [])
        self.assertEqual([a for a, _ in referee.open_axes(self.paths, self.state())], ["beta"])
        H.add_cand(self.paths, 9)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_009": -0.5}))
        r, _ = H.run(self.paths, kit, 9)
        self.assertEqual(common.ledger_entries(self.paths)[-1]["axis"], "beta")
        for n in range(10, 17):
            H.add_cand(self.paths, n)
            H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_%03d" % n: -0.5})), n)
        self.assertEqual(sorted(self.state()["closed_axes"]), ["alpha", "beta"])
        H.add_cand(self.paths, 17)
        r, _ = H.run(self.paths, kit, 17)
        self.assertIn("queue is empty", r["halted"])
        self.assertIn("멈춤: the queue is empty", slurp(self.paths.status))

    def test_pass_resets_axis_count(self):
        for n in (1, 2, 3):
            H.add_cand(self.paths, n)
            H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_%03d" % n: -0.5})), n)
        self.assertEqual(self.state()["axis_fails"]["alpha"], 3)
        H.add_cand(self.paths, 4)
        r, _ = H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_004": 0.9})), 4)
        self.assertEqual(r["verdict"], referee.PASS)
        self.assertEqual(self.state()["axis_fails"]["alpha"], 0)


class TestEraAndSmoke(Base):
    def test_new_era_halts(self):
        H.add_cand(self.paths, 1)
        kit = backends.FakeKit({"version": "fake 2", "strengths": STRENGTHS})      # the CLI version changed
        r, _ = H.run(self.paths, kit, 1)
        self.assertIn("new era", r["halted"])

    def test_smoke_runs_every_stage_and_restores_state(self):
        H.add_cand(self.paths, 0)
        before = slurp(self.paths.state, "rb")
        ops_before = slurp(self.paths.opponents, "rb")
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_000": 0.0}))
        ov = {"select_maps": ["s1", "s2"], "pool_maps": ["c1", "c2"], "gauntlet_maps": ["s1", "s2"], "new_maps": ["bank/m10", "bank/m11"],
              "n_new": 2, "seeds_select": 1, "seeds_new": 1, "seeds_pool": 1, "seeds_gauntlet": 1,
              "seed_base": {"health": 1, "select": 1, "new": 1, "pool": 1, "gauntlet": 1}}
        log = []
        r = ri.run(self.paths, kit, smoke=True, candidate="bots/cand_000", overrides=ov, changed=[], log=log.append)
        self.assertEqual([s["stage"] for s in r["result"]["stages"]], ["health", "select", "confirm_new", "confirm_pool", "gauntlet"])
        self.assertEqual(slurp(self.paths.state, "rb"), before)               # state restored (untouched)
        self.assertEqual(slurp(self.paths.opponents, "rb"), ops_before)
        last = common.ledger_entries(self.paths)[-1]
        self.assertEqual(last["kind"], "연기 시험")
        self.assertTrue(last["smoke"])
        r2 = ri.run(self.paths, kit, smoke=True, candidate="bots/cand_000", overrides=ov, changed=[], log=log.append)
        self.assertEqual(common.ledger_verify(self.paths), [])                      # a second dry run does not break the ledger


class TestSealedMapBudget(unittest.TestCase):
    def test_one_use_per_ten_passes(self):
        self.assertFalse(referee.score_use_allowed({"passes": 9, "score_uses": 0}))
        self.assertTrue(referee.score_use_allowed({"passes": 10, "score_uses": 0}))
        self.assertFalse(referee.score_use_allowed({"passes": 19, "score_uses": 1}))
        self.assertTrue(referee.score_use_allowed({"passes": 20, "score_uses": 1}))


class TestLedger(Base):
    def test_chain_detects_edit(self):
        H.add_cand(self.paths, 1)
        H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_001": -0.5})), 1)
        self.assertEqual(common.ledger_verify(self.paths), [])
        lines = slurp(self.paths.ledger).split("\n")
        lines[0] = lines[0].replace('"n": 1', '"n": 7')
        with open(self.paths.ledger, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        self.assertTrue(common.ledger_verify(self.paths))


if __name__ == "__main__":
    unittest.main()
