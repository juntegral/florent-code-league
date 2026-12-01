import copy, sys
sys.path.insert(0,'experiments/2026-12-01-v92-oresund')
from ev92 import Ev, load
S='/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/o92'
B=load('bots/v15/race_sched_v83.py')[(3,9)]
def late(sr):
    st=copy.deepcopy(B)
    st['spawns']=list(st['spawns'])+[(sr,5,8)]
    st['deaths']=list(st['deaths'])+[None]
    ops=[('m',sr+1+i,6+i,8) for i in range(6)]
    ops+=[('b',994,'harvester',12,8,None),('b',995,'harvester',11,9,None),('m',996,10,8),('m',997,10,9),('m',998,10,10),('b',999,'harvester',11,10,None)]
    st['ops']=dict(st['ops']); st['ops'][4]=ops
    return st
ev=Ev(S+'/up0/v75',S+'/ev',4)
cs=[((3,9),late(sr),None,1,10) for sr in (984,985,986,987)]
for c,r in zip(cs,ev.run(cs)):
    print(c[1]['spawns'][-1], r[0], r[2]); print('   ',' '.join('%d:%d/%d/%d'%(i,*t) for i,t in r[4]))
