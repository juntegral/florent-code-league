"""Rule epoch: the engine version and the rulebook's sha256 that rules/register.jsonl and rules/run_probes.py were
checked against. Usage: python3 -I -B rules/epoch.py [--write]
Prints `fcode --version` and the sha256 of docs/florent-docs.md and compares them with rules/epoch.json.
If either differs it says so and exits 1. --write records the current values (do that only after the probes pass and
the doc:N citations have been re-checked)."""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
RULEBOOK = os.path.join(ROOT, "docs", "florent-docs.md")
EPOCH = os.path.join(HERE, "epoch.json")


def current():
    v = subprocess.run([FCODE, "--version"], capture_output=True, text=True).stdout.strip()
    with open(RULEBOOK, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    return {"fcode_version": v, "rulebook": "docs/florent-docs.md", "rulebook_sha256": h}


def main(argv):
    cur = current()
    print("fcode --version: %s" % cur["fcode_version"])
    print("sha256 docs/florent-docs.md: %s" % cur["rulebook_sha256"])
    if "--write" in argv:
        with open(EPOCH, "w") as f:
            json.dump(cur, f, indent=1)
            f.write("\n")
        print("wrote rules/epoch.json")
        return 0
    with open(EPOCH) as f:
        rec = json.load(f)
    diff = [k for k in ("fcode_version", "rulebook_sha256") if rec.get(k) != cur[k]]
    if not diff:
        print("epoch unchanged (rules/epoch.json)")
        return 0
    for k in diff:
        print("CHANGED %s: recorded %s, now %s" % (k, rec.get(k), cur[k]))
    print("re-run rules/run_probes.py and re-check doc:N citations (rules/lint_citations.py; register doc lines)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
