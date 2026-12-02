"""Build a launcher-hop test arm from a v16 bot copy (scratch only; the hooks are not in bots/v16, see
docs/build-v16-2026-12-02.md 10 and experiments/2026-12-02-v16/requests.md "nav").
  python3 experiments/2026-12-02-v16/nav_arm.py BOT_COPY_DIR MODE      MODE = h1 | h3
Hooks (identity while nothing builds a launcher): builder.go(..., hop_ti=0) carries a hop in progress and calls
hop.step when hop_ti > 0; turret.turn runs hop.launcher_turn first for a launcher; comms.put_ecore keeps bits 13-31 of
slot 2 (the hop request). Raider policy (raid.py, the only caller):
  h1  hop_ti = stock - (defence share + spike + builder); a hop must save GAIN = 3 rounds        (dev 96: net -6)
  h3  as h1, each hop also counts 2 rounds (lam = price / 2), at most 2 hops per raider,
      landings on unseen tiles allowed (launcher falls back to a tile within r^2 8)            (dev 51 of 96: net -10)
The numbers were measured with hop.py as it was then: h1 with seen-only landings, neither with the sight credit
(sight_value, added after both); this script with the current hop.py rebuilds the hooks, not those exact arms."""
import sys

d, MODE = sys.argv[1], sys.argv[2]
LAMX = "max(1, ct.get_launcher_cost()) / 2.0" if MODE == "h3" else "None"


def ed(f, old, new):
    p = d + "/" + f
    s = open(p).read()
    assert s.count(old) == 1, (f, old[:60])
    s = s.replace(old, new.replace("LAMX", LAMX))
    open(p, "w").write(s)


ed("builder.py", "import log\nimport nav\n", "import hop\nimport log\nimport nav\n")
ed("builder.py", '''    def go(self, ct, goals, avoid_danger=True):
        """One step toward the nearest goal. True when a move was made."""
        if not goals:
            return False
        m = self.mem
        here = self.me(ct)
''', '''    def go(self, ct, goals, avoid_danger=True, hop_ti=0):
        """One step toward the nearest goal. True when a move was made. hop_ti > 0: launcher hops may spend up to that
        much Ti when they reach the goal sooner (hop.route); a hop in progress (mem._hop) is carried on first."""
        if not goals:
            return False
        m = self.mem
        here = self.me(ct)
        if hop_ti > 0 or getattr(m, "_hop", None) is not None:
            if hop.step(ct, m, self.board, here, goals, hop_ti, self.danger if avoid_danger else None, self.mark,
                        LAMX):
                return True
''')
ed("turret.py", "from const import D8\n", "import hop\nfrom const import D8\n")
ed("turret.py", '''    elif t == EntityType.LAUNCHER:
        _launcher(ct)''', '''    elif t == EntityType.LAUNCHER:
        if hop.launcher_turn(ct):          # nav: a requested hop of our builder (hop.py)
            return
        _launcher(ct)''')
ed("comms.py", '''    def put_ecore(self, ct, c):
        self.put(ct, S_ECORE, 1 | ((c[0] & 63) << 1) | ((c[1] & 63) << 7))''', '''    def put_ecore(self, ct, c):
        """Bits 13-31 hold the hop request (hop.py); keep them."""
        keep = self.writes.get(S_ECORE, self.words[S_ECORE]) & 0xFFFFE000
        self.put(ct, S_ECORE, keep | 1 | ((c[0] & 63) << 1) | ((c[1] & 63) << 7))''')
ed("raid.py", '''            if self.go(ct, bst):
                return (best, J_SIEGE)
            ban[best] = r + 10''', '''            if self.go(ct, bst, hop_ti=self.raid_hop_ti(ct, r)):
                return (best, J_SIEGE)
            ban[best] = r + 10''')
ed("raid.py", '''        if goals and self.go(ct, goals):
            return (here, J_SIEGE)
        return False

    def siege_role''', '''        if goals and self.go(ct, goals, hop_ti=self.raid_hop_ti(ct, r)):
            return (here, J_SIEGE)
        return False

    def raid_hop_ti(self, ct, r):
        """Ti the raider may spend on launcher hops: the stock above the defence share, one spike and one builder."""
        import hop
        if HOP_CAP and getattr(self.mem, "_nhops", 0) >= HOP_CAP:
            return 0
        try:
            keep = self.reserve(ct, r) + ct.get_spike_cost() + ct.get_builder_bot_cost()
        except Exception:
            return 0
        return hop.budget(ct, keep)

    def siege_role'''.replace("HOP_CAP", "2" if MODE == "h3" else "0"))
print("arm", MODE, "built in", d)
