#!/usr/bin/env python3
"""Frames of the on and off branch runs (tools/replay/render.py) for every switch that fired and whose off branch diverges from
the on run: rounds = divergence round D (first round the two runs differ), first fire round F, F+5, F+15, F+30 (clamped to the
shorter run), one strip PNG per run in frames/<gid8>_g<n>_<switch>_<on|off>.png.
  python3 -I experiments/2026-11-22-switch-diag/frames_diag.py [--sel selection.json ...] [--hold-d3-only]
Writes frames_index.json. Only failed commands print an EXIT line."""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sel", nargs="*", default=["selection.json"])
    ap.add_argument("--hold-d3-only", action="store_true", help="skip games where only line.duel2 fired")
    a = ap.parse_args()
    keep = set()
    for f in a.sel:
        for s in json.load(open(os.path.join(HERE, f))):
            keep.add("%s_game_%d" % (s["match_id"], s["n"]))
    idx = {}
    ip = os.path.join(HERE, "frames_index.json")
    if os.path.exists(ip):
        idx = json.load(open(ip))
    os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)
    for gid in sorted(keep):
        p = os.path.join(HERE, "results", gid + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        for sw, b in (d.get("branches") or {}).items():
            if "error" in b or b.get("diverge_on_off") is None:
                continue
            if a.hold_d3_only and sw == "line.duel2" and not any(k != "line.duel2" for k in d["branches"]):
                continue
            D, F = b["diverge_on_off"], b["first_fire"]
            nmax = min(b["on"]["cp"]["end"]["r"], b["off"]["cp"]["end"]["r"])
            rs = sorted(set(min(r, nmax) for r in (D, F, F + 5, F + 15, F + 30)))
            for tag, loc in (("on", b["loc_on"]), ("off", b["loc_off"])):
                out = os.path.join(HERE, "frames", "%s_g%d_%s_%s.png" % (gid[:8], d["sel"]["n"], sw.replace(".", "_"), tag))
                cmd = [sys.executable, "-I", os.path.join(ROOT, "tools", "replay", "render.py"), loc, "--rounds",
                       ",".join(map(str, rs)), "--out", out]
                pr = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
                if pr.returncode != 0:
                    print("EXIT %d %s\n%s" % (pr.returncode, " ".join(cmd[2:]), pr.stderr[-300:]), flush=True)
                    continue
                idx.setdefault(gid, {}).setdefault(sw, {})[tag] = {"png": os.path.relpath(out, ROOT), "rounds": rs}
    json.dump(idx, open(ip, "w"), indent=1)
    print("frames for %d games" % len(idx))


if __name__ == "__main__":
    main()
