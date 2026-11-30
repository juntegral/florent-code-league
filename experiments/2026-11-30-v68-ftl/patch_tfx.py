"""One-off: made tfx68_main.py and mkproxy68.py from the v64 copies (SL sentinel sequences, lofoten spots).
  python3 -I patch_tfx.py   (run in this folder; already applied — kept as the record of the change)"""
p = 'tfx68_main.py'
s = open(p).read()
s = s.replace('"""TFX: a local test opponent', '"""TFX (v68 copy, experiments/2026-11-30-v68-ftl/): + SL, the sentinel tiles TF took one after another in our server losses\n(fano / tjorn / lofoten, v46-v49 decoded by losses.py / timeline.py): when a sentinel dies (or its tile is taken) the builder\ngoes to the next SL tile before the nearest-reach fallback; facing = the first direction whose line reaches the enemy core.\n\nTFX: a local test opponent', 1)
old = '''            if CFG.get("fallback", True):
                self.T, self.D = S0, getattr(Direction, CFG["D"])
        if not self.free_target(ct, self.T):'''
new = '''            if CFG.get("fallback", True):
                self.T, self.D = S0, getattr(Direction, CFG["D"])
            if self.next_sl(ct):
                self.say("next r%d to=%d,%d" % (r, self.T[0], self.T[1]))
        if not self.free_target(ct, self.T) and self.next_sl(ct):
            self.say("next r%d to=%d,%d" % (r, self.T[0], self.T[1]))
            T = Position(self.T[0], self.T[1])
        if not self.free_target(ct, self.T):'''
assert old in s
s = s.replace(old, new)
old2 = '''    def fallback(self, ct):'''
new2 = '''    def next_sl(self, ct):
        W, H = ct.get_map_width(), ct.get_map_height()
        sl = CFG.get("SL") or []
        while getattr(self, "sli", 0) < len(sl):
            t = tuple(sl[getattr(self, "sli", 0)])
            self.sli = getattr(self, "sli", 0) + 1
            d = facing_for(t, W, H)
            if d is not None and self.free_target(ct, t):
                self.T, self.D = t, d
                return True
        return False

    def fallback(self, ct):'''
s = s.replace(old2, new2, 1)
open(p, 'w').write(s)
p = 'mkproxy68.py'
s = open(p).read()
s = s.replace('"samso": ((3, 5), (21, 19))}', '"samso": ((3, 5), (21, 19)), "lofoten": ((1, 1), (25, 25))}')
s = s.replace('("samso", "A"): 47, ("samso", "B"): 47}', '("samso", "A"): 47, ("samso", "B"): 47, ("lofoten", "A"): 0, ("lofoten", "B"): 0}')
old3 = '''         ("samso", "B"): ((8, 1), "SOUTHWEST"), ("samso", "A"): ((17, 16), "SOUTHEAST")}'''
assert old3 in s
s = s.replace(old3, '''         ("samso", "B"): ((8, 1), "SOUTHWEST"), ("samso", "A"): ((17, 16), "SOUTHEAST"),
         ("lofoten", "A"): ((23, 22), "SOUTHEAST"), ("lofoten", "B"): ((2, 4), "NORTH")}
# v68: TF's later sentinel tiles in our server losses (losses.py / timeline.py; the other seat mirrors where only one seat
# was seen: fano point (15-x, 15-y), tjorn x -> 21-x, lofoten (27-x, 27-y)). Tried in order after S dies.
SL = {("fano", "A"): ((11, 6), (15, 7), (13, 11), (14, 15), (11, 15), (7, 12)),
      ("fano", "B"): ((4, 9), (3, 8), (0, 8), (2, 4), (4, 0), (8, 3)),
      ("tjorn", "A"): ((18, 8), (21, 9), (12, 9), (17, 8), (21, 14)),
      ("tjorn", "B"): ((3, 8), (0, 9), (9, 9), (4, 8), (0, 14)),
      ("lofoten", "A"): ((22, 23), (21, 24)), ("lofoten", "B"): ((5, 4), (6, 3))}''')
s = s.replace('shutil.copy(os.path.join(HERE, "tfx_main.py"), os.path.join(dst, "main.py"))',
              'shutil.copy(os.path.join(HERE, "tfx68_main.py"), os.path.join(dst, "main.py"))')
assert '"retries": 3,' in s
s = s.replace('"retries": 3,', '"retries": 3 + len(SL.get((m, seat), ())), "SL": SL.get((m, seat), ()),')
s = s.replace('for (m, seat), (S, D) in sorted(SPOTS.items()):',
              'for (m, seat), (S, D) in sorted(SPOTS.items()):\n    if m not in ("fano", "tjorn", "lofoten"):\n        continue')
open(p, 'w').write(s)
print("ok")
