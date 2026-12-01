import json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
OPEN = ("fano", "gotland", "hallands", "heimaey", "lofoten", "samso")
def load():
    return [json.loads(l) for l in open(os.path.join(HERE, "feats.jsonl"))]
def sides(g):
    """yield (team, X, Y, won) for both sides"""
    for X, Y in (("A", "B"), ("B", "A")):
        yield g[X], X, Y, g["ws"] == X.lower()
def us_side(g):
    return "A" if g["Aus"] else "B" if g["Bus"] else None
def med(a):
    a = [x for x in a if x is not None]
    return None if not a else (round(st.median(a), 1) if len(a) else None)
def seat_of(g, X):
    """seat label by core position: the lexicographically smaller core is seat 0"""
    ca = tuple(g["coreA"])
    return X  # replay side; positions printed separately
