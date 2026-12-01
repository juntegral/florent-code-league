"""siege-tle: the shared per-turn BFS (bots/v15/throwraid.py step_to) gives the same answer as the pre-fix step_to
(throwraid_before.py = git HEAD 1e65bb99 copy) on random boards, several step_to calls per turn with random goal sets
(reachable, unreachable, walled pockets, beyond BFS_CAP). The answer compared: the return value and the direction moved.
  .venv/bin/python experiments/2026-12-01-siege-tle/test_bfs_equiv.py [N]"""
import importlib.util, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
from fcode import Position, EntityType  # noqa: E402
import throwraid as NEW  # noqa: E402
spec = importlib.util.spec_from_file_location("throwraid_before", os.path.join(HERE, "throwraid_before.py"))
OLD = importlib.util.module_from_spec(spec); spec.loader.exec_module(OLD)


class Env:
    def __init__(self, name):
        self.name = name


class CT:
    """A fake controller: W x H board of EMPTY / WALL tiles, enemy buildings (impassable), my conveyors (passable),
    other builders; vision = Chebyshev radius around me (unseen tiles count as passable, as in passable())."""
    def __init__(self, rng, W, H):
        self.W, self.H = W, H
        self.rnd = 0
        self.wall = {(x, y) for x in range(W) for y in range(H) if rng.random() < rng.choice((0.1, 0.25, 0.4))}
        self.bld = {}
        for x in range(W):
            for y in range(H):
                if (x, y) not in self.wall and rng.random() < 0.08:
                    self.bld[(x, y)] = rng.choice(((EntityType.CONVEYOR, 1), (EntityType.SPIKE, 2), (EntityType.MINE, 1),
                                                   (EntityType.MINE, 2), (EntityType.BARRIER, 1)))
        self.bots = {(rng.randrange(W), rng.randrange(H)) for _ in range(rng.randint(0, 6))}
        free = [(x, y) for x in range(W) for y in range(H) if (x, y) not in self.wall and (x, y) not in self.bld]
        self.me = rng.choice(free)
        self.vis = rng.choice((3, 5, 8, 99))
        self.moved = []

    def get_position(self):
        return Position(*self.me)

    def get_move_cooldown(self):
        return 0

    def get_current_round(self):
        return self.rnd

    def get_map_width(self):
        return self.W

    def get_map_height(self):
        return self.H

    def is_in_vision(self, p):
        return max(abs(p.x - self.me[0]), abs(p.y - self.me[1])) <= self.vis

    def get_tile_builder_bot_id(self, p):
        return 7 if (p.x, p.y) in self.bots or (p.x, p.y) == self.me else None

    def get_tile_env(self, p):
        return Env("WALL" if (p.x, p.y) in self.wall else "EMPTY")

    def get_tile_building_id(self, p):
        return (p.x * 1000 + p.y) if (p.x, p.y) in self.bld else None

    def get_entity_type(self, bid=None):
        return self.bld[(bid // 1000, bid % 1000)][0]

    def get_team(self, bid=None):
        return 1 if bid is None else self.bld[(bid // 1000, bid % 1000)][1]

    def can_move(self, d):
        self.moved.append(str(d))
        return False        # never move: the turn's later calls see the same board (worst case for sharing)


class R:
    pass


def mk(mod, E):
    r = mod.Raider.__new__(mod.Raider)
    r.E = E
    return r


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    rng = random.Random(107)
    calls = diff = nopath = 0
    for t in range(n):
        W, H = rng.choice(((12, 12), (30, 30), (40, 40), (60, 60)))
        ct = CT(rng, W, H)
        E = (rng.randrange(W - 1), rng.randrange(H - 1))
        a, b = mk(OLD, E), mk(NEW, E)
        for rd in range(rng.randint(1, 3)):         # rounds: the shared tree must not leak across rounds
            ct.rnd = rd
            if rd and rng.random() < 0.5:
                free = [(x, y) for x in range(W) for y in range(H) if (x, y) not in ct.wall and (x, y) not in ct.bld]
                ct.me = rng.choice(free)
            for k in range(rng.randint(1, 8)):      # several step_to calls in one turn
                goals = {(rng.randrange(W), rng.randrange(H)) for _ in range(rng.randint(1, 6))}
                if rng.random() < 0.2:              # a walled pocket goal
                    goals |= {g for g in ct.wall}
                ct.moved = []
                ra = a.step_to(ct, goals); ma = list(ct.moved)
                ct.moved = []
                rb = b.step_to(ct, goals); mb = list(ct.moved)
                calls += 1
                nopath += ra == "nopath"
                if (ra, ma) != (rb, mb):
                    diff += 1
                    if diff <= 5:
                        print("DIFF", t, rd, k, ra, ma, rb, mb)
    print("boards %d calls %d nopath %d diff %d" % (n, calls, nopath, diff))
    sys.exit(1 if diff else 0)


if __name__ == "__main__":
    main()
