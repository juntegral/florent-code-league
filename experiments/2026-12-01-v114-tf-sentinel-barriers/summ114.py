"""One line per game of a run114 result file (us terms), optionally filtered by substrings.
  python3 -I summ114.py RES.jsonl [FILTER ...]"""
import json
import sys

for line in open(sys.argv[1]):
    d = json.loads(line)
    key = "%s %s %s %s s%d" % (d["us"], d["opp"], d["map"], d["seat"], d["seed"])
    if any(f not in key for f in sys.argv[2:]):
        continue
    if d.get("fail"):
        print(key, "FAIL", d.get("out", "")[-120:])
        continue
    bar = d.get("barriers", [])
    print("%-40s %s r%-4s %-14s Ti %5s/%-5s tb%d tle%d pe%d core_died=%s shots=%s bar=%d%s sents=%s" % (
        key, "W" if d["us_w"] else "L", d["turns"], d["cond"], d["us_ti"], d["op_ti"], d["tb"], d["tle"], d["pup_err"],
        d.get("core_died"), d.get("core_shots"), len(bar), (" first r%d" % bar[0][0]) if bar else "",
        " ".join("%s@r%d:%d" % (s[1], s[0], s[2]) for s in d.get("sents", []))))
