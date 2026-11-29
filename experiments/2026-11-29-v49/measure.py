"""v49 build measure: per local replay, winner / rounds / win condition, per seat: shots by turret kind (decode events
"fire"), Ti collected r200, connected Ti harvesters r200 (graphfeat flow via the top-7 study's extract.analyze), and the
v49 decision-log marks in the replay stdout (strike.finish gate/sentinel/fire/light, turret.face_multi, turret.rotate).
Usage: python3 -I experiments/2026-11-29-v49/measure.py REPLAY... (seat A is the first bot of the run)."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-top7-study"))
import extract as X  # noqa: E402
decode = X.decode
MARKS = ("strike.finish gate", "strike.finish sentinel", "strike.finish fire", "strike.finish light",
         "turret.face_multi pick", "turret.rotate cover", "turret.rotate turn")


def main():
    for path in sys.argv[1:]:
        res, N, sides = X.analyze(path)
        D = decode.decode(path, True)
        ov = decode.overlays(path)
        shots = {"A": {}, "B": {}}
        for ev in D["events"]:
            if ev[1] == "fire":
                k = ev[3] or "?"
                shots[ev[2]][k] = shots[ev[2]].get(k, 0) + 1
        out = [os.path.basename(path), "win=%s r=%d %s" % (res["winner"], N, res["win_condition"][:9])]
        lines = [(ov["team"].get(i), x) for r, i, x in ov["stdout"]]
        for t in "AB":
            s = sides[t]
            f = (s["flow"].get(200) or {}).get("conn_ti")
            mk = {}
            for tm, x in lines:
                if tm != t:
                    continue
                for m in MARKS:
                    mk[m] = mk.get(m, 0) + len(re.findall("DL " + re.escape(m), x))
            sh = ",".join("%s%d" % (k[:3], v) for k, v in sorted(shots[t].items()))
            out.append("%s: shots=%s conn200=%s ti200=%s marks=%s" % (
                t, sh or "0", f, s["ti_coll_at"].get(200),
                ",".join("%s=%d" % (m.split(" ")[0].split(".")[-1] + ":" + m.split(" ")[1], v) for m, v in mk.items() if v)))
        print(" | ".join(out))


if __name__ == "__main__":
    main()
