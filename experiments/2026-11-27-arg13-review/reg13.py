"""reg13: the register status (HEAD's rules/register.jsonl, not the working tree a build agent is editing) of every rule id the
argument cites. python3 -I experiments/2026-11-27-arg13-review/reg13.py > experiments/2026-11-27-arg13-review/reg13_log.txt"""
import json, subprocess
IDS = ("R-MIN-01 R-MIN-02 R-MIN-03 R-MIN-05 R-MIN-07 R-MIN-08 R-MIN-09 R-MIN-10 R-MIN-11 R-SPK-01 R-SPK-02 R-SPK-03 R-SPK-05 "
       "R-BLD-02 R-BLD-04 R-STORE-03 R-CORE-12 R-REP-01 R-SCALE-01 R-SCALE-04 R-MOV-02 R-ATK-02").split()
print("$ python3 -I experiments/2026-11-27-arg13-review/reg13.py > experiments/2026-11-27-arg13-review/reg13_log.txt\n")
txt = subprocess.run(["git", "show", "HEAD:rules/register.jsonl"], capture_output=True, text=True, check=True).stdout
rows = {json.loads(l)["id"]: json.loads(l) for l in txt.splitlines() if l.strip()}
for i in IDS:
    r = rows.get(i)
    print("%-10s %s" % (i, "MISSING" if r is None else "%s (%s)%s" % (r["engine_status"], r["engine"],
          " | server not checked" if "Server not checked" in r.get("notes", "") else "")))
