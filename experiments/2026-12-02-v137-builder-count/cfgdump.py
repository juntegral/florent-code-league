"""v137: the active entry's builder-count settings on every MAPCFG key (map or map@seat).

Usage: python3 -I cfgdump.py [BOT_DIR]   (default bots/v15)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "bots", "v15"))
from params import as_cfg  # noqa: E402
from entries import V75, MARK, MAPCFG  # noqa: E402

KEYS = [("bots", "n_open"), ("bots", "n_max"), ("bots", "lean"), ("bots", "respawn"), ("bots", "cull_idle"),
        ("bots", "siege"), ("medic", "on"), ("lam", "on"), ("lam", "tier"), ("lam", "hold_all"), ("lam", "size"), ("lam", "gate"),
        ("race", "sched"), ("race", "adopt")]


def row(name, cfg):
    out = []
    for s, k in KEYS:
        try:
            out.append("%s.%s=%r" % (s, k, cfg[s][k]))
        except KeyError:
            out.append("%s.%s=?" % (s, k))
    print(name, " ".join(out))


row("BASE", as_cfg(V75, MARK))
for name in sorted(MAPCFG):
    lay = (MAPCFG.get(name.split("@")[0], {}), MAPCFG[name]) if "@" in name else (MAPCFG[name],)
    try:
        row(name, as_cfg(V75, MARK, *lay))
    except Exception as e:  # noqa: BLE001
        print(name, "BAD", e)
