"""Pick missing replays to download (gotland, sognefjord mostly; newest first). Prints 'mid n' lines.
python3 -I pick.py > dl.txt"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(HERE, "games.json")))
WIN = {"O(1)", "we eat rocks", "Merch Trader", "Clankers"}
QUOTA = {  # (us?, team, map): n newest missing
    (True, "Clankers", "gotland"): 12, (True, "O(1)", "gotland"): 10, (True, "Merch Trader", "gotland"): 8,
    (True, "Merch Trader", "sognefjord"): 8, (True, "O(1)", "sognefjord"): 7, (True, "we eat rocks", "gotland"): 1,
    (True, "Clankers", "heimaey"): 6, (True, "Clankers", "sognefjord"): 4,
    (False, "Merch Trader", "gotland"): 6, (False, "we eat rocks", "gotland"): 5, (False, "O(1)", "gotland"): 3,
    (False, "Merch Trader", "sognefjord"): 6, (False, "we eat rocks", "sognefjord"): 8, (False, "O(1)", "sognefjord"): 2,
    (False, "O(1)", "heimaey"): 3, (False, "O(1)", "fano"): 5, (False, "O(1)", "hallands"): 2,
}
got = {}
out = [("0c420e6e", None), ("6f255f50", 7)]
for r in sorted(rows, key=lambda r: r["done"] or "", reverse=True):
    if r["path"]:
        continue
    us = r["Aus"] or r["Bus"]
    teams = [r["B"] if r["Aus"] else r["A"]] if us else sorted({r["A"], r["B"]} & WIN)
    for t in teams:
        k = (us, t, r["map"])
        if got.get(k, 0) < QUOTA.get(k, 0):
            got[k] = got.get(k, 0) + 1
            print(r["mid"], r["n"])
            break
