import struct, math, heapq, json, sys
b=open('gd/levels/l04u_labx18/level.ai','rb').read()
ver,cnt,size,sy=struct.unpack_from('<IIff',b,0); box=struct.unpack_from('<6f',b,16); off=56
rowlen=int(math.floor((box[5]-box[2])/size+1e-3+1.5))
M=(1<<23)-1
P=[];L=[]
for i in range(cnt):
    p=off+21*i
    d=b[p:p+12]
    def u32(k): return int.from_bytes((d+b'\0\0\0\0')[k:k+4],'little')
    links=[u32(0)&M, (u32(2)>>7)&M, (u32(5)>>6)&M, (u32(8)>>5)&M]
    L.append([l for l in links if l<cnt])
    q=p+16; xz=int.from_bytes(b[q:q+3],'little'); y=struct.unpack_from('<H',b,q+3)[0]
    P.append(((xz//rowlen)*size+box[0], y/65535*sy+box[1], (xz%rowlen)*size+box[2]))
def nearest(x,y,z,dymax=1.5):
    best=None
    for i,(a,c,e) in enumerate(P):
        if abs(c-y)>dymax: continue
        d=(a-x)**2+(e-z)**2
        if best is None or d<best[0]: best=(d,i)
    return best[1]
def dist(i,j): return math.dist(P[i],P[j])
def path(s,t):
    D={s:0};prev={};h=[(0,s)]
    while h:
        d,u=heapq.heappop(h)
        if u==t: break
        if d>D[u]: continue
        for v in L[u]:
            nd=d+dist(u,v)
            if nd<D.get(v,1e18): D[v]=nd;prev[v]=u;heapq.heappush(h,(nd,v))
    if t not in D: return None,None
    seq=[t]
    while seq[-1]!=s: seq.append(prev[seq[-1]])
    return D[t],seq[::-1]
pts=json.loads(sys.argv[1])
ids=[]
for name,(x,y,z) in pts:
    i=nearest(x,y,z); ids.append(i)
    print(f"{name}: lv {i} at ({P[i][0]:.2f}, {P[i][1]:.2f}, {P[i][2]:.2f})")
for k in range(len(ids)-1):
    d,seq=path(ids[k],ids[k+1])
    if d is None: print(f"  {pts[k][0]} -> {pts[k+1][0]}: NO PATH"); continue
    # floor changes summary
    ys=[round(P[i][1],1) for i in seq]
    print(f"  {pts[k][0]} -> {pts[k+1][0]}: {d:.1f} m, {len(seq)} vertices, y {ys[0]}..{min(ys)}..{max(ys)}..{ys[-1]}")
