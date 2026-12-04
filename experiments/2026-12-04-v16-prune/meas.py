"""Per local replay: result, collected, idle own spikes at r900, spike/mine spend, scale tax of idle spikes.
usage: python3 meas.py REPLAY US"""
import sys, math
sys.path.insert(0, '/home/user/florent-code-league/tools/replay')
sys.path.insert(0, '/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/agC')
from decode import decode
from idlespk2 import idle_spikes
from ledger import ledger


def meas(f, us):
    d = decode(f, with_entities=True)
    th = 'B' if us == 'A' else 'A'
    rs = d['rounds']
    N = len(rs)
    R = min(900, N - 1)
    o = idle_spikes(d, us, R)
    idle = [z for z in o if z[3] > 50]
    out, h, a = ledger(d, us)
    spk = sum(1 for x in out if x[1] == 'spike')
    mines = [x for x in out if x[1] == 'mine']
    volt = 0
    last = rs[-1]
    res = d['result']
    # idle spike-rounds (any round: spike alive and no enemy within 8 tiles for >50 rounds) ~ via r-sample
    isr = 0
    for R2 in range(100, N, 50):
        isr += sum(1 for z in idle_spikes(d, us, R2) if z[3] > 50)
    dsp = [x for x in d['lifetimes'] if x['team'] == us and x['kind'] == 'spike' and x['died'] is not None and x['hp_last'] > 0]
    dmine = sum(1 for x in d['lifetimes'] if x['team'] == us and x['kind'] == 'mine')
    return dict(win='W' if res['winner'] == us else 'L', turns=res.get('turns'), wc=res.get('win_condition'),
                col=last[us]['titanium_collected'], ecol=last[th]['titanium_collected'], ti=last[us]['titanium'],
                spikes=spk, alive900=len(o), idle900=len(idle), idle_samples=isr, mines=len(mines),
                mineti=sum(x[4] for x in mines), ammo=last[us].get('ammo'), destroyed_spk=len(dsp), destroyed_late=sum(1 for x in dsp if x['died'] >= 600))


if __name__ == '__main__':
    r = meas(sys.argv[1], sys.argv[2])
    print(' '.join('%s=%s' % kv for kv in r.items()))
