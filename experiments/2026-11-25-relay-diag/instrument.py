"""Make the print-only diagnostic copy of the v15 base upload (SHIP3D + MARK + debug.log, `up15/ship3d_log`) for the
re-lay diagnosis. Every edit only adds b.ev(...) lines (V3LOG, stderr) or prints to stderr; no decision reads what is
added. The copy lives in the scratch folder; the bot folders in the repo are not touched.
  python3 -I experiments/2026-11-25-relay-diag/instrument.py
Fidelity of the copy against the server games is checked by run.py (branch.fidelity first_divergence must be None)."""
import os, shutil, sys

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad"
SRC = os.path.join(SCR, "up15", "ship3d_log")
DST = os.path.join(SCR, "relaydiag", "bot")

EDITS = {
    "builder.py": [
        # branch label of the turn (which branch of Builder.turn used the turn), printed at the end of the turn
        ("        if in_squad and self.squadc.turn(ct, r, phase, self.sq):\n",
         "        self._br = '?'\n        if in_squad and self.squadc.turn(ct, r, phase, self.sq):\n            self._br = 'squad'\n"),
        ("        elif not in_squad and defend.defend(self, ct, r):\n",
         "        elif not in_squad and defend.defend(self, ct, r):\n            self._br = 'defend'\n"),
        ("        elif not in_squad and spikes.home_clear(self, ct, r):\n",
         "        elif not in_squad and spikes.home_clear(self, ct, r):\n            self._br = 'home_clear'\n"),
        ("        elif self.emergency(ct):\n",
         "        elif self.emergency(ct):\n            self._br = 'emergency'\n"),
        ("        elif self.ld_on and not in_squad and not self.eco and dec_line.builder_respond(self, ct, r):\n",
         "        elif self.ld_on and not in_squad and not self.eco and dec_line.builder_respond(self, ct, r):\n            self._br = 'ld'\n"),
        ("                used = self.pulse(ct, r, ctl[\"pulsers\"].index(self.num), ctl[\"pulse_on\"])\n",
         "                used = self.pulse(ct, r, ctl[\"pulsers\"].index(self.num), ctl[\"pulse_on\"])\n                self._br = 'pulse'\n"),
        ("                used = self.tiebreak(ct)\n",
         "                used = self.tiebreak(ct)\n                self._br = 'tiebreak'\n"),
        ("                t = dec_claim.pick_task(self)\n",
         "                self._br = 'explore'\n                t = dec_claim.pick_task(self)\n"),
        ("                    self.do_task(ct, t, r)\n",
         "                    self.do_task(ct, t, r)\n                    self._br = 'task'\n"),
        ("                    busy = False\n                    if self.raider",
         "                    busy = False\n                    self._br = 'idle'\n                    if self.raider"),
        ("                        busy = True             # raid.dry",
         "                        self._br = 'raid'\n                        busy = True             # raid.dry"),
        ("                        busy = True             # spike.forward",
         "                        self._br = 'forward'\n                        busy = True             # spike.forward"),
        ("                    elif self.sweep(ct, r):\n                        busy = True\n",
         "                    elif self.sweep(ct, r):\n                        self._br = 'sweep'\n                        busy = True\n"),
        ("                    elif not self.eco:\n                        self.guard(ct, r)\n",
         "                    elif not self.eco:\n                        self._br = 'guard'\n                        self.guard(ct, r)\n"),
        ("        if not self.did:\n            self.heal_adjacent(ct)\n        self.send_report(ct, r)\n        self.flush_log(ct, r)\n",
         "        if not self.did:\n            self.heal_adjacent(ct)\n"
         "        if self.logon:\n"
         "            _t = self.task\n"
         "            _l = self.ld\n"
         "            self.ev('BR %s t=%s ld=%s' % (getattr(self, '_br', '?'), '(%d,%d)' % (_t['x'], _t['y']) if _t is not None else '-',"
         " '(%d,%d,%s)' % (_l['T'] % self.W, _l['T'] // self.W, _l['src']) if _l is not None else '-'))\n"
         "            _sp = sorted(t for t, v in self.mem.eturrets.items() if v[0] == EntityType.SPIKE)\n"
         "            if _sp != getattr(self, '_rd_sp', None):\n"
         "                self._rd_sp = _sp\n"
         "                self.ev('ESP %s' % [(t % self.W, t // self.W) for t in _sp])\n"
         "        self.send_report(ct, r)\n        self.flush_log(ct, r)\n"),
    ],
    "dec_line.py": [
        # reopen_check: the same calls in the same order, plus one event per step
        ("    if not dl or not any(x[1] == 1 and x[0] in (K_CONV, K_SPLIT) for x in b.lost_now):\n        return\n"
         "    W = b.W\n    for h in list(dl):\n        if h not in mem.harv:\n            dl.discard(h)\n            continue\n"
         "        if not b.delivered(h, r):\n            dl.discard(h)\n            xy = (h % W, h // W)\n",
         "    if not dl or not any(x[1] == 1 and x[0] in (K_CONV, K_SPLIT) for x in b.lost_now):\n"
         "        if any(x[1] == 1 and x[0] in (K_CONV, K_SPLIT) for x in b.lost_now):\n"
         "            b.ev('RC nodl')\n"
         "        return\n"
         "    W = b.W\n    for h in list(dl):\n        if h not in mem.harv:\n            dl.discard(h)\n"
         "            b.ev('RC h=(%d,%d) noharv' % (h % W, h // W))\n            continue\n"
         "        b.ev('RC h=(%d,%d) d=%d' % (h % W, h // W, int(b.delivered(h, r))))\n"
         "        if not b.delivered(h, r):\n            dl.discard(h)\n            xy = (h % W, h // W)\n"
         "            b.ev('RC h=(%d,%d) cut closed=%d' % (xy[0], xy[1], int(xy in b.board_closed)))\n"),
        # rebuild: why it waits
        ("    if not adj:\n        return _walk(b, ct, r, T, (\"ldr\", T))\n    kind, dr = ld[\"was\"]\n    if not ct.can_act():\n        return True\n",
         "    if not adj:\n        b.ev('RB walk (%d,%d)' % (T % W, T // W))\n        return _walk(b, ct, r, T, (\"ldr\", T))\n"
         "    kind, dr = ld[\"was\"]\n    if not ct.can_act():\n        b.ev('RB noact')\n        return True\n"),
    ],
    "dec_claim.py": [
        # assign: why an open ore is not given this round (no free worker, a claimed ore within Manhattan 2, salvo reserve)
        ("    if not free:\n        return\n    opens = [e for e in c.ores.values() if e[\"state\"] == comms.ST_OPEN]\n",
         "    if c.cfg[\"debug\"][\"log\"]:\n"
         "        _op = sorted((e[\"x\"], e[\"y\"]) for e in c.ores.values() if e[\"state\"] == comms.ST_OPEN)\n"
         "        if _op:\n"
         "            print('RDASG r=%d free=%s busy=%s pen=%s opens=%s' % (r, free, sorted(busy), sorted(w for w, v in c.penalty.items() if v > r), _op), file=sys.stderr)\n"
         "    if not free:\n        return\n    opens = [e for e in c.ores.values() if e[\"state\"] == comms.ST_OPEN]\n"),
        ("        if any(abs(e[\"x\"] - cx) + abs(e[\"y\"] - cy) <= 2 for cx, cy in claimed) and e.get(\"contest\") != 1:\n            continue\n",
         "        if any(abs(e[\"x\"] - cx) + abs(e[\"y\"] - cy) <= 2 for cx, cy in claimed) and e.get(\"contest\") != 1:\n"
         "            if c.cfg[\"debug\"][\"log\"]:\n"
         "                print('RDASG r=%d near (%d,%d)' % (r, e[\"x\"], e[\"y\"]), file=sys.stderr)\n"
         "            continue\n"),
        ("                c.stats[\"rsv_ore_held\"] = c.stats.get(\"rsv_ore_held\", 0) + 1\n                continue\n",
         "                c.stats[\"rsv_ore_held\"] = c.stats.get(\"rsv_ore_held\", 0) + 1\n"
         "                if c.cfg[\"debug\"][\"log\"]:\n"
         "                    print('RDASG r=%d rsv (%d,%d)' % (r, e[\"x\"], e[\"y\"]), file=sys.stderr)\n"
         "                continue\n"),
        ("        free.remove(best)\n        give(c, e, best, r, claimed)\n",
         "        free.remove(best)\n        give(c, e, best, r, claimed)\n"
         "        if c.cfg[\"debug\"][\"log\"]:\n"
         "            print('RDASG r=%d give (%d,%d) to %d' % (r, e[\"x\"], e[\"y\"], best), file=sys.stderr)\n"),
        # pick_task: a claim of mine on the board that I skip because I finished that ore before
        ("            if i in b.finished:\n                continue\n            t = b.task\n            if t is not None and t[\"O\"] == i:\n",
         "            if i in b.finished:\n                b.ev('PT skip finished (%d,%d)' % (x, y))\n                continue\n"
         "            t = b.task\n            if t is not None and t[\"O\"] == i:\n"),
    ],
    "core_unit.py": [
        ("    def close(self, x, y):\n        e = self.ores.get((x, y))\n",
         "    def close(self, x, y):\n        e = self.ores.get((x, y))\n"
         "        if self.cfg[\"debug\"][\"log\"]:\n"
         "            print('RDCORE r=%d close (%d,%d) st=%s' % (getattr(self, 'r', -1), x, y, e['state'] if e is not None else None), file=sys.stderr)\n"),
        ("            elif typ == comms.R_REOPEN:\n                e = self.ores.get((x, y))\n",
         "            elif typ == comms.R_REOPEN:\n                e = self.ores.get((x, y))\n"
         "                if self.cfg[\"debug\"][\"log\"]:\n"
         "                    print('RDCORE r=%d reopen_recv (%d,%d) from %d st=%s' % (r, x, y, sender, e['state'] if e is not None else None), file=sys.stderr)\n"),
        ("        sel = (claimed + opens + closed)[:comms.board_capacity(self.W, self.H)]\n",
         "        sel = (claimed + opens + closed)[:comms.board_capacity(self.W, self.H)]\n"
         "        if self.cfg[\"debug\"][\"log\"]:\n"
         "            _onb = set((e['x'], e['y']) for e in sel)\n"
         "            _now = dict(((e['x'], e['y']), (e['state'], e['asg'], int((e['x'], e['y']) in _onb))) for e in self.ores.values())\n"
         "            _old = getattr(self, '_rd_ores', {})\n"
         "            _ch = sorted((k, v) for k, v in _now.items() if _old.get(k) != v)\n"
         "            if _ch:\n"
         "                print('RDCORE r=%d ores %s cap=%d n=%d' % (r, ' '.join('(%d,%d):%d/%d/%d' % (k[0], k[1], v[0], v[1], v[2]) for k, v in _ch), comms.board_capacity(self.W, self.H), len(self.ores)), file=sys.stderr)\n"
         "            self._rd_ores = _now\n"
         "            _al = [(xy[0], xy[1], kd, tuple(self.hs.asg.get(xy, ()))) for xy, kd, nd in self.hs.alerts] if self.hs.on else []\n"
         "            if _al != getattr(self, '_rd_al', None):\n"
         "                self._rd_al = _al\n"
         "                print('RDCORE r=%d alerts %s' % (r, _al), file=sys.stderr)\n"),
    ],
}


def main():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__"))
    for fn, eds in EDITS.items():
        p = os.path.join(DST, fn)
        s = open(p).read()
        for old, new in eds:
            n = s.count(old)
            if n != 1:
                print("EXIT 1 %s: %d matches for %r" % (fn, n, old[:70]))
                sys.exit(1)
            s = s.replace(old, new)
        open(p, "w").write(s)
        print("%s: %d edits" % (fn, len(eds)))
    # imports used by the added lines
    for fn, imp in (("builder.py", "EntityType"), ("core_unit.py", "sys"), ("dec_claim.py", "sys")):
        s = open(os.path.join(DST, fn)).read()
        print(fn, imp, "imported" if ("import sys" in s if imp == "sys" else "EntityType" in s.split("class ")[0]) else "MISSING")


if __name__ == "__main__":
    main()
