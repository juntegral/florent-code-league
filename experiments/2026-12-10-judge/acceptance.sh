#!/bin/bash
# Acceptance checks a-g for the judge (tools/eval/eval.py) on one core commit. Usage: acceptance.sh SCRATCH_DIR [SECTIONS]
# SECTIONS is a string of section letters to run (default all: abcdefg), e.g. "abdg" for the cheap checks.
# Caches, results and replays stay in SCRATCH_DIR (never committed). Output goes to acceptance.out next to this file.
S=$1; mkdir -p "$S"; ONLY=${2:-abcdefg}
want() { case "$ONLY" in *$1*) return 0;; esac; return 1; }
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
E="python3 -I tools/eval/eval.py"
run() { echo "\$ $*"; "$@"; echo "EXIT $?"; echo; }
expect() { echo "\$ # expect exit $1"; shift; echo "\$ $*"; "$@"; rc=$?; echo "exit $rc"; echo; }
echo "# commit $(git rev-parse --short HEAD), $(date -u +%FT%TZ), nproc $(nproc), load $(cut -d' ' -f1-3 /proc/loadavg)"
echo
if want a; then
echo "## a. identical copies (v16 vs v16)"
expect 1 $E HEAD:bots/v16 HEAD:bots/v16 --cache $S/a --out $S/a.json
fi
if want b; then
echo "## b. idle fixture vs v16"
expect 0 $E HEAD:tools/eval/fixtures/idle HEAD:bots/v16 --cache $S/b --out $S/b.json
fi
if want c; then
echo "## c. completion order: normal, then two random-delay orders over the same cache"
expect 0 $E HEAD:bots/v15 HEAD:bots/v16 --cache $S/c --out $S/c0.json
expect 0 $E HEAD:bots/v15 HEAD:bots/v16 --cache $S/c --out $S/c1.json --debug-delay 3 --debug-seed 1
expect 0 $E HEAD:bots/v15 HEAD:bots/v16 --cache $S/c --out $S/c2.json --debug-delay 3 --debug-seed 2
run python3 -I - "$S" <<'PY'
import json, sys
r = [json.load(open("%s/c%d.json" % (sys.argv[1], i))) for i in range(3)]
for x in r: print(x["verdict"], x["pairs"], x["counts"], "llr_sequence", x["llr_sequence"], "games", x["games"])
same = all((x["verdict"], x["llr_sequence"], x["pairs_by_map"]) == (r[0]["verdict"], r[0]["llr_sequence"], r[0]["pairs_by_map"]) for x in r)
print("identical verdict, LLR sequence, per-map classes:", same); sys.exit(0 if same else 1)
PY
fi
if want d; then
echo "## d. kill midway (SIGTERM after 150 s), then resume"
expect 2 timeout --preserve-status -s TERM 150 $E HEAD:bots/v16 HEAD:bots/v16 --cache $S/d --out $S/d1.json
run python3 -I - "$S" <<'PY'
import glob, json, os, sys
r = json.load(open("%s/d1.json" % sys.argv[1]))
files = glob.glob("%s/d/games/*/*.json" % sys.argv[1])
bad = [f for f in files if json.load(open(f)).get("winner") not in ("A", "B", "draw")]
print("exit", r["exit"], r["reason"], "pairs", r["pairs"], "games played", r["games"]["played"], "cache files", len(files), "without a result", len(bad))
print("scratch left:", os.listdir("%s/d/scratch" % sys.argv[1]) if os.path.isdir("%s/d/scratch" % sys.argv[1]) else [])
sys.exit(0 if not bad and r["exit"] == 2 and len(files) == r["games"]["played"] else 1)
PY
# '[b]in/fcode run' does not match this sh -c line itself (earlier runs counted 1 for that reason)
run sh -c "pgrep -f '[b]in/fcode run' -a | grep -c '$S/d/' || true"
expect 1 $E HEAD:bots/v16 HEAD:bots/v16 --cache $S/d --out $S/d2.json
[ -f $S/a.json ] && run python3 -I -c "import json; a=json.load(open('$S/a.json')); d=json.load(open('$S/d2.json')); print('resume cache hits', d['games']['cache_hits'], 'played', d['games']['played']); print('same verdict, pairs, per-map classes as a:', (a['verdict'],a['pairs'],a['pairs_by_map'])==(d['verdict'],d['pairs'],d['pairs_by_map']))"
fi
if want e; then
echo "## e. one-byte adapter change"
C="--cache $S/e --ledger $S/e-ledger.jsonl"
expect 0 $E HEAD:tools/eval/fixtures/idle HEAD:tools/eval/fixtures/walker $C --out $S/e1.json
expect 0 $E HEAD:bots/v15 HEAD:bots/v16 $C --out $S/e2.json
run $E keys $C
echo '$ printf "\n" >> tools/eval/florent.py   # one byte'
printf '\n' >> tools/eval/florent.py
run git diff --stat
run $E keys $C
OLD=$(python3 -I -c "import json;print(json.load(open('$S/e1.json'))['tool_key'])")
expect 0 $E HEAD:tools/eval/fixtures/idle HEAD:tools/eval/fixtures/walker $C --out $S/e3.json --no-cache-read
run python3 -I -c "import json; r=json.load(open('$S/e3.json')); print('before same-play: tool key', r['tool_key'], 'games', r['games'])"
expect 0 $E sameplay $OLD --noisy 20 $C
run $E keys $C
expect 0 $E HEAD:bots/v15 HEAD:bots/v16 $C --out $S/e4.json
run python3 -I -c "import json; a=json.load(open('$S/e2.json')); b=json.load(open('$S/e4.json')); print('tool keys', a['tool_key'], b['tool_key'], 'trusted', b['trusted_keys']); print('e4 games', b['games']); print('same verdict, LLR sequence, per-map classes as e2:', (a['verdict'],a['llr_sequence'],a['pairs_by_map'])==(b['verdict'],b['llr_sequence'],b['pairs_by_map']))"
run git checkout tools/eval/florent.py
run git status --short tools/eval
fi
if want f; then
echo "## f. v15 vs v16 at the current commit"
expect 0 $E HEAD:bots/v15 HEAD:bots/v16 --cache $S/f --out $S/f.json
run python3 -I -c "import json; r=json.load(open('$S/f.json')); print({k: r[k] for k in ('verdict','exit','reason','pairs','counts','llr','estimate','wall_s','games_per_min','time_event_share')}); print(r['test'])"
fi
if want g; then
echo "## g. exit codes: usage errors are 3 (broken), never 1/2; adapter tests"
expect 3 $E --bogus-option
expect 3 $E HEAD HEAD -j 0 --cache $S/g
expect 3 $E HEAD HEAD --max-pairs 5 --cache $S/g
expect 3 $E HEAD:no/such/path HEAD --cache $S/g --out $S/g.json
run python3 -I tools/eval/test_florent.py -v
fi
