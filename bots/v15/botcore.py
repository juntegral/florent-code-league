"""Player skeleton: kind dispatch, exception guard, optional CPU/error summary on stderr."""
import json
import sys

from fcode import EntityType, Team

import apron
import builder
import core_unit
import econ_rt
import enddump
import fguard
import mines
import pocket
import race_sched
import throwraid
import turret


def make_player(cfg):
    report = cfg["debug"]["report"]
    dump_on = cfg["end"]["dump"]
    trap_on = bool(cfg["apron"]["trap"])

    def _fallback(ct, adopt=None):
        """The normal unit for a race unit that leaves its order (race_sched.py); with race.adopt (adopt not None) it
        takes over what the order made (CoreUnit.adopt, Builder.adopt)."""
        if ct.get_entity_type() == EntityType.CORE:
            u = core_unit.CoreUnit(ct, cfg)
        else:
            u = builder.Builder(ct, cfg)
        if adopt is not None:
            u.adopt(ct, adopt)
        return u

    class Player:
        def __init__(self):
            self.unit = None
            self.kind = None
            self.errors = 0
            self.n = 0
            self.sum_us = 0
            self.max_us = 0
            self.max_r = -1
            self.over5 = 0
            self.over8 = 0
            self.over10 = 0
            self.interrupted = 0
            self.in_run = False
            self.last_err = ""
            self.map_name = None   # set by mapid.make_map_player (end.dump's board)
            self.dump = None       # end.dump (v74): enddump.Dumper of this unit
            self.dump_tried = False

        def run(self, ct):
            if self.in_run:
                self.interrupted += 1
            self.in_run = True
            try:
                self.turn(ct)
            except Exception as e:
                self.errors += 1
                tb = e.__traceback__
                line = tb.tb_lineno if tb is not None else 0
                while tb is not None and tb.tb_next is not None:
                    tb = tb.tb_next
                    line = tb.tb_lineno
                self.last_err = type(e).__name__ + ":" + str(e)[:80] + "@" + str(line)
                if self.unit is not None and hasattr(self.unit, "reset_soft"):
                    self.unit.reset_soft()
                if report and self.errors <= 3:
                    print("V3ERR " + self.last_err, file=sys.stderr)
            if report:
                self.account(ct)
            self.in_run = False

        def account(self, ct):
            us = ct.get_cpu_time_elapsed()
            self.n += 1
            self.sum_us += us
            if us > self.max_us:
                self.max_us = us
                self.max_r = ct.get_current_round()
            if us > 5000:
                self.over5 += 1
            if us > 8000:
                self.over8 += 1
            if us > 10000:
                self.over10 += 1
            r = ct.get_current_round()
            if r % 100 == 99 or r >= 999:
                print("V3 " + json.dumps({
                    "team": "A" if ct.get_team() == Team.A else "B", "id": ct.get_id(),
                    "type": ct.get_entity_type().value, "round": r, "n": self.n,
                    "sum_us": self.sum_us, "max_us": self.max_us, "max_r": self.max_r, "over5": self.over5,
                    "over8": self.over8, "over10": self.over10, "interrupted": self.interrupted,
                    "errors": self.errors, "last_err": self.last_err,
                    "mines_found": getattr(self.unit, "n_mines", 0),
                    "stats": getattr(self.unit, "stats", None)}), file=sys.stderr)

        def turn(self, ct):
            if self.kind is None and dump_on and ct.get_entity_type() == EntityType.BUILDER_BOT \
                    and ct.get_current_round() >= enddump.PLAN_FROM and enddump.is_dump_born(ct):
                # end.dump (v74): the core's dump spawn is a dump builder (never a race index or a normal worker)
                self.dump = enddump.make(ct, cfg, self.map_name, born=True)
                self.dump_tried = True
                if self.dump is not None:
                    self.kind = "dump"
            if self.kind is None:
                mines.configure(cfg)     # mines.raid (v95): this unit's setting for the walks without map memory
                et = ct.get_entity_type()
                # v82 (docs/build-v82-sognefjord-2026-12-01.md): a raider born on a throw.raid round and my launcher on
                # its L tile go first, so throw.raid also runs beside a race order (sognefjord); off-raid maps: unchanged
                thr = throwraid.make_unit(ct, cfg) if et != EntityType.CORE else None
                # v129 pocket.spike (pocket.py): the pocket builder and its launcher before any race unit
                pk = pocket.make_unit(ct, cfg, _fallback) if (thr is None and et != EntityType.CORE
                                                              and pocket.seat(cfg)) else None
                # v143 front.guard (fguard.py): the guard the core spawned at round R on s, before any race unit
                fg = fguard.make_unit(ct, cfg, _fallback) if (thr is None and pk is None) else None
                race = race_sched.make_unit(ct, cfg, _fallback) if (thr is None and pk is None and fg is None) else None
                own = cfg["race"]["own_rt"]
                if race is None and own and (own == 2 or self.map_name is None) and thr is None and pk is None \
                        and fg is None:
                    race = econ_rt.make_unit(ct, cfg, _fallback)    # race.own_rt: our own planner (econ_rt.py)
                if fg is not None:
                    self.unit = fg
                    self.kind = "throw"   # its own turn only (no dump, no trap wrapper)
                elif pk is not None:
                    self.unit = pk
                    self.kind = "throw"   # not a dump unit, not a turret: its own turn only
                elif thr is not None:
                    self.unit = thr      # throw.raid (v67): a raider born on a scheduled round, or my launcher on L
                    self.kind = "throw"
                elif race is not None:
                    self.unit = race
                    if et == EntityType.CORE and cfg["throw"]["raid"]:
                        self.unit = throwraid.CoreHook(race, ct, cfg)   # v82: the raider spawns beside the race core
                        self.unit.race_mark = True
                    self.kind = "race"
                elif et == EntityType.CORE:
                    self.unit = core_unit.CoreUnit(ct, cfg)
                    if cfg["throw"]["raid"]:
                        self.unit = throwraid.CoreHook(self.unit, ct, cfg)   # throw.raid (v67): the raider spawns
                    self.kind = "core"
                elif et == EntityType.BUILDER_BOT:
                    self.unit = builder.Builder(ct, cfg)
                    self.kind = "builder"
                else:
                    self.unit = turret.TurretState()
                    self.kind = "turret"
                if et == EntityType.CORE and pocket.seat(cfg):
                    self.unit = pocket.Hook(self.unit, ct, cfg)   # v129: the pocket builder spawns before the core's turn
                if et == EntityType.CORE and fguard.seat(cfg) is not None:
                    self.unit = fguard.Hook(self.unit, ct, cfg)   # v143: the front guard spawns before the core's turn
                if et == EntityType.BUILDER_BOT and self.kind in ("race", "builder") and pocket.racer(cfg):
                    self.unit = pocket.Racer(self.unit, ct, cfg, pocket.seat(cfg), _fallback)  # v129 "racer"
            if self.kind == "turret":
                turret.turret_turn(ct, self.unit, cfg)
                return
            if dump_on and self.kind != "throw" and ct.get_current_round() >= enddump.PLAN_FROM:
                if self.dump is None and not self.dump_tried:
                    self.dump_tried = True
                    self.dump = enddump.make(ct, cfg, self.map_name)
                if self.dump is not None and not self.dump.off:
                    try:
                        if self.dump.pre(ct, self.unit):
                            return
                    except Exception as e:
                        self.dump.off = True
                        if report:
                            print("V3ERR dump " + type(e).__name__ + ":" + str(e)[:80], file=sys.stderr)
            if self.kind == "dump":
                return
            if trap_on and self.kind in ("builder", "race") and ct.get_entity_type() == EntityType.BUILDER_BOT:
                ct = apron.TrapCT(ct, cfg)     # spike.trap (v136): no build that walls this builder in
            self.unit.turn(ct)
            if self.dump is not None and not self.dump.off and self.kind in ("core", "race"):
                try:
                    self.dump.post(ct, self.unit)
                except Exception as e:
                    self.dump.off = True
                    if report:
                        print("V3ERR dump " + type(e).__name__ + ":" + str(e)[:80], file=sys.stderr)

    return Player
