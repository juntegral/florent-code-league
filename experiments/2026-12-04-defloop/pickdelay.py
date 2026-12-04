"""Local replays (DL marks): enemy spikes on our half that killed our pieces and waited 10+ rounds with a spike's price in
our stock (answerwait.py) - when did a builder of ours first name them in a mark (DEF.pick / DEF.far / DEF.noact /
DEF.side_spike ... any DL line with the tile), and what our marks said first. Splits "unknown to us" from "known, not
acted on".   python3 -I pickdelay.py REPLAY..."""
import collections
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
g = {"__file__": os.path.join(HERE, "answerwait.py")}
exec(open(os.path.join(HERE, "answerwait.py")).read().replace("\nmain()\n", "\n"), g)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import read_replay  # noqa: E402
S = g["g"]   # spikelife.py helpers (answerwait.py loads them into its own dict)


def main():
    seen_d, tags = [], collections.Counter()
    n = never = 0
    for p in ARGS:
        us = S["seat_of"](p)
        d, rows = S["analyse"](p)
        life = d["lifetimes"]
        ids = {lf["id"] for lf in life if lf["team"] == us}
        lines = []
        for r, turn in enumerate(read_replay(p).get("turns", [])):
            for u in turn.get("updates", []):
                bo = u.get("bot_output")
                if bo and bo.get("id", 0) in ids and bo.get("stdout"):
                    lines += [(r, ln) for ln in bo["stdout"].splitlines() if ln.startswith("DL ")]
        end = len(d["rounds"])
        for rw in rows:
            if not rw["killed"]:
                continue
            pos, b = rw["pos"], rw["born"]
            dd = rw["died"] if rw["died"] is not None else end
            cs = sorted(l["born"] for l in life if l["team"] == us and l["kind"] == "spike"
                        and S["cheb"]((l["x"], l["y"]), pos) == 1 and l["born"] < dd and (l["died"] is None or l["died"] > b))
            ans = max(cs[0], b) if cs else dd
            pay = next((r for r in range(b, ans) if d["rounds"][r][us]["titanium"] >= g["price"](d["rounds"][r][us])), ans)
            if ans - pay < 10:
                continue
            n += 1
            key = "(%d, %d)" % pos
            hit = [(r, ln) for r, ln in lines if b <= r <= ans and key in ln and "DEF." in ln]
            if not hit:
                never += 1
                continue
            seen_d.append(hit[0][0] - b)
            for r, ln in hit:
                tags[ln.split()[3]] += 1
    print("idle cases %d, never named by a DEF mark before the answer %d; first mark after birth median %s" % (
        n, never, st.median(seen_d) if seen_d else "-"))
    print("DEF marks naming them in the wait:", dict(tags.most_common(12)))


main()
