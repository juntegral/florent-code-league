#!/usr/bin/env python3
"""Stage trees of the hypothesis build (experiments/2026-11-25-hyp-build): the working tree's bots/v15 holds the switches
built so far; each item is committed on its own, so the tree of item k is the working tree with the later items taken
out again (exact reverse edits, below). Writes DEST/bots/v15 and checks that every file outside the listed ones equals
the working tree.
  python3 -I stage.py DEST ITEM     ITEM: b1 (C1 + B1), a4 (+ A4), a2 (+ A2), e3 (+ E3 = the working tree)"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BASE = "fb56418"     # the D3 commit: files an item did not touch keep this content when the item is taken out

DROP = {   # item -> files taken back to BASE when the item is taken out, files removed, and reverse edits (new, old)
    "e3": {"base": ["dec_strike.py"], "rm": ["main_ship3d_fold.py"], "edits": {
        "dec_claim.py": [("    if c.cp.volt_first and not dec_strike.folded(c):    # strike.depart = fold (E3 + A3): "
                          "titanium first while folded", "    if c.cp.volt_first:")],
        "params.py": [('    ("strike", "fold"): (206, 80, 77),\n', ""),
                      ("상태: default\n#   (threshold; any other method is a switch until judged).\n", "상태: default (the only\n"
                       "#   built method; any other is a switch until judged).\n"),
                      ("#   fold (hypotheses 2026-11-25 E3 + A3, a switch until judged: entries.FOLD, main_ship3d_fold.py): the"
                       " threshold, and\n#   the core neither leaves nor sorts Voltium first while my measured titanium inflow"
                       " (the entrances, gate.ahead's\n#   measure) is at most HARV_OUT per enemy harvester known (>= 1 known)."
                       " 왜: the longer clock should not race (I7 H6,\n#   H5; I5 H1, 1단계 가설); the measure is ours, no"
                       " other team's number. 출처: docs/hypotheses-2026-11-25.md E3, A3\n#   (top-6 table rank 6); R-HAR-02.\n",
                       "")],
        "entries.py": [('FOLD = {"strike.depart": "fold"}                 # E3+A3: fold the strike preparation while our '
                        'economy test fails\n', "")]}},
    "a2": {"base": ["nav.py"], "rm": ["main_ship3d_risk.py"], "edits": {
        "dec_claim.py": "A2",
        "params.py": [('("chain", ("avoid", "duel_pay", "ring", "path")),', '("chain", ("avoid", "duel_pay", "ring")),'),
                      ('    ("chain.plan", "risk"): (201, 120, 77),\n', ""), ("PARAM_BLOCK", "chain.path")],
        "entries.py": [('RISK = {"chain.path": "risk"}                    # A2: the chain path pays for spike reach '
                        '(dec_claim, nav.chain_risk)\n', "")]}},
    "a4": {"base": ["defend.py"], "rm": ["main_ship3d_sentinel.py"], "edits": {
        "params.py": [('"turret_line_cost", "sentinel_first")),', '"turret_line_cost")),'),
                      ('    ("turret.answer", "offline"): (209, 40, 77),\n', ""), ("GROUP_BLOCK", "defend")],
        "entries.py": [('SENTINEL = {"defense.sentinel_first": True}      # A4+C5: the core\'s sentinel first, answered '
                        'off its line (defend)\n', "")]}},
}
ORDER = ["b1", "a4", "a2", "e3"]


def git_show(path):
    return subprocess.run(["git", "show", "%s:%s" % (BASE, path)], cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout


def drop_param_block(s, key):
    """Remove the comment block and the _p line of params key `key` (the lines from the end of the previous entry)."""
    lines = s.split("\n")
    i = next(k for k, ln in enumerate(lines) if ln.startswith('_p("%s",' % key))
    j = i
    while j > 0 and lines[j - 1].startswith("#") and not lines[j - 1].startswith("# ====="):
        j -= 1
    return "\n".join(lines[:j] + lines[i + 1:])


def drop_group_block(s, group):
    """Remove a whole _g(group) section: its banner (3 lines), the _g line and its entries up to the next banner."""
    lines = s.split("\n")
    g = lines.index('_g("%s")' % group)
    start = g - 4             # blank line, banner, title lines, banner
    while not lines[start].startswith("# ====="):
        start += 1
    start -= 1
    end = g + 1
    while not lines[end].startswith("# ====="):
        end += 1
    end -= 1                  # keep the blank line before the next banner
    return "\n".join(lines[:start] + lines[end:])


def undo_a2_claim(s):
    reps = [
        ("PATHS = {}                    # chain path method name (chain.path) -> function(b, ct, t, sources, goals, lim)\n",
         ""),
        ('\n\ndef path_method(name):\n    def reg(f):\n        PATHS[name] = f\n        return f\n    return reg\n', "\n"),
        ('                 "ring", "path")', '                 "ring")'),
        ('    p.path = PATHS[ch["path"]]\n', ""),
        ("from nav import chain_bfs, chain_risk", "from nav import chain_bfs"),
    ]
    for new, old in reps:
        assert s.count(new) == 1, new[:60]
        s = s.replace(new, old, 1)
    a = s.index('@path_method("bfs")')
    b = s.index("def enemy_conv_beside(b, O):")
    s = s[:a] + s[b:]
    new = s[s.index("    sources = b.sources(conn, r)\n"):s.index("        path = p.path(b, ct, t, sources, goals, lim)")]
    lim_block = new[new.index("    lim = p.max_chain"):new.index("    path = None")]
    old = ("    sources = b.sources(conn, r)\n    path = None\n    if goals and sources:\n"
           "        path = chain_bfs(mem, sources, goals, b.rng, p.ties)\n" + lim_block)
    s = s.replace(new + "        path = p.path(b, ct, t, sources, goals, lim)        # the chain path method (chain.path: "
                        "bfs / risk)\n", old, 1)
    return s


def main():
    dest, item = os.path.abspath(sys.argv[1]), sys.argv[2]
    src = os.path.join(ROOT, "bots", "v15")
    d = os.path.join(dest, "bots", "v15")
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(src, d, ignore=shutil.ignore_patterns("__pycache__"))
    touched = set()
    for it in reversed(ORDER[ORDER.index(item) + 1:]):
        spec = DROP[it]
        for f in spec["base"]:
            open(os.path.join(d, f), "w").write(git_show("bots/v15/" + f))
            touched.add(f)
        for f in spec["rm"]:
            os.remove(os.path.join(d, f))
            touched.add(f)
        for f, eds in spec["edits"].items():
            p = os.path.join(d, f)
            s = open(p).read()
            if eds == "A2":
                s = undo_a2_claim(s)
            else:
                for new, old in eds:
                    if new == "PARAM_BLOCK":
                        s = drop_param_block(s, old)
                    elif new == "GROUP_BLOCK":
                        s = drop_group_block(s, old)
                    else:
                        assert s.count(new) == 1, (it, f, new[:60])
                        s = s.replace(new, old, 1)
            open(p, "w").write(s)
            touched.add(f)
    same = [f for f in sorted(os.listdir(d)) if f.endswith(".py") and f not in touched and
            open(os.path.join(d, f)).read() == open(os.path.join(src, f)).read()]
    print("%s: item %s; changed from the working tree: %s; %d other files equal to it" % (
        d, item, ", ".join(sorted(touched)) or "none", len(same)))


if __name__ == "__main__":
    main()
