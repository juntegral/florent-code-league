"""v137: keep one line per distinct game of bcount.py output (the engine is deterministic: a challenge and a ladder game
between the same two submissions on the same map and seat repeat to the number).
Same game = map, seat, opponent, rounds, both teams' Ti collected and both teams' spawn rounds equal.
Usage: python3 -I dedupe.py BC.jsonl OUT.jsonl"""
import collections
import json
import sys


def main():
    G = [json.loads(line) for line in open(sys.argv[1])]
    seen = set()
    out = []
    for g in G:
        k = (g["map"], g["seat"], g["opp"], g["rounds"], g["us"]["tic_end"], g["op"]["tic_end"],
             tuple(g["us"]["spawns"]), tuple(g["op"]["spawns"]))
        if k in seen:
            continue
        seen.add(k)
        out.append(g)
    with open(sys.argv[2], "w") as f:
        for g in out:
            f.write(json.dumps(g) + "\n")
    print(len(G), "distinct", len(out), collections.Counter("W" if g["result"] == 1.0 else "L" for g in out))


if __name__ == "__main__":
    main()
