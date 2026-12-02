"""v133: server sognefjord games against an opponent: its voltium harvesters (tiles, first round), voltium collected,
its gunner / sentinel shots, our core's lowest HP, result (our seat), and who stood first on its pit-edge V ores.
Usage: python3 -I sogn_v.py REPLAY_DIR ROWS.jsonl OPP [--minver N]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402


def main():
    rep, rows_p, opp = sys.argv[1:4]
    minver = int(sys.argv[sys.argv.index("--minver") + 1]) if "--minver" in sys.argv else 0
    have = set(os.listdir(rep))
    seen = set()
    for line in open(rows_p):
        r = json.loads(line)
        if r.get("opp") != opp or r["map"] != "sognefjord" or (r.get("version") or 0) < minver:
            continue
        fn = r["gid"] + ".replay26"
        if fn not in have:
            continue
        d = decode.decode(os.path.join(rep, fn), with_entities=True)
        us = r["seat"]
        o = "B" if us == "A" else "A"
        rows = d["header"]["rows"]
        vh = sorted((l["born"], l["x"], l["y"]) for l in d["lifetimes"] if l["team"] == o and l["kind"] == "harvester"
                    and rows[l["y"]][l["x"]] == "4")
        ourbar = sorted((l["born"], l["x"], l["y"]) for l in d["lifetimes"] if l["team"] == us and l["kind"] in ("barrier", "spike")
                        and rows[l["y"]][l["x"]] == "4")
        shots = sum(1 for e in d["events"] if e[1] == "fire" and e[2] == o and e[3] in ("gunner", "sentinel"))
        last = d["rounds"][-1]
        sig = (us, tuple(vh), shots)
        dup = sig in seen
        seen.add(sig)
        print(r["gid"][:8], "g%s" % r["game"], "v%s" % r.get("version"), us, "W" if r["result"] == 1.0 else "L", r["cond"][:4],
              r["rounds"], "opV", last[o]["voltium_collected"], "opShots", shots, "coreMin",
              min(x[us]["core_hp"] for x in d["rounds"]), "opVharv", vh[:4], "ourV-bldg", ourbar[:4], "dup" if dup else "")


if __name__ == "__main__":
    main()
