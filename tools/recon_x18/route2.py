import sys,json
sys.argv=[sys.argv[0],'[]']
exec(open('route.py').read().split('pts=json.loads')[0])
legs=[("arrival",(-3.906,9.396,-7.347)),("door1_N",(-1.9,4.19,-8.8)),("stair_bottom",(-0.701,-10.811,-13.289)),("door2_W",(21.5,-10.8,-4.3)),("document",(20.603,-6.6,-18.218)),("hangar_corpse",(19.6,-16.346,75.6))]
pairs=[(0,1),(1,2),(2,3),(3,4),(2,5)]
for a,c in pairs:
    s=nearest(*legs[a][1]); t=nearest(*legs[c][1])
    d,seq=path(s,t)
    # keep corner points: where direction changes > 25 deg, or y changes
    import math
    keep=[seq[0]]
    for k in range(1,len(seq)-1):
        p0,p1,p2=P[keep[-1]],P[seq[k]],P[seq[k+1]]
        v1=(p1[0]-p0[0],p1[2]-p0[2]); v2=(p2[0]-p1[0],p2[2]-p1[2])
        if math.hypot(*v1)<0.1: continue
        ang=abs(math.degrees(math.atan2(v1[0]*v2[1]-v1[1]*v2[0], v1[0]*v2[0]+v1[1]*v2[1])))
        if ang>30 or abs(p2[1]-p1[1])>0.6: keep.append(seq[k])
    keep.append(seq[-1])
    print(f"{legs[a][0]} -> {legs[c][0]} ({d:.0f} m):", ' '.join(f"({P[i][0]:.1f},{P[i][1]:.1f},{P[i][2]:.1f})" for i in keep))
