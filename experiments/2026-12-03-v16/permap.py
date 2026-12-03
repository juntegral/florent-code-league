import json,glob,os,sys,collections
def load(d):
    o={}
    for f in glob.glob(d+'/*.json'):
        j=json.load(open(f)); k=os.path.basename(f)[:-5]; seat=k.split('_')[1]
        us='a' if seat=='A' else 'b'; th='b' if us=='a' else 'a'
        o[k]=(j[us+'_titanium_collected'], j[th+'_titanium_collected'], j['winner']==seat)
    return o
a=load(sys.argv[1]); b=load(sys.argv[2])
bm=collections.defaultdict(lambda:[0,0,0,0,0])
for k in a:
    if k not in b: continue
    m=k.split('_')[0]; bm[m][0]+=a[k][0]; bm[m][1]+=b[k][0]; bm[m][2]+=a[k][2]; bm[m][3]+=b[k][2]; bm[m][4]+=1
for m,v in sorted(bm.items()): print('%-11s us Ti %6d -> %6d   wins %d -> %d /%d'%(m,v[0]//v[4],v[1]//v[4],v[2],v[3],v[4]))
