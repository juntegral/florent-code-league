import zlib, struct, sys
C={'.':(0,0,0),'#':(0x44,0x46,0x5E),'T':(0x5A,0xD4,0xFF),'V':(0xA0,0x60,0xFF),'A':(0xFF,0xBF,0x40),'B':(0x6E,0xAA,0xFF)}
def png(rows, path):
    h=len(rows); w=len(rows[0])
    raw=b''.join(b'\x00'+b''.join(bytes(C[c]) for c in r) for r in rows)
    def ch(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b''))
def build(n, half_feats, name):
    # rotational 180 symmetry: fill top-left half then mirror; core A 2x2 at (2,2)
    g=[['.']*n for _ in range(n)]
    for (x,y,c) in half_feats: g[y][x]=c
    for dy in (0,1):
        for dx in (0,1): g[2+dy][2+dx]='A'
    src=[r[:] for r in g]
    for y in range(n):
        for x in range(n):
            c=src[y][x]
            if c=='.': continue
            g[n-1-y][n-1-x]={'A':'B'}.get(c,c)
    png([''.join(r) for r in g], name+'.png'); print(name, n)
    for r in g: print(''.join(r))
build(12,[(6,1,'T'),(1,6,'T'),(7,4,'T'),(5,5,'V')],'dev_open12')
build(16,[(7,1,'T'),(1,7,'T'),(9,3,'T'),(3,11,'T'),(7,7,'V'),(6,4,'#'),(6,5,'#'),(6,6,'#'),(10,6,'#'),(11,6,'#')],'dev_walls16')
build(20,[(8,2,'T'),(2,8,'T'),(12,4,'T'),(5,12,'T'),(14,8,'T'),(9,9,'V'),(8,13,'V'),(7,5,'#'),(7,6,'#'),(7,7,'#'),(8,7,'#'),(13,10,'#'),(13,11,'#'),(13,12,'#'),(3,14,'#'),(4,14,'#'),(5,14,'#')],'dev_big20')
