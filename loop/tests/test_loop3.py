"""Tests of the two-score rules (m selects, d is a condition), the upload check and the iteration number. Fake back ends only.
From the repo root:  python3 -I -m unittest discover -s loop/tests -t ."""
import os
import subprocess
import sys
import tempfile
import unittest

from loop.tests import helpers as H
from loop.tests.test_loop import Base, STRENGTHS
from loop.tests.helpers import REPO
from loop import common, referee, release_eval, backends, run_iteration as ri
from harness.core.backend import PairResult
from harness.core.backends.command import CommandBackend
from tools import upload_lint


class ScriptBackend(CommandBackend):
    """Pair scores given by a function of (cluster, seed) -> (d, m); the candidate is always the first configuration."""

    def __init__(self, conf, fn):
        super().__init__(conf)
        self.fn = fn

    def play_pair(self, cand, base, unit, budget):
        mp, _, seed = unit.rpartition(":")
        d, m = self.fn(mp, int(seed))
        if d is None:
            return PairResult(d=None, cost={"runs": 2, "wall_s": 0.0}, flags=["run_failed"])
        return PairResult(d=d, cost={"runs": 2, "wall_s": 0.0}, m=m)


class ScriptKit(backends.FakeKit):
    def __init__(self, fn):
        super().__init__({"version": "fake 1"})
        self.fn = fn

    def score_backend(self, maps, seed_lo, seed_hi):
        conf = {"run": "true", "result": {"kind": "json", "path": ["w"], "table": {"a": "a"}}, "maps": list(maps),
                "maps_by_phase": {"score": list(maps)},
                "seed_ranges": {"select": [10 ** 6, 10 ** 6], "confirm": [10 ** 6 + 1, 10 ** 6 + 1], "score": [seed_lo, seed_hi]}}
        return ScriptBackend(conf, self.fn)


def wobble(mp, seed, k=0.01):
    """A deterministic spread that depends on the map and the seed, mean 0 over the maps."""
    return ((hash_str(mp) % 5) - 2) * k


def hash_str(s):
    return sum(ord(c) * (i + 1) for i, c in enumerate(s))


class TestTwoScoreRules(Base):
    def decl(self, n=1):
        H.add_cand(self.paths, n)
        cfg = common.load_config(self.paths)
        return cfg, referee.build_declaration(self.paths, cfg, self.state(), self.ops(), n, "bots/cand_%03d" % n, "alpha")

    def stage(self, fn, name):
        cfg, d = self.decl()
        out = os.path.join(self.paths.runs, "x_" + name)
        s, _ = getattr(referee, "stage_" + name)(ScriptKit(fn), d, cfg, out, 1)
        return s

    # ---- select: m's cluster mean > 0
    def test_select_passes_on_m_when_d_is_flat(self):
        s = self.stage(lambda mp, sd: (0.0, 0.05 + wobble(mp, sd)), "select")
        self.assertEqual(s["verdict"], "pass")
        self.assertEqual(s["metric"], "m")
        self.assertAlmostEqual(s["d_mean"], 0.0)
        self.assertGreater(s["m_mean"], 0)
        self.assertEqual(s["mean"], s["m_mean"])
        self.assertIsNotNone(s["min_detectable"])           # m basis
        self.assertAlmostEqual(s["min_detectable"], referee.MDE_FACTOR * s["m_se"])

    def test_select_rejects_on_m_even_when_d_is_positive(self):
        s = self.stage(lambda mp, sd: (0.5, -0.02 + wobble(mp, sd)), "select")
        self.assertEqual(s["verdict"], "reject")
        s = self.stage(lambda mp, sd: (0.5, 0.0), "select")          # m exactly 0 is not above 0
        self.assertEqual(s["verdict"], "reject")

    def test_select_undecidable_without_m(self):
        s = self.stage(lambda mp, sd: (0.5, None), "select")
        self.assertEqual(s["verdict"], "undecidable")

    # ---- new maps: m > 2 SE and d >= 0
    def test_new_maps_pass_needs_m_over_2se_and_d_not_negative(self):
        s = self.stage(lambda mp, sd: (0.0, 0.1 + wobble(mp, sd)), "confirm_new")
        self.assertEqual(s["verdict"], "pass", s["why"])
        s = self.stage(lambda mp, sd: (-0.2, 0.1 + wobble(mp, sd)), "confirm_new")      # d below 0: reject although m is clear
        self.assertEqual(s["verdict"], "reject")
        self.assertIn("d", s["why"])
        self.assertIn("< 0", s["why"])
        s = self.stage(lambda mp, sd: (0.3, 0.0 + wobble(mp, sd, 0.05)), "confirm_new")  # m mean ~0 with a spread: not over 2 SE
        self.assertEqual(s["verdict"], "reject")
        s = self.stage(lambda mp, sd: (0.3, 0.1 + wobble(mp, sd, 0.2)), "confirm_new")   # m positive but SE large
        self.assertEqual(s["verdict"], "reject")

    def test_new_maps_d_exactly_zero_is_enough(self):
        s = self.stage(lambda mp, sd: (0.0, 0.1 + wobble(mp, sd)), "confirm_new")
        self.assertEqual((s["verdict"], s["d_mean"]), ("pass", 0.0))

    def test_new_maps_undecidable_without_m(self):
        s = self.stage(lambda mp, sd: (0.3, None), "confirm_new")
        self.assertEqual(s["verdict"], "undecidable")

    # ---- pool: d >= 0, m written
    def test_pool_uses_d_and_writes_m(self):
        s = self.stage(lambda mp, sd: (-0.1, 0.3), "confirm_pool")
        self.assertEqual(s["verdict"], "reject")
        self.assertEqual(s["metric"], "d")
        self.assertAlmostEqual(s["m_mean"], 0.3)
        self.assertIn("m 0.3", s["why"])
        s = self.stage(lambda mp, sd: (0.0, -0.3), "confirm_pool")          # m negative does not reject here
        self.assertEqual(s["verdict"], "pass")
        self.assertAlmostEqual(s["m_mean"], -0.3)
        self.assertIsNotNone(s["min_detectable"])

    # ---- the whole iteration and the ledger carry both scores
    def test_ledger_and_report_carry_both_scores(self):
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9}))
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.PASS)
        e = common.ledger_entries(self.paths)[-1]
        for s in e["stages"]:
            if s["stage"] in ("select", "confirm_new", "confirm_pool"):
                for k in ("d_mean", "d_se", "m_mean", "m_se", "min_detectable", "min_detectable_d", "metric"):
                    self.assertIn(k, s)
        with open(os.path.join(self.paths.reports, "latest.md"), encoding="utf-8") as f:
            self.assertIn("| 맵 | d | m |", f.read())

    def test_d_negative_with_large_m_is_rejected_in_a_full_iteration(self):
        # a model in which the candidate gets a better margin but loses the games on the new maps: strength below 0 gives d < 0,
        # an m_scale of -1 turns that into m > 0 (a deliberately inconsistent model, only to see the d condition act)
        H.add_cand(self.paths, 1)
        kit = H.kit_with(dict(STRENGTHS, **{"bots/cand_001": -0.4}), m_scale=-1.0, m_sd=0.02)
        r, _ = H.run(self.paths, kit, 1)
        self.assertEqual(r["verdict"], referee.REJECT)
        self.assertEqual(r["result"]["stage_of_verdict"], "confirm_new")
        self.assertEqual(self.state()["champion"], "bots/v1")


# ---------------------------------------------------------------------------------------------- upload check

BASE_MAIN = "class Player:\n    def run(self, ct):\n        pass\n"


class TestUploadLint(unittest.TestCase):
    def folder(self, files):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        for name, data in files.items():
            p = os.path.join(td.name, name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(data if isinstance(data, bytes) else data.encode())
        return td.name

    def lint(self, files):
        return upload_lint.lint(self.folder(files))

    def bad(self, files, needle):
        probs = self.lint(files)
        self.assertTrue(any(needle in p for p in probs), (needle, probs))

    def test_valid_bot_passes(self):
        self.assertEqual(self.lint({"main.py": "import re\nX = re.compile('a')\n" + BASE_MAIN, "util.py": "def f():\n    return 1\n"}), [])

    def test_player_must_be_a_literal_top_level_class(self):
        self.bad({"main.py": "def make():\n    class P:\n        pass\n    return P\nPlayer = make()\n"}, "class Player")
        self.bad({"main.py": "class _B:\n    pass\nPlayer = _B\n"}, "class Player")
        self.bad({"main.py": "def f():\n    class Player:\n        pass\n"}, "class Player")
        self.bad({"main.py": "if True:\n    class Player:\n        pass\n"}, "class Player")
        self.assertEqual(self.lint({"main.py": "class _B:\n    pass\n\n\nclass Player(_B):\n    pass\n"}), [])

    def test_main_py_missing_or_nested(self):
        self.bad({"bot.py": BASE_MAIN}, "main.py is missing")
        self.bad({"sub/main.py": BASE_MAIN}, "main.py is missing")

    def test_forbidden_names_and_imports(self):
        for src, needle in (("exec('1')", "exec"), ("x = eval('1')", "eval"), ("compile('1', 'f', 'exec')", "compile"),
                            ("__import__('os')", "__import__"), ("import importlib", "importlib"),
                            ("import importlib.util", "importlib"), ("from importlib import import_module", "importlib"),
                            ("import marshal", "marshal"), ("import builtins", "builtins"), ("from builtins import print", "builtins"),
                            ("import types\nc = types.CodeType", "CodeType"), ("from types import CodeType", "CodeType"),
                            ("from types import *", "CodeType"), ("f = getattr(x, 'exec')", "exec"),
                            ("y = obj.compile('a')", ".compile"), ("g = __builtins__", "__builtins__")):
            self.bad({"main.py": BASE_MAIN, "other.py": src + "\n"}, needle)        # any .py file of the folder counts
            self.bad({"main.py": src + "\n" + BASE_MAIN}, needle)

    def test_re_compile_is_fine(self):
        self.assertEqual(self.lint({"main.py": "import re\nr = re.compile('x')\n" + BASE_MAIN}), [])
        self.assertEqual(self.lint({"main.py": "import re as rx\nr = rx.compile('x')\n" + BASE_MAIN}), [])
        self.assertEqual(self.lint({"main.py": "from re import compile\nr = compile('x')\n" + BASE_MAIN}), [])
        self.assertEqual(self.lint({"main.py": "import types\nT = types.SimpleNamespace\n" + BASE_MAIN}), [])

    def test_native_extensions(self):
        for ext in (".so", ".pyd", ".dylib", ".dll", ".SO"):
            self.bad({"main.py": BASE_MAIN, "x" + ext: b"\x00"}, "native extension")
        self.bad({"main.py": BASE_MAIN, "__pycache__/x.cpython-313-x86_64-linux-gnu.so": b"\x00"}, "native extension")

    def test_limits(self):
        files = {"main.py": BASE_MAIN}
        files.update({"f%03d.txt" % i: "x" for i in range(499)})            # 500 files: allowed
        self.assertEqual(self.lint(files), [])
        files["f499.txt"] = "x"                                             # 501
        self.bad(files, "501 files")
        self.bad({"main.py": BASE_MAIN, "big.bin": os.urandom(5_100_000)}, "zipped")
        self.bad({"main.py": BASE_MAIN, "huge.bin": bytes(51_000_000)}, "uncompressed")
        self.assertEqual(self.lint({"main.py": BASE_MAIN, "ok.bin": bytes(40_000_000)}), [])      # compresses far below 5 MB

    def test_pycache_is_not_counted_and_not_scanned(self):
        files = {"main.py": BASE_MAIN, "__pycache__/main.cpython-313.pyc": os.urandom(6_000_000)}
        self.assertEqual(self.lint(files), [])

    def test_syntax_error_and_symlink(self):
        self.bad({"main.py": "class Player(:\n"}, "syntax error")
        d = self.folder({"main.py": BASE_MAIN})
        os.symlink("/etc/passwd", os.path.join(d, "link"))
        self.assertTrue(any("symbolic link" in p for p in upload_lint.lint(d)))

    def test_single_file_is_a_virtual_folder(self):
        d = self.folder({"entry.py": BASE_MAIN, "off.py": "Player = object\n"})
        self.assertEqual(upload_lint.lint(os.path.join(d, "entry.py")), [])
        self.assertTrue(upload_lint.lint(os.path.join(d, "off.py")))
        self.assertTrue(upload_lint.lint(os.path.join(d, "missing.py")))

    def test_command_line_status(self):
        d = self.folder({"main.py": BASE_MAIN})
        tool = os.path.join(REPO, "tools", "upload_lint.py")
        r = subprocess.run([sys.executable, "-I", tool, d], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip().splitlines()[-1].startswith("upload_lint: 0 problem")), (0, True))
        d2 = self.folder({"main.py": "Player = 1\n"})
        r = subprocess.run([sys.executable, "-I", tool, d2], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(subprocess.run([sys.executable, "-I", tool], capture_output=True, text=True).returncode, 2)

    def test_the_real_bots(self):
        for ok in ("bots/v1", "bots/submit_v1", "bots/starter"):
            self.assertEqual(upload_lint.lint(os.path.join(REPO, ok)), [], ok)
        for f in ("c_report.py", "c_log.py"):             # development entries of v1 have the same shape as main.py
            with open(os.path.join(REPO, "bots", "v1", f), encoding="utf-8") as fh:
                self.assertEqual(upload_lint._scan_source(f, fh.read()), [])
            with open(os.path.join(REPO, "bots", "v1", f), encoding="utf-8") as fh:
                self.assertTrue(upload_lint._has_player(fh.read()), f)


class TestUploadLintInTheLoop(Base):
    def test_candidate_without_player_class_is_rejected_in_health_with_no_game(self):
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "bots/cand_001/main.py", "from botcore import make_player\nPlayer = make_player(1)\n")
        r, _ = H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9})), 1)
        self.assertEqual(r["verdict"], referee.REJECT)
        self.assertEqual(r["result"]["stage_of_verdict"], "health")
        s = r["result"]["stages"][0]
        self.assertIn("upload check failed", s["why"])
        self.assertEqual((s["games"], s["runs"], len(r["result"]["stages"])), (0, 0, 1))
        self.assertEqual(self.state()["iteration"], 1)            # a reject is a verdict: the number rises

    def test_candidate_that_is_one_file_is_checked_as_main_py(self):
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "bots/cand_001/main_off.py", "Player = object\n")
        r, _ = H.run(self.paths, H.kit_with(STRENGTHS), 1, candidate="bots/cand_001/main_off.py")
        self.assertEqual(r["result"]["stage_of_verdict"], "health")

    def test_release_refuses_a_champion_that_fails_the_upload_check(self):
        H.write(self.paths.root, "bots/v1/main.py", "Player = 1\n")
        log = []
        r = release_eval.run(self.paths, H.kit_with(dict(STRENGTHS)), changed=[], log=log.append)
        self.assertIn("refused", r)
        self.assertIn("upload check", r["refused"][0])
        self.assertEqual(self.state()["score_uses"], 0)
        self.assertFalse(os.path.exists(self.paths.releases))

    def test_release_table_has_the_margin_column(self):
        r = release_eval.run(self.paths, H.kit_with(dict(STRENGTHS)), changed=[], log=lambda s: None)
        self.assertIn("m_mean", r["per_opponent"][0])
        with open(os.path.join(self.paths.releases, "001", "table.md"), encoding="utf-8") as f:
            self.assertIn("평균 m", f.read())


# ---------------------------------------------------------------------------------------------- iteration number

class TestIterationNumber(Base):
    def restore_referee(self):
        H.write(self.paths.root, "loop/referee.py", "# stand-in for loop/referee.py\n")

    def test_number_rises_on_pass_reject_undecidable_not_on_void(self):
        # void: a protected file changed
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "loop/referee.py", "# edited\n")
        r, _ = H.run(self.paths, H.kit_with(STRENGTHS), 1)
        self.assertEqual(r["verdict"], referee.VOID)
        self.assertEqual(self.state()["iteration"], 0)
        self.assertEqual(r["id"], "001")
        # the same number again: declaration 001-2, nothing overwritten, the ledger chain holds
        self.restore_referee()
        r, _ = H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_001": -0.5})), 1)
        self.assertEqual(r["verdict"], referee.REJECT)
        self.assertEqual(r["id"], "001-2")
        self.assertEqual(self.state()["iteration"], 1)
        self.assertTrue(os.path.exists(os.path.join(self.paths.declarations, "001.json")))
        self.assertTrue(os.path.exists(os.path.join(self.paths.declarations, "001-2.json")))
        self.assertEqual(common.ledger_verify(self.paths), [])
        # undecidable raises it
        H.add_cand(self.paths, 2)
        cfg = common.load_config(self.paths)
        d = referee.build_declaration(self.paths, cfg, self.state(), self.ops(), 2, "bots/cand_002", "alpha")
        fails = ["%s:%d" % (m, s) for m in d["stages"]["select"]["maps"] for s in range(d["stages"]["select"]["seeds"][0], d["stages"]["select"]["seeds"][1] + 1)]
        r, _ = H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_002": 0.9}), fail_units=fails), 2)
        self.assertEqual(r["verdict"], referee.UNDEC)
        self.assertEqual(self.state()["iteration"], 2)
        # pass raises it
        H.add_cand(self.paths, 3)
        r, _ = H.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_003": 0.9})), 3)
        self.assertEqual(r["verdict"], referee.PASS)
        self.assertEqual(self.state()["iteration"], 3)

    def test_a_number_that_skips_ahead_is_refused(self):
        H.add_cand(self.paths, 2)
        with self.assertRaises(SystemExit):
            H.run(self.paths, H.kit_with(STRENGTHS), 2)

    def test_void_offswitch_does_not_raise_the_number(self):
        H.add_cand(self.paths, 1)
        H.write(self.paths.root, "bots/cand_001_off/main.py", "class Player:\n    pass\n")
        H.write(self.paths.root, "loop/proposals/001.md", "# p\noff_candidate: bots/cand_001_off\n")
        r = ri.run(self.paths, H.kit_with(dict(STRENGTHS, **{"bots/cand_001": 0.9})), n=1, changed=[], log=lambda s: None)
        self.assertEqual(r["verdict"], referee.VOID)
        self.assertEqual(self.state()["iteration"], 0)
        self.assertEqual(self.state()["consecutive_invalid"], 1)


if __name__ == "__main__":
    unittest.main()
