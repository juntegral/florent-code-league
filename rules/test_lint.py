"""Unit tests for rules/lint_citations.py. Run: python3 -I -B -m unittest rules/test_lint.py (from the repo root),
or python3 -I -B rules/test_lint.py."""
import importlib.util
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("lint_citations", os.path.join(HERE, "lint_citations.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

# a 10-line rulebook; line 4 is blank
BOOK = ["l1 map size", "l2 spawn", "l3 tiebreak", "", "l5 store", "l6", "l7", "l8", "l9", "l10"]


def entry(rid, doc, ds="stated", eng="unprobed", es="unprobed", el="S_MAP"):
    return {"id": rid, "element": el, "statement": "s", "doc": ["docs/florent-docs.md:%d" % n for n in doc],
            "doc_status": ds, "engine": eng, "engine_status": es, "decision": "M", "notes": ""}


REG = [entry("R-MAP-01", [1, 2], ds="contradicts_engine"), entry("R-TIE-01", [3]), entry("R-SPN-01", [2])]


def run(text, reg=REG):
    return L.lint_text("t.md", text, BOOK, reg)


class CiteParsing(unittest.TestCase):
    def test_forms(self):
        c = L.parse_cites("see doc:3, `doc:5-7`, docs/florent-docs.md:9 and doc:1,3")
        self.assertEqual([x[1] for x in c], [[3], [5, 6, 7], [9], [1, 3]])
        self.assertEqual([x[2] for x in c], [True, False, True, False])

    def test_not_a_citation(self):
        self.assertEqual(L.parse_cites("design-doc:3 and mydoc:4 and doc: 5"), [])


class CheckA(unittest.TestCase):
    def test_past_end(self):
        e, _ = run("rule `doc:11`")
        self.assertTrue(any("(a)" in x and "doc:11" in x for x in e))

    def test_range_past_end(self):
        e, _ = run("rule docs/florent-docs.md:9-12")
        self.assertEqual(sum("(a)" in x for x in e), 2)  # 11 and 12

    def test_blank_single(self):
        e, _ = run("rule doc:4")
        self.assertTrue(any("blank" in x for x in e))

    def test_blank_inside_range_ok(self):
        e, _ = run("rule doc:3-5 (R-TIE-01)")
        self.assertEqual([x for x in e if "(a)" in x], [])

    def test_good(self):
        e, _ = run("tiebreak doc:3")
        self.assertEqual(e, [])


class CheckB(unittest.TestCase):
    def test_contradicted_line(self):
        e, _ = run("maps up to 30 (doc:1)")
        self.assertTrue(any("(b)" in x and "R-MAP-01" in x for x in e))

    def test_acknowledged_by_register_id(self):
        e, _ = run("maps up to 30 per doc:1, but see R-MAP-01")
        self.assertEqual(e, [])

    def test_other_id_listing_the_line_also_acknowledges(self):
        e, _ = run("spawn ring doc:2 (R-SPN-01)")
        self.assertEqual(e, [])

    def test_unrelated_id_does_not_acknowledge(self):
        e, _ = run("spawn ring doc:2 (R-TIE-01)")
        self.assertEqual(sum("(b)" in x for x in e), 1)

    def test_range_covering_contradicted_line(self):
        e, _ = run("doc:1-3")
        self.assertEqual(sum("(b)" in x for x in e), 2)  # lines 1 and 2


class CheckC(unittest.TestCase):
    def test_number_without_evidence(self):
        _, r = run("A sentinel costs 30 Ti and has range r2 32.")
        self.assertEqual(len(r), 1)

    def test_korean_rule(self):
        _, r = run("가시는 피해 12를 준다.")
        self.assertEqual(len(r), 1)

    def test_evidence_kinds(self):
        for tail in ("doc:3", "R-TIE-01", "experiments/x/out.txt:4", "미확인", "가설"):
            _, r = run("Gunner damage 7 per shot " + tail)
            self.assertEqual(r, [], tail)

    def test_no_number_or_no_rule_word(self):
        self.assertEqual(run("Gunners damage buildings.")[1], [])
        self.assertEqual(run("We played 30 games on inari.")[1], [])
        self.assertEqual(run("v2 uses g3 results.")[1], [])

    def test_code_block_and_heading_skipped(self):
        txt = "# cost 30 Ti\n```\nCOST = 30  # Ti cost\n```\n"
        self.assertEqual(run(txt)[1], [])

    def test_c_never_errors(self):
        e, r = run("cost 30 Ti")
        self.assertEqual(e, [])
        self.assertEqual(len(r), 1)


class CheckRegister(unittest.TestCase):
    PROBES = [{"id": "P01", "covers": ["R-TIE-01"]}]

    def test_ok(self):
        reg = [entry("R-TIE-01", [3], eng="P01", es="confirmed")]
        self.assertEqual(L.check_register(reg, BOOK, self.PROBES), [])

    def test_bad_values(self):
        bad = entry("R-X-1", [3])
        bad.update(element="FOO", doc_status="maybe", engine_status="yes", decision="Z")
        errs = L.check_register([bad], BOOK, [])
        for k in ("element", "doc_status", "engine_status", "decision"):
            self.assertTrue(any(k in x for x in errs), k)

    def test_silent_needs_empty_doc(self):
        errs = L.check_register([entry("R-A-01", [3], ds="silent")], BOOK, [])
        self.assertTrue(any("silent" in x for x in errs))

    def test_blank_or_missing_doc_line(self):
        errs = L.check_register([entry("R-A-01", [4]), entry("R-A-02", [40])], BOOK, [])
        self.assertEqual(len([x for x in errs if "missing or blank" in x]), 2)

    def test_probe_links(self):
        errs = L.check_register([entry("R-A-01", [3], eng="P09", es="confirmed"), entry("R-A-02", [3], eng="P01", es="confirmed")],
                                BOOK, self.PROBES)
        self.assertTrue(any("P09" in x for x in errs))
        self.assertTrue(any("R-A-02" in x and "covers" in x for x in errs))
        self.assertTrue(any("unknown register id R-TIE-01" in x for x in errs))

    def test_duplicate(self):
        errs = L.check_register([entry("R-A-01", [3]), entry("R-A-01", [3])], BOOK, [])
        self.assertTrue(any("duplicate" in x for x in errs))


class RealFiles(unittest.TestCase):
    """The checked-in register must pass its own check."""

    def test_register(self):
        with open(L.PROBES) as f:
            probes = json.load(f)
        self.assertEqual(L.check_register(L.load_register(), L.rulebook_lines(), probes), [])


if __name__ == "__main__":
    unittest.main()
