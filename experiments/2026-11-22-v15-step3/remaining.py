#!/usr/bin/env python3
"""The touch points left for the two modules step 3 did not move (dec_claim, dec_strike): for each setting the task
gives them, the modules and lines that read it now (from a tools/params_lint.py --json file), and the calls that cross
into the decision functions (grep of the bot). Report only.
  python3 -I remaining.py PARAMS_LINT.json"""
import json
import sys

CLAIM = ("claim.first", "claim.contest", "chain.avoid", "volt.first")
STRIKE_PREFIX = ("gate.", "salvo.", "strike.")


def main():
    rows = {r["key"]: r for r in json.load(open(sys.argv[1]))["rows"]}
    for name, keys in (("dec_claim (claim.first, claim.contest, chain.avoid, volt.first + core_unit.assign)", CLAIM),
                       ("dec_strike (gate.*, salvo.*, strike.* incl. posture's gate.ahead)",
                        [k for k in rows if k.startswith(STRIKE_PREFIX)])):
        mods = {}
        print("== " + name)
        for k in keys:
            r = rows[k]
            rd = "; ".join("%s:%s" % (m, ",".join(map(str, v))) for m, v in r["readers"].items()) or "-"
            print("  %-24s owner(params) %-16s %s" % (k, r["owner"], rd))
            for m in r["readers"]:
                mods[m] = mods.get(m, 0) + len(r["readers"][m])
        print("  modules touched (read sites): %s" % ", ".join("%s %d" % kv for kv in sorted(mods.items())))


if __name__ == "__main__":
    main()
