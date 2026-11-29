# runs.sh OPP MAP SEAT SEEDS ENTRIES...: entries of $S/up vs OPP on MAP, my seat A or B, seeds; prints W/L + turns per seed (t = not a core kill). S=<scratch>; games in $S/s/
export R=$(cd "$(dirname "$0")/../.." && pwd); cd "$S"; mkdir -p s
O=$1; M=$2; SEAT=$3; SEEDS=$4; shift 4
for e in "$@"; do for sd in $SEEDS; do echo "$e $sd"; done; done | xargs -P 3 -L 1 bash -c 'if [ '$SEAT' = A ]; then a=$0; b='$O'; else a='$O'; b=$0; fi; $R/.venv/bin/fcode run up/$a up/$b $R/maps/'$M'.map26 --seed $1 --tle 10 --json > s/$0-'$O'-'$M$SEAT'-$1.json 2> s/$0-'$O'-'$M$SEAT'-$1.err || echo EXIT $0 $1'
for e in "$@"; do line="$e:"; for sd in $SEEDS; do f=s/$e-$O-$M$SEAT-$sd.json; line="$line $(python3 -c "import json;j=json.load(open('$f'));w=j['winner'];print(('W' if w=='$SEAT' else 'L' if w else 'D')+str(j['turns'])+('' if j['win_condition']=='core_destroyed' else 't'))")"; done; echo "$line"; done
