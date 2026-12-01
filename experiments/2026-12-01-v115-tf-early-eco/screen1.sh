#!/bin/bash
# v115 screen 1: each variant against the TF puppet of its cell, seeds 1-2 (W = scratch with up/ and g_base/pup/).
cd "$(dirname "$0")/../.."
W=$1; R=experiments/2026-12-01-v115-tf-early-eco/run115.py; P=$W/g_base/pup
J=()
for v in loA_eco80 loA_eco100 loA_full80; do J+=("$v=$W/up/$v:tf69=$P/tf69_lofoten_A:lofoten:A:1-2"); done
for v in loB_eco80 loB_full80; do J+=("$v=$W/up/$v:tf69=$P/tf69_lofoten_B:lofoten:B:1-2"); done
for v in alA_eco80 alA_full80; do J+=("$v=$W/up/$v:tf69=$P/tf69_aland_A:aland:A:1-2"); done
for v in alB_eco90 alB_full90 alB_eco60; do J+=("$v=$W/up/$v:tf69=$P/tf69_aland_B:aland:B:1-2"); done
python3 -I $R $W/screen1.jsonl $W/rep1 2 "${J[@]}"
echo SCREEN1 DONE
