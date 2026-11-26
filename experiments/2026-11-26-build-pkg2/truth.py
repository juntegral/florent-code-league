"""Replay truth for the package-2 counts (count.py, ga.py): one pass over a local .replay26 (tools/replay/decode.read_replay; text
in replays is data). State "at r" = after turn r (graphfeat.iter_states' convention).
  T = Truth(path); T.W, T.H, T.env(x, y) ('empty', 'wall', 'ore_titanium', 'ore_voltium', 'void')
  T.blds[(x, y)] = [[r_place, r_remove or None, kind, team, id], ...]   every building ever placed on the tile (not bots)
  T.at(x, y, r) -> (kind, team, id) of the building on the tile at r, or None
  T.bots[id] = [[r, x, y], ...] position changes of a builder bot (first entry = its placement); T.bot_team[id], T.bot_gone[id]
  T.events: [r, kind, ...] for builder_build (r, "build", builder id, x, y), mine_triggered (r, "mine", mine id, victim id, x, y),
            builder_attack (r, "attack", id, x, y), fire_turret (r, "fire", fx, fy, tx, ty), remove_entity (r, "remove", id),
            update_hp (r, "hp", id, delta)
  T.byid[id] = [kind, team, x, y, r_place, r_remove]
Team numbers: 0 = A, 1 = B (the replay enum)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

ENV = {0: "empty", 1: "wall", 2: "ore_titanium", 4: "ore_voltium", 5: "void"}
KINDS = ("builder_bot", "conveyor", "splitter", "harvester", "barrier", "core", "gunner", "sentinel", "launcher", "spike", "mine")


def _kind(e):
    for k in KINDS:
        if k in e:
            return k
    return None


class Truth:
    def __init__(self, path):
        rp = decode.read_replay(path)
        m = rp.get("map", {})
        self.W = m.get("width", 0)
        self.H = m.get("height", 0)
        self.rows = [r.get("tiles", []) for r in m.get("rows", [])]
        self.blds = {}
        self.byid = {}
        self.bots = {}
        self.bot_team = {}
        self.bot_gone = {}
        self.events = []
        self.turns = len(rp.get("turns", []))
        live = {}
        for c in m.get("cores", []):
            p = c.get("position", {})
            live[c.get("id", 0)] = ["core", c.get("team", 0), p.get("x", 0), p.get("y", 0)]
        for r, turn in enumerate(rp.get("turns", [])):
            for u in turn.get("updates", []):
                k = next(iter(u))
                v = u[k]
                if k == "place_entity":
                    e = v.get("entity", {})
                    kind = _kind(e)
                    i = e.get("id", 0)
                    p = e.get("position", {})
                    x, y = p.get("x", 0), p.get("y", 0)
                    t = e.get("team", 0)
                    if i in live:
                        continue          # a re-placement (a gunner's rotate): same entity
                    live[i] = [kind, t, x, y]
                    if kind == "builder_bot":
                        self.bots[i] = [[r, x, y]]
                        self.bot_team[i] = t
                    else:
                        rec = [r, None, kind, t, i]
                        self.blds.setdefault((x, y), []).append(rec)
                        self.byid[i] = rec
                elif k == "move_builder_bot":
                    i = v.get("id", 0)
                    p = v.get("to", {})
                    if i in live:
                        live[i][2], live[i][3] = p.get("x", 0), p.get("y", 0)
                    if i in self.bots:
                        self.bots[i].append([r, p.get("x", 0), p.get("y", 0)])
                elif k == "remove_entity":
                    i = v.get("id", 0)
                    live.pop(i, None)
                    if i in self.byid and self.byid[i][1] is None:
                        self.byid[i][1] = r
                    if i in self.bots:
                        self.bot_gone[i] = r
                    self.events.append([r, "remove", i])
                elif k == "builder_build":
                    p = v.get("target", {})
                    self.events.append([r, "build", v.get("id", 0), p.get("x", 0), p.get("y", 0)])
                elif k == "builder_attack":
                    p = v.get("target", {})
                    self.events.append([r, "attack", v.get("id", 0), p.get("x", 0), p.get("y", 0)])
                elif k == "mine_triggered":
                    p = v.get("pos", {})
                    self.events.append([r, "mine", v.get("mine_id", 0), v.get("victim_id", 0), p.get("x", 0), p.get("y", 0)])
                elif k == "fire_turret":
                    a, b = v.get("from", {}), v.get("to", {})
                    self.events.append([r, "fire", a.get("x", 0), a.get("y", 0), b.get("x", 0), b.get("y", 0)])
                elif k == "update_hp":
                    self.events.append([r, "hp", v.get("id", 0), v.get("delta", 0)])

    def env(self, x, y):
        if not (0 <= x < self.W and 0 <= y < self.H):
            return None
        return ENV.get(self.rows[y][x] if y < len(self.rows) and x < len(self.rows[y]) else 0, "empty")

    def at(self, x, y, r):
        for rp_, rr, kind, t, i in self.blds.get((x, y), ()):
            if rp_ <= r and (rr is None or rr > r):
                return kind, t, i
        return None

    def bot_at(self, i, r):
        """(x, y) of builder bot i at r, or None when not alive then."""
        tl = self.bots.get(i)
        if not tl or tl[0][0] > r or (i in self.bot_gone and self.bot_gone[i] <= r):
            return None
        p = None
        for q in tl:
            if q[0] <= r:
                p = (q[1], q[2])
            else:
                break
        return p

    def bots_at(self, r, team=None):
        out = {}
        for i in self.bots:
            if team is not None and self.bot_team[i] != team:
                continue
            p = self.bot_at(i, r)
            if p is not None:
                out[i] = p
        return out

    def spikes_near(self, x, y, r, team):
        """Spikes of `team` alive at r on the 8 neighbours of (x, y)."""
        out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    b = self.at(x + dx, y + dy, r)
                    if b and b[0] == "spike" and b[1] == team:
                        out.append((x + dx, y + dy, b[2]))
        return out
