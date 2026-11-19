"""Check rule citations in design documents against the rulebook and the rule register.

Usage: python3 -I -B rules/lint_citations.py [FILE ...]
Checks docs/strategy-v2.md, docs/design-v0.md, docs/operations-v1.md and every FILE given.

  (a) every `doc:N`, `doc:N-M` and `docs/florent-docs.md:N` points at an existing line of docs/florent-docs.md
      (a single-line citation of a blank line also counts as broken).                          -> error
  (b) a citation of a rulebook line that rules/register.jsonl marks `contradicts_engine`, unless the same line also
      names a register id (`R-XXX-NN`) that lists that rulebook line (the author has seen the register entry). -> error
  (c) a line that states a game rule with a number (cost, range, HP, radius, damage, a per-round rate, ...) and carries no
      `doc:N`, register id, `experiments/` path, `미확인` or `가설`. Fenced code blocks and headings are skipped.
      Heuristic: report only.
  (r) the register itself: unique ids, allowed values, known element, existing doc lines, engine probe ids that exist
      in rules/probes/probes.json and list the entry, and probe `covers` ids that exist in the register.  -> error

Exit 1 if (a), (b) or (r) found anything, else 0. (c) never changes the exit code."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RULEBOOK = os.path.join(ROOT, "docs", "florent-docs.md")
REGISTER = os.path.join(HERE, "register.jsonl")
PROBES = os.path.join(HERE, "probes", "probes.json")
DEFAULT = ["docs/strategy-v2.md", "docs/design-v0.md", "docs/operations-v1.md"]

ELEMENTS = {
    "CORE", "BOT", "GUN", "SEN", "LAU", "SPK", "CNV", "SPL", "HAR", "BAR", "MIN",
    "T_EMPTY", "T_WALL", "T_ORE_TI", "T_ORE_V", "T_VOID",
    "R_TI", "R_VOLT", "R_AMMO", "R_STACK",
    "A_MOVE", "A_BUILD", "A_ATTACK", "A_HEAL", "A_DESTROY", "A_SELFD", "A_SPAWN", "A_CONVERT", "A_FIRE", "A_ROTATE", "A_LAUNCH",
    "S_SCALE", "S_ACD", "S_MCD", "S_VISION", "S_STORE", "S_ORDER", "S_CAP", "S_CPU", "S_EXC", "S_WINCORE", "S_TIEBREAK", "S_PASSIVE", "S_MAP",
}  # docs/rules-audit.md 4-1 (the 44 elements), identifiers as in experiments/2026-11-19-rules-audit/pairs.py
DOC_STATUS = {"stated", "silent", "ambiguous", "contradicts_engine"}
ENGINE_STATUS = {"confirmed", "refuted", "partly", "unprobed"}
DECISION = {"H", "M", "L"}

# `doc:12`, `doc:12-15`, `doc:12,14`, `docs/florent-docs.md:12`, `docs/florent-docs.md:12-15`
CITE = re.compile(r"(?:(?<![\w/.-])doc|docs/florent-docs\.md):(\d+(?:[-–]\d+)?(?:,\d+(?:[-–]\d+)?)*)")
REG_ID = re.compile(r"\bR-[A-Z]+-\d+\b")
EVIDENCE = re.compile(r"(?:(?<![\w/.-])doc|docs/florent-docs\.md):\d|\bR-[A-Z]+-\d+\b|experiments/|\b(?:env|anat|op)[:/]|\b[\w.-]+\.(?:txt|json|jsonl|py|md):\d|미확인|가설|관측|추론")
NUMBER = re.compile(r"(?<![A-Za-z_\d.])\d+(?:\.\d+)?")
RULE_WORD = re.compile(
    r"\b(?:cost|costs|Ti|HP|hp|range|radius|r²|r2|d²|d2|damage|dmg|ammo|reload|cooldown|cap|scale)\b"
    r"|\bper round\b|\bevery \d+ rounds?\b|\d+ ?rounds? (?:of )?(?:reload|cooldown)"
    r"|비용|사거리|반경|체력|피해|탄약|재장전|쿨다운|상한|배율|라운드당|라운드마다")


def rulebook_lines(path=RULEBOOK):
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n")


def load_register(path=REGISTER):
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, ln in enumerate(f, 1):
            if ln.strip():
                rows.append(json.loads(ln))
    return rows


def parse_cites(line):
    """[(text, [line numbers], is_single)] for every rulebook citation in a line."""
    out = []
    for m in CITE.finditer(line):
        nums = []
        single = True
        for part in m.group(1).split(","):
            a, _, b = part.replace("–", "-").partition("-")
            if b:
                single = False
                nums.extend(range(int(a), int(b) + 1))
            else:
                nums.append(int(a))
        if len(nums) > 1:
            single = False
        out.append((m.group(0), nums, single))
    return out


def contradicted_lines(register):
    """{rulebook line: [register ids]} for entries marked contradicts_engine."""
    out = {}
    for r in register:
        if r.get("doc_status") == "contradicts_engine":
            for ref in r.get("doc", []):
                n = int(ref.rsplit(":", 1)[1])
                out.setdefault(n, []).append(r["id"])
    return out


def lines_by_id(register):
    return {r["id"]: {int(x.rsplit(":", 1)[1]) for x in r.get("doc", [])} for r in register}


def lint_text(name, text, book, register):
    """Return (errors, reports) for one file's text. Each item is 'name:line: message'."""
    errors, reports = [], []
    bad_lines = contradicted_lines(register)
    by_id = lines_by_id(register)
    in_code = False
    for i, ln in enumerate(text.split("\n"), 1):
        if ln.lstrip().startswith("```"):
            in_code = not in_code
            continue
        cites = parse_cites(ln)
        named = set(REG_ID.findall(ln))
        for txt, nums, single in cites:
            for n in nums:
                if n < 1 or n > len(book):
                    errors.append("%s:%d: (a) %s points past the rulebook (%d lines)" % (name, i, txt, len(book)))
                elif single and not book[n - 1].strip():
                    errors.append("%s:%d: (a) %s points at a blank line" % (name, i, txt))
            for n in sorted(set(nums)):
                if n in bad_lines:
                    ack = any(n in by_id.get(rid, ()) for rid in named)
                    if not ack:
                        errors.append("%s:%d: (b) %s cites doc:%d, which the register marks contradicts_engine (%s); cite the register id"
                                      % (name, i, txt, n, ", ".join(bad_lines[n])))
        if in_code or ln.lstrip().startswith("#"):
            continue
        if NUMBER.search(ln) and RULE_WORD.search(ln) and not EVIDENCE.search(ln):
            s = ln.strip()
            reports.append("%s:%d: (c) %s" % (name, i, s[:140] + ("..." if len(s) > 140 else "")))
    return errors, reports


def check_register(register, book, probes):
    errs = []
    seen = set()
    covers = {p["id"]: set(p.get("covers", [])) for p in probes}
    ids = {r.get("id") for r in register}
    for r in register:
        rid = r.get("id", "?")
        if rid in seen:
            errs.append("register %s: duplicate id" % rid)
        seen.add(rid)
        if not re.fullmatch(r"R-[A-Z]+-\d+", rid):
            errs.append("register %s: id must look like R-XXX-NN" % rid)
        for k in ("id", "element", "statement", "doc", "doc_status", "engine", "engine_status", "decision", "notes"):
            if k not in r:
                errs.append("register %s: missing field %s" % (rid, k))
        if r.get("element") not in ELEMENTS:
            errs.append("register %s: element %r is not one of the 44" % (rid, r.get("element")))
        if r.get("doc_status") not in DOC_STATUS:
            errs.append("register %s: doc_status %r" % (rid, r.get("doc_status")))
        if r.get("engine_status") not in ENGINE_STATUS:
            errs.append("register %s: engine_status %r" % (rid, r.get("engine_status")))
        if r.get("decision") not in DECISION:
            errs.append("register %s: decision %r" % (rid, r.get("decision")))
        doc = r.get("doc", [])
        if (r.get("doc_status") == "silent") != (doc == []):
            errs.append("register %s: doc must be empty exactly when doc_status is silent" % rid)
        for ref in doc:
            m = re.fullmatch(r"docs/florent-docs\.md:(\d+)", ref)
            if not m:
                errs.append("register %s: doc entry %r is not docs/florent-docs.md:N" % (rid, ref))
            elif not (1 <= int(m.group(1)) <= len(book)) or not book[int(m.group(1)) - 1].strip():
                errs.append("register %s: %s is missing or blank" % (rid, ref))
        eng, es = r.get("engine"), r.get("engine_status")
        if (eng == "unprobed") != (es == "unprobed"):
            errs.append("register %s: engine and engine_status must both be 'unprobed' or neither" % rid)
        if eng != "unprobed":
            if eng not in covers:
                errs.append("register %s: probe %r not in rules/probes/probes.json" % (rid, eng))
            elif rid not in covers[eng]:
                errs.append("register %s: probe %s does not list it in covers" % (rid, eng))
    for pid, cs in covers.items():
        for c in sorted(cs - ids):
            errs.append("probes.json %s: covers unknown register id %s" % (pid, c))
    return errs


def main(argv):
    book = rulebook_lines()
    register = load_register()
    with open(PROBES, encoding="utf-8") as f:
        probes = json.load(f)
    errors = check_register(register, book, probes)
    reports = []
    files = DEFAULT + [a for a in argv if a not in DEFAULT]
    for fn in files:
        path = fn if os.path.isabs(fn) else os.path.join(ROOT, fn)
        if not os.path.exists(path):
            errors.append("%s: file not found" % fn)
            continue
        with open(path, encoding="utf-8") as f:
            e, r = lint_text(fn, f.read(), book, register)
        errors += e
        reports += r
    for x in errors:
        print("ERROR " + x)
    for x in reports:
        print("REPORT " + x)
    by = {}
    for x in errors + reports:
        k = re.search(r": \((\w)\) ", x)
        by[k.group(1) if k else "r"] = by.get(k.group(1) if k else "r", 0) + 1
    print("register entries: %d  files: %d  (a) %d  (b) %d  (r) %d  errors  |  (c) %d reports"
          % (len(register), len(files), by.get("a", 0), by.get("b", 0), by.get("r", 0), by.get("c", 0)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
