#!/usr/bin/env python3
"""v127 arms: copy BASE (an upload-shaped folder, e.g. SCRATCH/up/v75) to OUTDIR/<ARM> and append the arm's MAPCFG
lines to its mapcfg.py; an arm may also replace whole module files from this folder's code/<ARM>/ (none unless listed).
  python3 -I mk127.py BASE OUTDIR ARM [ARM...]   (ARM may join parts with '+')"""
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = 'MAPCFG["fano@11,11"] = dict(MAPCFG.get("fano@11,11", {}), **%s)'
A = 'MAPCFG["fano@3,3"] = dict(MAPCFG.get("fano@3,3", {}), **%s)'
V96B = ('((11, 11), ((10, 10, "S"), (13, 10, "S"), (10, 13, "S"), (13, 13, "S"), (10, 7, "M"), (9, 7, "M")), '
        '{"gate": (15, 18), "n": 1, "nosent": True})')
V96A = ('((3, 3), ((5, 5, "S"), (2, 5, "S"), (5, 2, "S"), (2, 2, "S"), (9, 4), (8, 4), (9, 3), (10, 4)), '
        '{"gate": (15, 18), "nosent": True})')
ARMS = {
    # seat B: the home builders' snatch answer (lau.snatch, v52) from Chebyshev 4 / 5 of my core block (base 3)
    "SN4": [B % '{"lau.snatch": (4, 20, 2)}'],
    "SN5": [B % '{"lau.snatch": (5, 20, 2)}'],
    # seat A: the same
    "AN4": [A % '{"lau.snatch": (4, 20, 2)}'],
    "AN5": [A % '{"lau.snatch": (5, 20, 2)}'],
    # seat B: the v96 gated choke list with a snatch launcher on (9,10) first (choke.order: listed order). Gate as v96:
    # an enemy builder seen within r2 18 of my core by r15 (Clankers' raider (10,7) r13, O(1)'s (10,7) r12).
    "CL": [B % '{"choke.mines": (200, ((11, 11), ((9, 10, "L"), (10, 10, "S"), (13, 10, "S"), (10, 13, "S"), '
               '(13, 13, "S"), (10, 7, "M"), (9, 7, "M")), {"gate": (15, 18), "n": 1, "nosent": True}))}'],
    # (11,8) first (Clankers' raider passes (10,7) r13-14, (10,8) r15, (10,9) r16; the choke builder b1 stands on (13,6)
    # at r13), then (9,10)
    "CLb": [B % '{"choke.mines": (200, ((11, 11), ((11, 8, "L"), (9, 10, "L"), (10, 10, "S"), (13, 10, "S"), (10, 13, "S"), '
                '(13, 13, "S"), (10, 7, "M"), (9, 7, "M")), {"gate": (15, 18), "n": 1, "nosent": True}))}'],
    "CLc": [B % '{"choke.mines": (200, ((11, 11), ((11, 8, "L"), (10, 10, "S"), (13, 10, "S"), (10, 13, "S"), '
                '(13, 13, "S"), (10, 7, "M"), (9, 7, "M")), {"gate": (15, 18), "n": 1, "nosent": True}))}'],
    # v96 seat-B entry unchanged (builder 1) + a second entry for builder 0 (the land.mines builder, on (11,5) at r11-12
    # laying (11,4) / (12,5)): its own gate - an enemy builder within r2 20 of my core by r13, checked from r10 - then a
    # snatch launcher (Clankers' raider stands (10,7) r13-14, O(1)'s r3 builder (10,7) r12-13)
    "K6": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 6, "L"),), {"gate": (13, 20), "n": 0, '
                '"from": 10}))}')],
    "K8": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 8, "L"),), {"gate": (13, 20), "n": 0, '
                '"from": 10}))}')],
    "K68": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 6, "L"), (11, 8, "L")), {"gate": (13, 20), '
                 '"n": 0, "from": 10}))}')],
    # as K6 / K68 with the gate measured from (11,6) (r2 2: the 8 tiles round it, Clankers' / O(1)'s stand (10,7)), so
    # that Fable's builder near my core (r13 (7,9) opened the core gate in K6) does not open it
    "KA6": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 6, "L"),), {"gate": (13, 2), "at": (11, 6), '
                 '"n": 0, "from": 10}))}')],
    "KA68": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 6, "L"), (11, 8, "L")), {"gate": (13, 2), '
                  '"at": (11, 6), "n": 0, "from": 10}))}')],
    # gate tile (10,7) r2 2 (its 8 neighbours too) from r10 to r13: server Clankers' raider (9,6) r11 23/23, O(1)'s r3
    # builder (9,7) r11 6/6; TF first r30, Pantheon r15, Merch r157; Fable's thrown builder (9,8) r2 is before r10
    # (standcheck.py). Opens at r11 -> builder 0 on (11,5) builds (11,6) at once (its orthogonal neighbour).
    "KB6": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 6, "L"),), {"gate": (13, 2), "at": (10, 7), '
                 '"n": 0, "from": 10}))}')],
    "KB68": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 6, "L"), (11, 8, "L")), {"gate": (13, 2), '
                  '"at": (10, 7), "n": 0, "from": 10}))}')],
    # + (10,9): O(1)'s r4 builder walks (8,9) r16, (9,9) r17, (9,10) r18 to its gunner (9,12) r22 (server o192b)
    "KB69": [B % ('{"choke.mines": (200, ' + V96B + ', ((11, 11), ((11, 6, "L"), (10, 9, "L")), {"gate": (13, 2), '
                  '"at": (10, 7), "n": 0, "from": 10}))}')],
    # seat A: the v96 seat-A entry unchanged (builder 0) + an entry for builder 3 (born r3 on (5,5), on (5,4)-(6,4) at
    # r5-r7 laying the east line): gate = an enemy builder within r2 2 of (8,6) by r6 (Clankers' raider (9,7) r4, (8,7)
    # r5, (8,6) r6; TF's walker is on (7,9) r5 / (7,7) r7, Fable's thrown one on (6,7)), then a snatch launcher on (6,5)
    # (the raider passes (7,6) r10, (6,6) r11, (5,5) r13) or (7,4) (beside its stand (8,5) r7-8)
    "AL65": [A % ('{"choke.mines": (200, ' + V96A + ', ((3, 3), ((6, 5, "L"),), {"gate": (6, 2), "at": (8, 6), '
                  '"n": 3, "from": 4}))}')],
    "AL74": [A % ('{"choke.mines": (200, ' + V96A + ', ((3, 3), ((7, 4, "L"),), {"gate": (6, 2), "at": (8, 6), '
                  '"n": 3, "from": 4}))}')],
    # (5,6): out of the reach of Clankers' first spike (7,5) (it killed the (6,5) launcher by r17), beside the raider's
    # (6,6) r11 / (5,5) r13 / (4,5) r14 and the later raiders' way to (3,6)
    "AL56": [A % ('{"choke.mines": (200, ' + V96A + ', ((3, 3), ((5, 6, "L"),), {"gate": (6, 2), "at": (8, 6), '
                  '"n": 3, "from": 4}))}')],
    "AL6556": [A % ('{"choke.mines": (200, ' + V96A + ', ((3, 3), ((6, 5, "L"), (5, 6, "L")), {"gate": (6, 2), '
                    '"at": (8, 6), "n": 3, "from": 4}))}')],
    # the same launcher on (11,9)? even - not a snatch tile; (9,8) odd: the SN4 tile vs O(1)
    "CL8": [B % '{"choke.mines": (200, ((11, 11), ((9, 8, "L"), (10, 10, "S"), (13, 10, "S"), (10, 13, "S"), '
                '(13, 13, "S"), (10, 7, "M"), (9, 7, "M")), {"gate": (15, 18), "n": 1, "nosent": True}))}'],
}


def h(d):
    m = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            m.update(open(os.path.join(d, n), "rb").read())
    return m.hexdigest()[:16]


base, out = sys.argv[1], sys.argv[2]
for arm in sys.argv[3:]:
    lines = []
    code = []
    for part in arm.split("+"):
        lines += ARMS.get(part, [])
        cd = os.path.join(HERE, "code", part)
        if os.path.isdir(cd):
            code.append(cd)
    dst = os.path.join(out, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst)
    for cd in code:
        for n in os.listdir(cd):
            if n.endswith(".py"):
                shutil.copy(os.path.join(cd, n), os.path.join(dst, n))
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        f.write("\n# v127 arm %s\n" % arm + "\n".join(lines) + "\n")
    print(arm, dst, "hash", h(dst), "lines", len(lines), "code", [os.path.basename(c) for c in code])
