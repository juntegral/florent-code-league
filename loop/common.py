"""Shared plumbing of the improvement loop: paths, JSON files, hashes, the hash-chained ledger, defaults.
Standard library only. Design: docs/loop-v0.md."""
import hashlib
import json
import os
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if REPO not in sys.path:           # `python3 -I` does not put the script folder or the cwd on sys.path
    sys.path.insert(0, REPO)

# Design values (docs/loop-v0.md: not evidence-based; re-set after the first ten iterations from the measured noise floor).
DEFAULTS = {
    "n_new": 12,                 # new bank maps per confirmation
    "seeds_select": 2,           # seeds per map
    "seeds_new": 2,
    "seeds_pool": 2,
    "seeds_gauntlet": 1,
    "select_bank_max": 5,        # bank maps in the select bundle (next to the pool's five select maps); loop/config.json sets 10 for the real bank
    "bank_min_factor": 3,        # the loop stops when fresh unused maps < factor * n_new
    "axis_close_after": 8,       # consecutive non-passes that close an axis
    "max_consecutive_invalid": 3,
    "seed_base": {"health": 500, "select": 1000, "new": 2000, "pool": 2300, "gauntlet": 2600, "offswitch": 3000},
    "offswitch_maps": 3,         # select maps on which the off-switch configuration is compared with the champion
    "release_seeds": 4,          # seeds per sealed map in a release evaluation (5 maps x 4 seeds = 20 pairs per opponent)
    "release_seed_base": 7000,
    "tle_over10_max": 0,         # health check: turns over 10 ms allowed
    "budget": "tle10",
    "gauntlet_uses": "select",   # the gauntlet runs on the select maps
}
STAGES = ("health", "select", "confirm_new", "confirm_pool", "gauntlet")
ALLOWED_PREFIXES = ("bots/", "loop/proposals/", "loop/queue.md")      # what the proposer may change (docs/loop-v0.md 1.3 (가))
# what the referee and the entry point write themselves; they are not the proposer's, but they are expected in the tree
SELF_WRITTEN = ("loop/state.json", "loop/opponents.json", "loop/ledger.jsonl", "loop/STATUS.md", "loop/mistakes.md",
                "loop/declarations/", "loop/runs/", "loop/reports/", "loop/ladder/", "loop/releases/")


class Paths:
    """All file locations of one loop root (the repo, or a temporary copy in the tests)."""

    def __init__(self, root=REPO):
        self.root = os.path.abspath(root)
        j = lambda *p: os.path.join(self.root, *p)      # noqa: E731
        self.loop = j("loop")
        self.state = j("loop", "state.json")
        self.opponents = j("loop", "opponents.json")
        self.queue = j("loop", "queue.md")
        self.ledger = j("loop", "ledger.jsonl")
        self.status = j("loop", "STATUS.md")
        self.mistakes = j("loop", "mistakes.md")
        self.protected = j("loop", "protected.sha256")
        self.config = j("loop", "config.json")
        self.backend = j("loop", "backend.json")
        self.declarations = j("loop", "declarations")
        self.releases = j("loop", "releases")
        self.runs = j("loop", "runs")
        self.reports = j("loop", "reports")
        self.proposals = j("loop", "proposals")
        self.bank_dir = j("maps", "bank")
        self.bank_index = j("maps", "bank", "index.json")
        self.pool_split = j("harness", "pool_split.json")

    def rel(self, p):
        return os.path.relpath(p, self.root).replace(os.sep, "/")


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        if default is not None:
            return default
        raise


def write_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + "\n")
    os.replace(tmp, path)


def canon_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + "\n").encode("utf-8")


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(65536), b""):
            h.update(ch)
    return h.hexdigest()


def sha_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_tree(path):
    """Hash of a bot folder (or one file): relative names and contents of the files, __pycache__ left out."""
    if os.path.isfile(path):
        return sha_file(path)
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(path):
        dns[:] = sorted(d for d in dns if d != "__pycache__")
        for fn in sorted(fns):
            if fn.endswith(".pyc"):
                continue
            fp = os.path.join(dp, fn)
            h.update(os.path.relpath(fp, path).encode() + b"\0" + sha_file(fp).encode() + b"\n")
    return h.hexdigest()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_config(paths):
    cfg = json.loads(json.dumps(DEFAULTS))
    user = read_json(paths.config, default={}) if os.path.exists(paths.config) else {}
    for k, v in user.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


# ---- ledger: append-only JSON lines, each line carries the sha256 of the previous line (a broken chain is visible) ----

def ledger_lines(paths):
    if not os.path.exists(paths.ledger):
        return []
    with open(paths.ledger, encoding="utf-8") as f:
        return [ln.rstrip("\n") for ln in f if ln.strip()]


def ledger_append(paths, entry):
    lines = ledger_lines(paths)
    entry = dict(entry)
    entry["prev"] = sha_text(lines[-1]) if lines else ""
    entry["ts"] = now()
    line = json.dumps(entry, ensure_ascii=False, sort_keys=False)
    os.makedirs(paths.loop, exist_ok=True)
    with open(paths.ledger, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    return entry


def ledger_entries(paths):
    return [json.loads(x) for x in ledger_lines(paths)]


def ledger_verify(paths):
    """-> list of problems: a broken hash chain, or a declaration file that no longer matches the hash written before the run."""
    probs, prev = [], ""
    for i, ln in enumerate(ledger_lines(paths)):
        e = json.loads(ln)
        if e.get("prev", "") != prev:
            probs.append("ledger line %d: chain broken" % (i + 1))
        prev = sha_text(ln)
        if e.get("event") == "declared":
            dp = os.path.join(paths.declarations, "%s.json" % e.get("id", "%03d" % e["n"]))
            if not os.path.exists(dp):
                probs.append("declaration %s is missing" % e.get("id", e["n"]))
            elif sha_file(dp) != e["decl_sha256"]:
                probs.append("declaration %s changed after it was declared" % e.get("id", e["n"]))
        if e.get("event") == "release_declared":
            dp = os.path.join(paths.releases, e["id"], "declaration.json")
            if not os.path.exists(dp):
                probs.append("release declaration %s is missing" % e["id"])
            elif sha_file(dp) != e["decl_sha256"]:
                probs.append("release declaration %s changed after it was declared" % e["id"])
    return probs
