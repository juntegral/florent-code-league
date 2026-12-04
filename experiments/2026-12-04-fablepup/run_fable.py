#!/usr/bin/env python3
"""BOTDIR against every Fable Maximus puppet in puppets/ (mkpup_fable.py): experiments/2026-12-04-tfpup/run_tf.py with
--pupdir set to this folder's puppets/. fcode comes from ROOT/.venv, else from the main checkout's .venv (a git worktree
has none). Same arguments as run_tf.py:
  python3 -I experiments/2026-12-04-fablepup/run_fable.py BOTDIR OUTDIR [-P N] [--maps M ...] [--pups SLUG ...] [--seeds 1 ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-04-tfpup"))
import run_tf as T  # noqa: E402

if not os.path.isfile(T.FCODE):
    main_root = ROOT.split("/.claude/worktrees/")[0]
    T.FCODE = os.path.join(main_root, ".venv", "bin", "fcode")
if "--pupdir" not in sys.argv:
    sys.argv += ["--pupdir", os.path.join(HERE, "puppets")]
T.main()
