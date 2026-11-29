#!/bin/bash
# rerun13.sh: re-run the eleven commands of experiments/2026-11-27-arg13-count/ unchanged, from a temporary sibling copy (the
# scripts' relative paths ../2026-11-27-cut-count etc. still resolve; the count folder itself is not touched), then compare
# every output with the committed one (row files: every field but the timing field "sec").
#   FLORENT_SCRATCH=... bash experiments/2026-11-27-arg13-review/rerun13.sh > experiments/2026-11-27-arg13-review/rerun13_log.txt
set -u
EXP=$(cd "$(dirname "$0")/.." && pwd)
T=$EXP/zz-arg13-rerun-tmp
rm -rf "$T"; mkdir "$T"; cp "$EXP"/2026-11-27-arg13-count/*.py "$T"/
cd "$T"
echo '$ FLORENT_SCRATCH=... bash experiments/2026-11-27-arg13-review/rerun13.sh'
python3 -I cover13.py > cover13_log.txt 2>&1 || echo "EXIT $? cover13"
ARG13_H=150 python3 -I policy13.py > p150.txt 2>&1 || echo "EXIT $? policy13 h150"
ARG13_H=300 python3 -I policy13.py > p300.txt 2>&1 || echo "EXIT $? policy13 h300"
python3 -I tables13.py > tables13.md || echo "EXIT $? tables13"
ARG13_H=150 python3 -I tables13p.py > tables13p.md || echo "EXIT $? tables13p"
ARG13_H=300 python3 -I tables13p.py > tables13p_h300.md || echo "EXIT $? tables13p h300"
python3 -I reconn13.py > reconn13.md || echo "EXIT $? reconn13"
python3 -I reconn13b.py > reconn13b.md || echo "EXIT $? reconn13b"
python3 -I pre2all13.py > pre2all13.md || echo "EXIT $? pre2all13"
python3 -I k2mirror13.py > k2mirror13.md || echo "EXIT $? k2mirror13"
python3 -I shiftmirror13.py > shiftmirror13.md || echo "EXIT $? shiftmirror13"
for f in tables13.md tables13p.md tables13p_h300.md reconn13.md reconn13b.md pre2all13.md k2mirror13.md shiftmirror13.md; do
  cmp -s "$f" "$EXP/2026-11-27-arg13-count/$f" && echo "same bytes: $f" || echo "DIFFERS: $f"
done
python3 -I - "$EXP/2026-11-27-arg13-count" <<'PY'
import gzip, json, sys
for f in ("rows13.jsonl.gz", "rows13p.jsonl.gz", "rows13p_h300.jsonl.gz"):
    a = {json.loads(l)["gid"]: json.loads(l) for l in gzip.open(f, "rt")}
    b = {json.loads(l)["gid"]: json.loads(l) for l in gzip.open(sys.argv[1] + "/" + f, "rt")}
    keys = sorted({k for g in a for k in set(a[g]) | set(b.get(g, {})) if a[g].get(k) != b.get(g, {}).get(k)})
    print("%s: games %d vs %d, differing fields %s" % (f, len(a), len(b), keys))
PY
cd "$EXP"; rm -rf "$T"
