#!/usr/bin/env python3
"""Pool both methods' cards for blind scoring: drop the 출처 메모 field, mask trigger-row names, method words and the
agents' out/ paths, shuffle with a fixed seed, renumber C01... Writes the pool and the (hidden) key.

  python3 -I pool.py TRIG_CARDS BASE_CARDS TRIGGERS_MD POOL_OUT KEY_OUT
"""
import json
import random
import re
import sys

SEED = 20261210
trig_cards, base_cards, triggers_md, pool_out, key_out = sys.argv[1:6]
rows = re.findall(r"^### (\S+)", open(triggers_md, encoding="utf-8").read(), re.M)
names = set(rows) | {r.split(".", 1)[1] for r in rows if "." in r}
MASK = [(re.compile(re.escape(r)), "[가림]") for r in sorted(names, key=len, reverse=True)]
MASK += [(re.compile(p), "[가림]") for p in (r"`?out/[\w./*-]+`?", r"띄운 줄", r"트리거 ?줄?", r"경보", r"곁에서 찾음",
                                              r"탐지기", r"\balarms(?:_[AB])?\.json\b", r"detect\.py", r"rank\.py", r"summarize\.py")]


def cards(path):
    text = open(path, encoding="utf-8").read()
    parts = re.split(r"^## 카드\s*\d+\s*[:：]\s*", text, flags=re.M)[1:]
    out = []
    for p in parts:
        lines, keep, skip = p.rstrip().splitlines(), [], False
        for ln in lines:
            if re.match(r"^- (출처 메모|출처)\s*[:：]", ln):
                skip = True
                continue
            if skip and (ln.startswith("  ") or not ln.strip()):
                continue
            skip = False
            if ln.startswith("---") or ln.startswith("# "):
                break
            keep.append(ln)
        body = "\n".join(keep).strip()
        for rx, rep in MASK:
            body = rx.sub(rep, body)
        body = re.sub(r'\[가림\]\s*(?:줄)?의 기대\("[^"]*"\)', "[가림]", body)
        body = re.sub(r"(\[가림\][\s·()]*)+", "[가림] ", body)
        out.append(body)
    return out


T, B = cards(trig_cards), cards(base_cards)
items = [("trigger", i + 1, c) for i, c in enumerate(T)] + [("baseline", i + 1, c) for i, c in enumerate(B)]
random.Random(SEED).shuffle(items)
key, buf = {}, ["# 카드 모음 (섞음, 출처 가림)\n"]
for n, (m, orig, body) in enumerate(items, 1):
    cid = "C%02d" % n
    key[cid] = {"method": m, "orig_card": orig}
    buf.append("## %s: %s\n" % (cid, body))
open(pool_out, "w", encoding="utf-8").write("\n".join(buf) + "\n")
json.dump(key, open(key_out, "w"), indent=1)
print("trigger %d, baseline %d, pooled %d" % (len(T), len(B), len(items)))
