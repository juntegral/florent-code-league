"""v116 arms (docs/build-v116-ti-hoard-2026-12-01.md): copies of the base upload folder with MAPCFG lines appended.
  python3 -I experiments/2026-12-01-v116-ti-hoard/mk116.py BASE_FOLDER OUT_PARENT ARM [--write]
BASE_FOLDER: an mkup.py v75 folder (bots/v15 with defense.far_walk, off). --write appends the arm's lines to
bots/v15/mapcfg.py instead (the adopted arm)."""
import os, shutil, sys

ARMS = {
    # tjorn seat B only (core (17,13)): the cell of the hoard (docs 1)
    "F": 'MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"defense.far_walk": True})\n',
    # tjorn seat B, enemy spike targets only
    "FS": 'MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"defense.far_walk": ("s", 0, 0)})\n',
    # + the stock keeps two sentinels and two builders (the base's strike answer in the mirror, doc 3)
    "FSR": 'MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"defense.far_walk": ("s", 2, 2)})\n',
}
HEAD = ("\n# v116 arm %s (experiments/2026-12-01-v116-ti-hoard/mk116.py, docs/build-v116-ti-hoard-2026-12-01.md)\n")


def main():
    base, outp, arm = sys.argv[1], sys.argv[2], sys.argv[3]
    text = HEAD % arm + ARMS[arm]
    if "--write" in sys.argv:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bots", "v15", "mapcfg.py")
        open(p, "a").write(text)
        print("appended to", os.path.abspath(p))
        return
    dst = os.path.join(outp, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst)
    open(os.path.join(dst, "mapcfg.py"), "a").write(text)
    print(dst)


if __name__ == "__main__":
    main()
