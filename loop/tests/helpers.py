"""Test helpers: a temporary loop root with fake bots, a fake map bank and a fake pool split, driven by the fake back end."""
import hashlib
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from loop import common, backends, protect, run_iteration as ri  # noqa: E402

SCORE_NAMES = ["zzscore1", "zzscore2", "zzscore3", "zzscore4", "zzscore5"]    # fake names; the real sealed names never appear here
SPLIT = {"select": ["s%d" % i for i in range(1, 6)], "confirm": ["c%d" % i for i in range(1, 6)], "score": SCORE_NAMES}


def write(root, rel, text="x\n"):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def make_root(n_fresh=55, axes=("alpha", "beta")):
    root = tempfile.mkdtemp(prefix="looptest-")
    for f in ("loop/referee.py", "loop/run_iteration.py", "loop/common.py", "loop/backends.py", "loop/protect.py", "loop/bank.py",
              "harness/core/race.py", "tools/mapgen/mapcodec.py"):
        write(root, f, "# stand-in for %s\n" % f)
    write(root, "harness/pool_split.json", json.dumps({"split": SPLIT}))
    bank = []
    for i in range(n_fresh + 5):
        name = "bank/m%02d" % i
        data = ("map %d" % i).encode()
        os.makedirs(os.path.join(root, "maps", "bank"), exist_ok=True)
        with open(os.path.join(root, "maps", "bank", "m%02d.map26" % i), "wb") as fh:
            fh.write(data)
        bank.append({"name": name, "file": "maps/bank/m%02d.map26" % i, "group": "select" if i < 5 else "fresh",
                     "sha256": hashlib.sha256(data).hexdigest()})
    write(root, "maps/bank/index.json", json.dumps({"maps": bank}))
    for b in ("v1", "starter", "cand_001", "cand_002", "cand_003", "cand_000"):
        write(root, "bots/%s/main.py" % b, "# bot %s\nclass Player:\n    pass\n" % b)      # the upload check wants a literal class Player
    write(root, "bots/_probe/rush.py", "# rush\n")
    write(root, "loop/queue.md", "\n".join("%d. [%s] axis %s" % (i + 1, a, a) for i, a in enumerate(axes)) + "\n")
    common.write_json(os.path.join(root, "loop", "opponents.json"), {"opponents": [
        {"name": "starter", "path": "bots/starter", "kind": "start_bot", "added_iteration": 0},
        {"name": "rush", "path": "bots/_probe/rush.py", "kind": "rush_probe", "added_iteration": 0}]})
    paths = common.Paths(root)
    kit = backends.FakeKit({"version": "fake 1"})
    st = ri.init_state(paths, kit)
    protect.init(paths)
    return paths


def add_cand(paths, n, extra=""):
    write(paths.root, "bots/cand_%03d/main.py" % n, "# candidate %d\nclass Player:\n    pass\n%s" % (n, extra))
    return "bots/cand_%03d" % n


def propose(paths, n):
    write(paths.root, "loop/proposals/%03d.md" % n, "# proposal %d\n" % n)


def kit_with(strengths, **kw):
    fake = {"version": "fake 1", "strengths": strengths, "seed": kw.pop("seed", 1), "map_sd": kw.pop("map_sd", 0.05)}
    fake.update(kw)
    return backends.FakeKit(fake)


def cleanup(paths):
    shutil.rmtree(paths.root, ignore_errors=True)


def run(paths, kit, n, **kw):
    log = []
    propose(paths, n)
    kw.setdefault("changed", [])
    r = ri.run(paths, kit, n=n, log=log.append, **kw)
    return r, log
