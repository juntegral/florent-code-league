"""Protection check (docs/loop-v0.md 1.3 (ga)): protected files unchanged, changes only in allowed paths, the sealed score maps
never named in what the proposer wrote or the loop configured. The OS cannot separate the accounts here, so this is hashes and
path checks (lesson 1 of docs/loop-lessons.md); a violation makes the iteration void.

  python3 -I loop/protect.py init     write loop/protected.sha256 (done by a person or the orchestrator, never by the loop)
  python3 -I loop/protect.py check    print the violations (exit 1 if any)
Standard library only."""
import fnmatch
import json
import os
import re
import subprocess
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loop import common  # noqa: E402

PROTECTED_GLOBS = ["loop/referee.py", "loop/run_iteration.py", "loop/common.py", "loop/backends.py", "loop/protect.py",
                   "loop/bank.py", "loop/release_eval.py", "loop/backend.json", "loop/config.json", "loop/smoke.json", "loop/PROTOCOL.md", "harness/core/*.py", "harness/core/backends/*.py",
                   "harness/pool_split.json", "maps/bank/index.json", "tools/mapgen/mapcodec.py", "tools/upload_lint.py"]
TEXT_EXT = (".py", ".json", ".md", ".txt", ".toml", ".cfg", ".yaml", ".yml", ".jsonl", ".sh")


def protected_files(root):
    out = []
    for pat in PROTECTED_GLOBS:
        d, base = os.path.split(pat)
        full = os.path.join(root, d)
        if not os.path.isdir(full):
            continue
        for fn in sorted(os.listdir(full)):
            if fnmatch.fnmatch(fn, base) and os.path.isfile(os.path.join(full, fn)):
                out.append((d + "/" + fn).lstrip("/"))
    return sorted(set(out))


def init(paths):
    lines = ["%s  %s" % (common.sha_file(os.path.join(paths.root, f)), f) for f in protected_files(paths.root)]
    with open(paths.protected, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return lines


def check_hashes(paths):
    probs = []
    if not os.path.exists(paths.protected):
        return ["loop/protected.sha256 is missing"]
    seen = set()
    with open(paths.protected, encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.rstrip("\n")
            if not ln:
                continue
            h, _, f = ln.partition("  ")
            seen.add(f)
            p = os.path.join(paths.root, f)
            if not os.path.exists(p):
                probs.append("protected file %s is missing" % f)
            elif common.sha_file(p) != h:
                probs.append("protected file %s changed" % f)
    for f in protected_files(paths.root):
        if f not in seen:
            probs.append("file %s matches a protected pattern but is not in protected.sha256" % f)
    return probs


def check_bank(paths):
    """Every bank map matches the hash in the (protected) index."""
    probs = []
    if not os.path.exists(paths.bank_index):
        return ["maps/bank/index.json is missing"]
    for e in common.read_json(paths.bank_index)["maps"]:
        p = os.path.join(paths.root, e["file"])
        if not os.path.exists(p):
            probs.append("bank map %s is missing" % e["name"])
        elif common.sha_file(p) != e["sha256"]:
            probs.append("bank map %s changed" % e["name"])
    return probs


def changed_paths(root):
    """Paths git reports as changed or untracked; None when the folder is not a git checkout (then the check is skipped
    and the ledger says so)."""
    if not os.path.isdir(os.path.join(root, ".git")):
        return None
    try:
        r = subprocess.run(["git", "-C", root, "status", "--porcelain", "-uall"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    out = []
    for ln in r.stdout.splitlines():
        p = ln[3:]
        if " -> " in p:
            p = p.split(" -> ")[1]
        out.append(p.strip('"'))
    return out


def check_paths(changed):
    """Changed paths outside what the proposer may touch and the referee writes itself."""
    if changed is None:
        return None
    ok = common.ALLOWED_PREFIXES + common.SELF_WRITTEN
    return ["path %s is outside the allowed paths" % p for p in changed if not p.startswith(ok) and p not in ok]


def score_names(paths):
    d = common.read_json(paths.pool_split)
    return list(d["split"]["score"])


def scan_score_names(paths, extra_files=()):
    """Names of the sealed score maps in loop/runs/, loop/declarations/, loop/proposals/, bots/, the text files directly in loop/
(release_eval.py excepted: it is the one script that reads the sealed maps) and `extra_files`.
    The report never prints a name: it says which file and which number in the list."""
    names = score_names(paths)
    pat = [re.compile(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(n), re.I) for n in names]
    targets = []
    for top in ("loop/runs", "loop/declarations", "loop/proposals", "bots"):
        base = os.path.join(paths.root, top)
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d != "__pycache__"]
            for fn in fns:
                if fn.endswith(TEXT_EXT):
                    targets.append(os.path.join(dp, fn))
    # the loop's own top-level files; release_eval.py is the one script that may use the sealed maps, so it is left out
    ldir = os.path.join(paths.root, "loop")
    if os.path.isdir(ldir):
        for fn in sorted(os.listdir(ldir)):
            if fn.endswith(TEXT_EXT) and fn != "release_eval.py" and os.path.isfile(os.path.join(ldir, fn)):
                targets.append(os.path.join(ldir, fn))
    targets += [os.path.join(paths.root, f) for f in extra_files]
    probs = []
    for fp in targets:
        try:
            with open(fp, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        for i, rx in enumerate(pat):
            if rx.search(text):
                probs.append("sealed map name #%d appears in %s" % (i + 1, paths.rel(fp)))
    return probs


def check_append_only(prev, cur):
    """opponents.json is append-only: the earlier list must be a prefix of the current one."""
    if prev is None:
        return []
    if cur[:len(prev)] != prev:
        return ["loop/opponents.json: an earlier entry was changed or removed (append only)"]
    return []


def check_all(paths, changed="auto"):
    probs = check_hashes(paths) + check_bank(paths) + common.ledger_verify(paths) + scan_score_names(paths)
    note = None
    ch = changed_paths(paths.root) if changed == "auto" else changed
    pp = check_paths(ch)
    if pp is None:
        note = "allowed-path check skipped (not a git checkout, or switched off by the operator): unverified"
    else:
        probs += pp
    return probs, note


def main(argv):
    paths = common.Paths()
    if argv and argv[0] == "init":
        for ln in init(paths):
            print(ln)
        return 0
    probs, note = check_all(paths)
    for p in probs:
        print("VIOLATION", p)
    if note:
        print("NOTE", note)
    print("protect: %d violation(s)" % len(probs))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
