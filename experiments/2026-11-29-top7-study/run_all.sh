#!/bin/sh
# Rebuild every table of this folder from games_index.jsonl and the replays in the scratch dir (see README 0).
# fetch: python3 -I fetch.py --per-team 40 --max-replays 160   (twice; read-only fcode)
set -e
cd "$(dirname "$0")"
python3 -I extract.py > sides.jsonl 2> extract.err
python3 -I siege.py > siege.jsonl
python3 -I killers.py > killers.jsonl
python3 -I minecover.py > minecover.jsonl
python3 -I census.py > census.txt
python3 -I features_table.py > features_table.txt
python3 -I paired_features.py > paired_features.txt
python3 -I builders_within.py > builders_within.txt
python3 -I h2h.py > h2h.txt
python3 -I summarize.py > summarize.txt
python3 -I econ_table.py sides.jsonl --vs-top > econ_table.txt
python3 -I recovery.py > recovery.txt
python3 -I siege_table.py > siege_table.txt
python3 -I siege_defense.py > siege_defense.txt
python3 -I minecover_table.py > minecover_table.txt
python3 -I selfremove.py > selfremove.txt
python3 -I scale.py > scale.txt
python3 -I throws.py > throws.txt
python3 -I killers_table.py > killers_table.txt
python3 -I openings.py > openings.txt
python3 -I zones.py > zones.txt
python3 -I blackout.py > blackout.txt
python3 -I series_table.py > series_table.txt
python3 -I paired_sides.py > paired_sides.txt
python3 -I spike_split.py > spike_split.txt
