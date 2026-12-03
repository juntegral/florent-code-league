import json, os
from fcode import Direction, EntityType, Position
DIRS = ["NORTH","NORTHEAST","EAST","SOUTHEAST","SOUTH","SOUTHWEST","WEST","NORTHWEST"]
done = [False]
class Player:
  def run(self, ct):
    run(ct)
def run(ct):
    if done[0] or ct.get_entity_type() != EntityType.CORE:
        return
    done[0] = True
    W, H = ct.get_map_width(), ct.get_map_height()
    c = Position(W // 2, H // 2)
    out = {}
    for t in ("GUNNER", "SENTINEL", "LAUNCHER", "SPIKE"):
        for d in DIRS:
            ts = ct.get_attackable_tiles_from(c, getattr(Direction, d), getattr(EntityType, t))
            out[t + "." + d] = sorted((p.x - c.x, p.y - c.y) for p in ts)
    with open(os.environ["DUMP_OUT"], "w") as f:
        json.dump(out, f)
    ct.resign()
