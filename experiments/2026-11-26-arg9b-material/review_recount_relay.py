import json,sys
from collections import Counter
d=json.load(open(sys.argv[1]))
EXPL={'interrupted','occupied_enemy','nopath','spike_new','outside_missing','end','gameover','stay_fail_explained'}
print("games",len(d))
acts=[g for g in d if g['acts']]
holds=[g for g in d if g['holds']]
print("act games",len(acts),"hold games",len(holds),"moved",sum(1 for g in d if g['acts'] or g['holds']))
print("n acts",sum(len(g['acts']) for g in d),"n holds",sum(len(g['holds']) for g in d))
# first act: earliest r0, tie by order
cls=Counter(); hitteams=set()
for g in acts:
    a=min(g['acts'],key=lambda a:a['r0'])  # stable min keeps first in order
    fa=g.get('first_act')
    same = (fa is None) or (fa.get('u')==a['u'] and fa.get('r0')==a['r0']) if isinstance(fa,dict) else None
    code=a['code']
    if code=='reconnected_stays':
        cf=a['cf']
        if cf['alive_rc4'] and not cf['conn_rc4']: c='hit'
        elif cf['conn_rc4']: c='nd_cfconn'
        else: c='cf_dead?'
    elif code in EXPL: c='expl:'+code
    else: c='UNEXPL:'+code
    if c=='hit': hitteams.add(g['team'])
    cls[c]+=1
    print(g['team'],g['map'],a['r0'],a['h'],a['why'],a.get('note'),code,a['r_c'],c,'cf',a['cf'] if a.get('cf') else None,'built',a['built'],'conc',a['concurrent_same_H'],'overlap',a['other_acts_overlapping'],'fa_match',same)
print(cls, hitteams)
# builds misfire
print("builds field",[ (g['builds'],g['build_misfire'],g['build_new_at_r_only']) for g in d if g['acts']])
nb=sum(len(a['builds']) for g in d for a in g['acts'])
bm=[(g['team'],g['map'],b) for g in d for a in g['acts'] for b in a['builds'] if (not b['h_alive']) or b['spike_tile'] or b['spike_h'] or b['occ']]
print('recomputed builds',nb,'misfire',len(bm),bm, 'new_at_r', sum(1 for g in d for a in g['acts'] for b in a['builds'] if b['spike_new_at_r']))
# holds
H=[(g,h) for g in d for h in g['holds']]
dead=[(g,h) for g,h in H if h['h_dead_hold']]
print("holds",len(H),"H dead at hold",len(dead),"in vision",sum(1 for g,h in dead if h['in_vision']),"out",sum(1 for g,h in dead if not h['in_vision']))
# also check h_alive_r0m1 consistency
print("h_alive_r0m1 False", sum(1 for g,h in H if not h['h_alive_r0m1']))
lit=[(g,h) for g,h in H if h.get('hold_miss_literal')]
alive=[(g,h) for g,h in H if h.get('hold_miss_alive_cut')]
print("cf reconnect in 40:",sum(1 for g,h in H if h.get('base_rb') is not None and h.get('base_rb')<=h['r']+40))
# recompute literal: base_rb in (r, r+40] and not arm_conn_at_rb4
rl=[(g,h) for g,h in H if h.get('base_rb') is not None and h['r']<h.get('base_rb')<=h['r']+40 and not h.get('arm_conn_at_rb4')]
ra=[x for x in rl if x[1]['arm_alive_at_rb4']]
print("literal",len(lit),"recomp",len(rl),"alive_cut",len(alive),"recomp",len(ra))
print(Counter(g['team'] for g,h in ra), Counter(g['team'] for g,h in rl))
for g,h in rl: print(' ',g['team'],g['map'],h['r'],h['h'],h.get('base_rb'),'alive',h.get('arm_alive_at_rb4'),'deadAtHold',h['h_dead_hold'],'arm40',h.get('arm_conn_in_40'),'beyond',h.get('rb4_beyond_arm_end'),'invis',h['in_vision'],'baseword',h.get('base_reopen_word_for_H_r_to_r3'),h['end_ev'],h['end_why'],h['end_r'])
# base_rb == r ? (cf reconnects in the same round) excluded?
print("base_rb==r", sum(1 for g,h in H if h.get('base_rb')==h['r']))
print("rb4_beyond_arm_end", sum(1 for g,h in H if h.get('rb4_beyond_arm_end')))
