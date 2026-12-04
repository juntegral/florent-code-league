import sys
p = sys.argv[1] + '/defense.py'
s = open(p).read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (a, s.count(a))
    s = s.replace(a, b)


rep("""        for u, t, kind in tl:
            if near_done and u < 100:
                continue""", """        self._why = {t: 'lost' for u, t, kind in tl if kind == 'spike' and u >= 45}
        def W(t, w):
            if t in self._why:
                self._why[t] = w
        for u, t, kind in tl:
            if near_done and u < 100:
                W(t, 'near_done'); continue""")
rep("""            if dd > (30 if u >= 100 else 22 if u >= 50 else 12):
                continue
            if self.ban.get(("far", t), -1) > r:
                continue""", """            if dd > (30 if u >= 100 else 22 if u >= 50 else 12):
                W(t, 'dist'); continue
            if self.ban.get(("far", t), -1) > r:
                W(t, 'ban'); continue""")
rep("""            if self.busy_chain() and u < 50 and dd > 6 and not free:
                continue""", """            if self.busy_chain() and u < 50 and dd > 6 and not free:
                W(t, 'chain'); continue""")
rep("""                    not (kind == "spike" and self.spike_holds(t)) and t not in self.unseal:
                continue""", """                    not (kind == "spike" and self.spike_holds(t)) and t not in self.unseal:
                W(t, 'first'); continue""")
rep("""                    not (kind == "spike" and dd <= 5 and self.spike_holds(t) >= 2):
                continue""", """                    not (kind == "spike" and dd <= 5 and self.spike_holds(t) >= 2):
                W(t, 'siege'); continue""")
rep("""            if not self.guard() and u < 55 and dd > 5 and not free:
                continue""", """            if not self.guard() and u < 55 and dd > 5 and not free:
                W(t, 'role'); continue""")
rep("""            if t != cur and sum(1 for c in dclaims if m.cheb(c, t) <= 2) >= cap:
                continue""", """            if t != cur and sum(1 for c in dclaims if m.cheb(c, t) <= 2) >= cap:
                W(t, 'cap'); continue""")
rep("""        if bk == "spike":
            res = self.act_spike(ct, r, t)""", """        if bk == "spike":
            self._asr = '?'
            res = self.act_spike(ct, r, t)
            W(t, 'A:' + self._asr)""")
rep("""        held = self.heal_piece(ct, e, near=True)
        if held:
            return held""", """        held = self.heal_piece(ct, e, near=True)
        if held:
            self._asr = 'healnear'
            return held""")
rep("""        if ours and (len(ours) >= 2 or not healers):
            return self.tend_spike""", """        if ours and (len(ours) >= 2 or not healers):
            self._asr = 'has'
            return self.tend_spike""")
rep("""        if best is None or not afford:
            if ours:""", """        if best is None or not afford:
            self._asr = ('nosite' if best is None else 'noti')
            if ours:""")
rep("""                log.dot(ct, p, (255, 0, 255))
            return (e, J_DEF)        # wait""", """                log.dot(ct, p, (255, 0, 255))
                self._asr = 'BUILT'
            else:
                self._asr = 'atstand_cant'
            return (e, J_DEF)        # wait""")
rep("""        if self.go(ct, bstand, avoid_danger=not risky):
            return (e, J_DEF)
        return False

    def unblock""", """        if self.go(ct, bstand, avoid_danger=not risky):
            self._asr = 'walk'
            return (e, J_DEF)
        self._asr = 'gofail'
        return False

    def unblock""")
open(p, 'w').write(s)

p = sys.argv[1] + '/builder.py'
s = open(p).read()
rep("""        for step in steps:
            res = step(ct, r)
            if res:""", """        self._why = {}
        took = 'none'
        for step in steps:
            res = step(ct, r)
            if res:
                took = step.__name__""")
rep("""        if not done or claim[1] == 0:
            self.idle_n += 1""", """        try:
            ownb = lambda t: any(m.bk[j] == K_SPIKE and m.bt[j] == T_OWN for j in m.nb8(t))
            sp = [(t, w) for t, w in self._why.items() if not ownb(t)]
            if not self._why:
                sp = [(i, 'notreached') for i, (k, rr) in m.eturret.items() if k == K_SPIKE and self.spike_holds(i) and r - rr <= 150 and not ownb(i)]
            if sp:
                import sys as _s
                _s.stdout.write('DBG %d %d %s ti=%d %s\\n' % (r, m.man(here, sp[0][0]), took, ct.get_global_resources(), ' '.join('%d,%d=%s/%d' % (t % m.W, t // m.W, w, m.man(here, t)) for t, w in sp)))
        except Exception:
            pass
        if not done or claim[1] == 0:
            self.idle_n += 1""")
open(p, 'w').write(s)
