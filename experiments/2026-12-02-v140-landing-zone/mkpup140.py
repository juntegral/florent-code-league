#!/usr/bin/env python3
"""v140 shifted-landing puppets (docs/build-v140-landing-zone-2026-12-02.md 3): the server script of a landing cell with
its thrower's landing moved to a neighbouring threat tile (threat140.py): the throw of round R goes to T instead of the
observed tile (optionally from another launcher tile L', the build / destroy / lsd entries of the launcher moved with
it), and its first spike after the landing optionally moved to the spike tile of T's threat row. Every puppet here is
written with "mineaware" (TF / Fable attack our hidden mines on their next step: v108, v126) and, for TF, "spikeaware"
(v121: TF never stands in our spikes' reach); "+ms0" = the unshifted script with the same flags (the control).
  python3 -I mkpup140.py            writes puppets/<slug>.json.gz"""
import copy
import gzip
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = {
    "tf84a_sognefjord_A": "experiments/2026-12-01-v122-sognefjord-tf/puppets",
    "tf85b_sognefjord_B": "experiments/2026-12-01-v122-sognefjord-tf/puppets",
    "fab90b_tjorn_B": "experiments/2026-12-01-v123-tjorn-fable/puppets",
    "tf84_samso_A": "experiments/2026-12-01-v121-samso-a-tf-stop/puppets",
    "tf78s_samso_A": "experiments/2026-12-01-v121-samso-a-tf-stop/puppets",
}
# (base slug, tag, throw round R, new landing T or None, new launcher L' or None, first spike (x, y) or None, spikeaware)
SHIFTS = [
    ("tf84a_sognefjord_A", "ms0", 8, None, None, None, True),
    ("tf84a_sognefjord_A", "L811", 8, (8, 11), None, (7, 11), True),
    ("tf84a_sognefjord_A", "L813", 8, (8, 13), None, (7, 13), True),
    ("tf84a_sognefjord_A", "L911", 8, (9, 11), None, (7, 11), True),
    ("tf84a_sognefjord_A", "L912", 8, (9, 12), None, None, True),
    ("tf84a_sognefjord_A", "L910", 8, (9, 10), (14, 11), (7, 10), True),
    ("tf85b_sognefjord_B", "ms0", 8, None, None, None, True),
    ("tf85b_sognefjord_B", "L2711", 8, (27, 11), None, (28, 11), True),
    ("tf85b_sognefjord_B", "L2713", 8, (27, 13), None, (28, 13), True),
    ("tf85b_sognefjord_B", "L2612", 8, (26, 12), None, None, True),
    ("tf85b_sognefjord_B", "L2610", 8, (26, 10), (21, 11), (28, 10), True),
    ("fab90b_tjorn_B", "ms0", 4, None, None, None, False),
    ("fab90b_tjorn_B", "L1314", 4, (13, 14), None, None, False),
    ("fab90b_tjorn_B", "L1316", 4, (13, 16), None, None, False),
    ("fab90b_tjorn_B", "L1215", 4, (12, 15), None, None, False),
    ("fab90b_tjorn_B", "L1216", 4, (12, 16), None, None, False),
    ("tf84_samso_A", "L911", 8, (9, 11), None, None, True),
    ("tf84_samso_A", "L912", 8, (9, 12), None, None, True),
    ("tf84_samso_A", "L1010", 8, (10, 10), None, None, True),
    ("tf78s_samso_A", "L911", 8, (9, 11), None, None, True),
    ("tf78s_samso_A", "L1010", 8, (10, 10), None, None, True),
]


def shift(sc, R, T, L2, spk, saw):
    sc = copy.deepcopy(sc)
    sc["mineaware"] = True
    if saw:
        sc["spikeaware"] = True
    th = [t for t in sc["throws"] if t[0] == R]
    assert len(th) == 1, th
    t = th[0]
    L0 = (t[1], t[2])
    old = (t[5], t[6])
    if T is None:
        return sc
    if L2 is not None:
        assert abs(L2[0] - t[3]) + abs(L2[1] - t[4]) == 1, (L2, t)
        t[1], t[2] = L2
    L = (t[1], t[2])
    assert (L[0] - T[0]) ** 2 + (L[1] - T[1]) ** 2 <= 26, (L, T)
    t[5], t[6] = T
    hit = 0
    for b in sc["bots"]:
        st = b["steps"]
        for i, s in enumerate(st):
            if s[0] == R and s[1] == "throw" and (s[2], s[3]) == old:
                s[2], s[3] = T
                hit += 1
                if L2 is not None:
                    for s2 in st:
                        if s2[0] in (R - 1, R, R + 1) and s2[1] in ("build", "destroy") and \
                                tuple(s2[3:5] if s2[1] == "build" else s2[2:4]) == L0:
                            if s2[1] == "build":
                                s2[3], s2[4] = L
                            else:
                                s2[2], s2[3] = L
                if spk is not None:
                    for s2 in st[i + 1:]:
                        if s2[1] == "build" and s2[2] == "spike":
                            s2[3], s2[4] = spk
                            break
                # a scripted move onto the old landing tile right after the throw would walk back; drop such moves
                # before the first build
                for s2 in list(st[i + 1:]):
                    if s2[1] == "build":
                        break
                    if s2[1] == "move" and (s2[2], s2[3]) == old:
                        st.remove(s2)
    assert hit == 1, hit
    if L2 is not None:
        for e in sc.get("lsd", []):
            if (e[2], e[3]) == L0 and abs(e[0] - (R - 1)) <= 1:
                e[2], e[3] = L
    return sc


def main():
    od = os.path.join(HERE, "puppets")
    os.makedirs(od, exist_ok=True)
    for base, tag, R, T, L2, spk, saw in SHIFTS:
        sc = json.loads(gzip.open(os.path.join(ROOT, SRC[base], base + ".json.gz")).read())
        s2 = shift(sc, R, T, L2, spk, saw)
        s2["src"] = "%s %s (v140 shift: land %s r%d%s%s)" % (sc.get("src"), tag, T, R, " from %s" % (L2,) if L2 else "",
                                                             " first spike %s" % (spk,) if spk else "")
        parts = base.split("_")
        slug = "%s%s_%s" % (parts[0], tag.lower(), "_".join(parts[1:]))
        with gzip.open(os.path.join(od, slug + ".json.gz"), "wt") as f:
            json.dump(s2, f, separators=(",", ":"))
        print(slug, s2["src"])


if __name__ == "__main__":
    main()
