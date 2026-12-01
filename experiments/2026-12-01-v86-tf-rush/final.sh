#!/bin/bash
# v86 final checks (S1F3t vs V75): local games (jobs_t.txt, paired with res_games.jsonl's V75 lines), new TF puppets
# seeds 1-6, old gauntlet puppets (pup_old/) seeds 1-2. S = scratch with up2/ (mkup --src bots/v15 + mk86 arms).
cd "$(dirname "$0")/../.."
S=$1
E=experiments/2026-12-01-v86-tf-rush
mkdir -p $E/pup_old   # copies of the gauntlet's old samso / fano puppets (not committed)
for c in tf_samso_A tf_fano_B clankers_samso_A clankers_samso_B clankers_fano_A clankers_fano_B fable_fano_B; do
  cp experiments/2026-11-30-gauntlet/puppets/$c.json.gz $E/pup_old/
done
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up2 $S/rg2 $E/jobs_t.txt > $E/res_t.jsonl
for b in v75 S1F3t; do
  python3 -I experiments/2026-11-30-gauntlet/run.py $S/up2 $b $S/gn_$b --base v75 --maps samso fano --seeds 1 2 3 4 5 6 --par 4 --pupdir $E/puppets > $E/pup_new_$b.txt 2>&1
  python3 -I experiments/2026-11-30-gauntlet/run.py $S/up2 $b $S/go_$b --base v75 --maps samso fano --seeds 1 2 --par 4 --pupdir $E/pup_old > $E/pup_old_$b.txt 2>&1
done
echo FINAL_DONE
