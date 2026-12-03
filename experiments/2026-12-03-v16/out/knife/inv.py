import sys,glob,json,os
sys.path.insert(0,'/home/user/florent-code-league/tools/replay'); from render import Game
S='/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/'
def games():
    out=[]
    for src,gl,rd in (('top',S+'top/mi_*.json',S+'top/rep'),('ours',S+'mi_*.json',S+'srv16')):
        for f in sorted(glob.glob(gl)):
            d=json.load(open(f)); m=d['match']
            for gm in d['games']:
                p=os.path.join(rd,'%s_%d.r26'%(m['id'][:8],gm['gameNumber']))
                if os.path.exists(p): out.append(dict(src=src,path=p,A=m['teamAName'],B=m['teamBName'],map=gm['mapName'],win=gm.get('winnerSide'),mid=m['id'][:8],gn=gm['gameNumber']))
    return out
if __name__=='__main__':
    import collections
    seen={}
    for g in games():
        seen.setdefault(g['map'],[]).append(g)
    for mp,L in sorted(seen.items()):
        G=Game(L[0]['path']); H=G.d['header']; c=[x['pos'] for x in H['cores']]
        dist=max(abs(c[0][0]-c[1][0]),abs(c[0][1]-c[1][1]))
        print(mp,H['width'],H['height'],'cores',c,'cheb',dist,'top',sum(g['src']=='top' for g in L),'ours',sum(g['src']=='ours' for g in L))
