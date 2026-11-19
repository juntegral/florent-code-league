"""Schema-less protobuf walker for .replay26 files: prints the nested field structure (field number, wire type, counts).
Usage: python3 -I tools/replay/pbwalk.py REPLAY [MAXDEPTH]. A structural probe only; the real decoder is step 1 of docs/operations-v1.md section 11."""
import sys, collections
def varint(b,i):
    r=0;s=0
    while True:
        c=b[i]; i+=1; r|=(c&0x7f)<<s; s+=7
        if c<0x80: return r,i
def walk(b, lo, hi):
    """Return list of (field, wiretype, value-or-(start,end)) or None if not a valid message."""
    out=[]; i=lo
    try:
        while i<hi:
            k,i=varint(b,i); f=k>>3; wt=k&7
            if f==0: return None
            if wt==0: v,i=varint(b,i); out.append((f,0,v))
            elif wt==2:
                n,i=varint(b,i)
                if i+n>hi: return None
                out.append((f,2,(i,i+n))); i+=n
            elif wt==5: out.append((f,5,b[i:i+4])); i+=4
            elif wt==1: out.append((f,1,b[i:i+8])); i+=8
            else: return None
        return out if i==hi else None
    except IndexError:
        return None
def summarize(b, lo, hi, depth, maxdepth, path):
    m=walk(b,lo,hi)
    if m is None: return
    cnt=collections.Counter((f,wt) for f,wt,_ in m)
    print('  '*depth+'%s: %d fields %s' % (path, len(m), dict(sorted(cnt.items()))))
    if depth>=maxdepth: return
    seen=set()
    for f,wt,v in m:
        if wt==2 and (f) not in seen:
            seen.add(f); a,z=v
            sub=walk(b,a,z)
            if sub is not None and z-a>2:
                summarize(b,a,z,depth+1,maxdepth,path+'.%d'%f)
            else:
                t=b[a:z]
                try: s=t.decode('utf-8'); print('  '*(depth+1)+'%s.%d: str/bytes len %d %r' % (path,f,z-a,s[:60]))
                except UnicodeDecodeError: print('  '*(depth+1)+'%s.%d: bytes len %d' % (path,f,z-a))
        elif wt==0 and f not in seen:
            seen.add(f); print('  '*(depth+1)+'%s.%d: varint %d (first)' % (path,f,v))
b=open(sys.argv[1],'rb').read()
summarize(b,0,len(b),0,int(sys.argv[2]) if len(sys.argv)>2 else 3,'root')
