"""Upload-shaped folders of a bots/v15 tree for the local reruns (scratch, outside the repo): every bots/v15/*.py of the
tree except the files the argument-8 upload folders left out (diag_placebo.py, main_ship3d_mark.py, ref_A.py, ref_C.py),
and main.py taken from the argument-8 folder of the same name (scratch up15/<name>/main.py: SHIP3D [+ HOLD | RING] +
MARK [+ debug.log for *_log]). With --diag, the DIAG event lines of this build's diagnosis are added (builder.py only,
events only; experiments/2026-11-25-build-c1b1/README.md).
  python3 -I experiments/2026-11-25-build-c1b1/mkfolders.py TREE/bots/v15 OUTDIR [--diag]"""
import os, shutil, sys
UP = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/up15"
SKIP = {"diag_placebo.py", "main_ship3d_mark.py", "ref_A.py", "ref_C.py"}
DIAG = [
    ('''        if in_squad and self.squadc.turn(ct, r, phase, self.sq):
            pass
''', '''        _hd = self.ld is not None and self.ld.get("hold")
        if in_squad and self.squadc.turn(ct, r, phase, self.sq):
            _hd and self.ev("DIAG holdturn squad")
'''),
    ('''                dec_line.builder_respond(self, ct, r):
            pass        # line.hold, build fix''', '''                dec_line.builder_respond(self, ct, r):
            _hd and self.ev("DIAG holdturn holdfirst did=%s" % self.did)        # line.hold, build fix'''),
    ('''        elif not in_squad and defend.defend(self, ct, r):
            pass''', '''        elif not in_squad and defend.defend(self, ct, r):
            _hd and self.ev("DIAG holdturn defend did=%s" % self.did)'''),
    ('''        elif not in_squad and spikes.home_clear(self, ct, r):
            pass''', '''        elif not in_squad and spikes.home_clear(self, ct, r):
            _hd and self.ev("DIAG holdturn home_clear did=%s" % self.did)'''),
    ('''        elif self.emergency(ct):
''', '''        elif self.emergency(ct):
            _hd and self.ev("DIAG holdturn emergency")
'''),
    ('''        elif self.ld_on and not in_squad and not self.eco and dec_line.builder_respond(self, ct, r):
            pass''', '''        elif self.ld_on and not in_squad and not self.eco and dec_line.builder_respond(self, ct, r):
            _hd and self.ev("DIAG holdturn respond did=%s" % self.did)'''),
]

src, out = sys.argv[1], sys.argv[2]
diag = "--diag" in sys.argv
for name in ("ship3d", "ship3d_hold", "ship3d_ring", "ship3d_hold_log", "ship3d_ring_log"):
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for f in sorted(os.listdir(src)):
        if f.endswith(".py") and f not in SKIP:
            shutil.copy(os.path.join(src, f), os.path.join(d, f))
    shutil.copy(os.path.join(UP, name, "main.py"), os.path.join(d, "main.py"))
    if diag and name.endswith("_log"):
        p = os.path.join(d, "builder.py")
        s = open(p).read()
        for a, b in DIAG:
            assert a in s, a[:60]
            s = s.replace(a, b, 1)
        open(p, "w").write(s)
    print("wrote", d)
