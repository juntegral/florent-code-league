# v89: decode every dovre server game of games.txt into S/dec (decode.py --entities). bash decall.sh S
S=$1
R=/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays
mkdir -p $S/dec
while read m g rest; do
  [ -f $S/dec/${m}_game_$g.json ] || .venv/bin/python -I tools/replay/decode.py $R/${m}_game_$g.replay26 --out $S/dec/${m}_game_$g.json --entities >/dev/null 2>>$S/dec.err
done < experiments/2026-12-01-v89-dovre/games.txt
cp experiments/2026-12-01-v89-dovre/games.txt $S/games.txt
ls $S/dec | wc -l
