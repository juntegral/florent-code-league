"""Map identification (v57, docs/build-v57-2026-11-29.md): which rotation map this is, from what a unit knows at its first
turn, and the player whose settings are the entry's sets plus that map's override set (mapcfg.MAPCFG, imported in entries).

The bot is not told the map's name. The key is (map width, map height, our core's position); the tables are mapid_data.FP /
NAMES / DIFF, made offline by tools/mapid_build.py from maps/*.map26 (the pit put in, as the engine's board has it). Over
the 15 rotation maps and both seats only gotland and varanger share a key (36x36, the same core corners); a unit tells them
apart by the tiles it sees where the two maps differ (DIFF; the nearest is r^2 8 / 18 from the core, inside the core's
vision r^2 36). A key not in the table, or a tie no visible tile breaks -> None (the entry's own settings, the base).

Every unit identifies by itself at its first turn and builds its own unit object once, with the settings of that map: the
units do not share module state (local games: a builder never saw what the core of its team had set in this module,
check of 2026-11-29), and the store's head word has no free bits. The core uses its own position; a builder or turret the
core position of the store's head word (comms S_HEAD, written by the core every round from round 0), or our core when it
sees it.

Marks (stdout, with debug.mark): the core prints `mapid <name> r<round> key=<w>,<h>,<x>,<y> code=<terrain code>/<table>
ovr=<override keys in play>[ bad=<override sets that failed as_cfg>]` at its first turn (code: the offline terrain code of
its vision, so that a game checks the offline geometry); every other unit prints `mapid-u <name> src=<head|see|none>
r<round>` at its first turn."""
from fcode import EntityType

from comms import S_HEAD, unpack_head
from mapid_data import DIFF, FP, NAMES

_CODE = {"empty": 0, "wall": 1, "ore_titanium": 2, "ore_voltium": 4, "void": 5}


def terrain_code(ct, cx, cy):
    """tools/mapid_build.py terrain_code on the tiles the unit sees within r^2 36 of (cx, cy)."""
    s = 0
    for p in ct.get_nearby_tiles(36):
        dx = p.x - cx
        dy = p.y - cy
        if dx * dx + dy * dy > 36:
            continue
        t = _CODE.get(ct.get_tile_env(p).value, 0)
        if t:
            s = (s + ((dx + 8) * 17 + (dy + 8)) * 7 + t) % 2147483648
    return s


def name_of(ct, key):
    """The map name of key (width, height, core x, core y), None when unknown or when no visible tile breaks a tie."""
    cands = FP.get(key)
    if cands is None:
        return None
    if len(cands) == 1:
        return cands[0][1]
    d = DIFF.get(key)
    ns = NAMES.get(key)
    if not d or not ns:
        return None
    ok = [True] * len(ns)
    seen = 0
    for p in ct.get_nearby_tiles():
        cs = d.get((p.x, p.y))
        if cs is None:
            continue
        seen += 1
        t = _CODE.get(ct.get_tile_env(p).value, 0)
        for i, c in enumerate(cs):
            if c != t:
                ok[i] = False
    if seen and ok.count(True) == 1:
        return ns[ok.index(True)]
    return None


def core_key(ct):
    """(key, src) for a builder or turret: our core's position from the head word, else from sight."""
    W, H = ct.get_map_width(), ct.get_map_height()
    h = unpack_head(ct.read_store(S_HEAD))
    if h[2]:
        return (W, H, h[0], h[1]), "head"
    me = ct.get_team()
    for i in ct.get_nearby_buildings():
        if ct.get_entity_type(i) == EntityType.CORE and ct.get_team(i) == me:
            p = ct.get_position(i)
            return (W, H, p.x, p.y), "see"
    return None, "none"


RACE_MODE = 7      # head mode field value written only by a race core (race_sched.RaceCore); phase = index in NAMES[key]


def race_hint(ct, key):
    """v61: on a shared key, the name the race core of our team wrote in the head word (mode RACE_MODE), else None."""
    ns = NAMES.get(key)
    if not ns:
        return None
    h = unpack_head(ct.read_store(S_HEAD))
    if h[2] and h[7] == RACE_MODE and h[6] < len(ns):
        return ns[h[6]]
    return None


def make_map_player(make_player, as_cfg, sets, mapcfg):
    """The Player class of an entry with per-map settings: as_cfg(*sets) when the map is unknown or has no override,
    as_cfg(*sets, mapcfg[name]) on map `name`. make_player / as_cfg are passed in (botcore / params) so that this module
    stays below them."""
    base = as_cfg(*sets)
    mark = base["debug"]["mark"]
    players = {None: make_player(base)}
    bad = []
    for name in mapcfg:                 # built at import: a bad override set (unknown key, refused value) plays the base
        try:
            # v103: "<map>@<core x>,<core y>" = one seat's keys, laid on that map's set (both read at import, so a later
            # line for the map still reaches the seat's set)
            lay = (mapcfg.get(name.split("@")[0], {}), mapcfg[name]) if "@" in name else (mapcfg[name],)
            players[name] = make_player(as_cfg(*(tuple(sets) + lay)))
        except Exception:
            bad.append(name)

    def player_for(name, key=None):
        # v103: the seat's set (MAPCFG["<name>@<core x>,<core y>"]) before the map's; key is (w, h, my core x, my core y),
        # the core's own position or the head word's, so the core and every unit pick the same seat.
        if name is not None and key is not None:
            s = players.get("%s@%d,%d" % (name, key[2], key[3]))
            if s is not None:
                return s
        return players.get(name, players[None])

    class Player:
        def __init__(self):
            self.inner = None

        def run(self, ct):
            if self.inner is None:
                name = None
                try:
                    if ct.get_entity_type() == EntityType.CORE:
                        pos = ct.get_position()
                        key = (ct.get_map_width(), ct.get_map_height(), pos.x, pos.y)
                        name = name_of(ct, key)
                        if mark:
                            code = terrain_code(ct, pos.x, pos.y)
                            tab = [c for c, n in FP.get(key, ()) if n == name]
                            print("mapid %s r%d key=%d,%d,%d,%d code=%d/%s ovr=%d%s" % (
                                (name, ct.get_current_round()) + key + (code, tab[0] if tab else "-",
                                                                        len(mapcfg.get(name, ())) if name in players else 0,
                                                                        " bad=" + ",".join(bad) if bad else "")))
                    else:
                        key, src = core_key(ct)
                        name = name_of(ct, key) if key is not None else None
                        if name is None and key is not None:
                            name = race_hint(ct, key)
                            if name is not None:
                                src += "+race"
                        if mark:
                            print("mapid-u %s src=%s r%d" % (name, src, ct.get_current_round()))
                    cls = player_for(name, key)
                except Exception:
                    cls = players[None]
                self.inner = cls()
                self.inner.map_name = name    # end.dump (v74): the map's static board (enddump_data.BOARD)
            self.inner.run(ct)

    return Player
