"""Wheel, hub, axle, extinguisher and gearbox geometry, all drawn from numbers. Local z is the spin axis for wheel parts."""
import Part, math
from FreeCAD import Vector as V
def rev(p): return Part.Face(Part.makePolygon([V(r,0,z) for r,z in p+[p[0]]])).revolve(V(0,0,0),V(0,0,1),360)
def holes(n,r,R,z0,z1,a0=0): return [Part.makeCylinder(r,z1-z0,V(R*math.cos(a0+2*math.pi*i/n),R*math.sin(a0+2*math.pi*i/n),z0)) for i in range(n)]
def stub():
    s=rev([(0,-38),(12.5,-38),(12.5,12.5),(16,12.5),(16,16),(10,16),(10,80),(9,80),(9,98),(8,99),(0,99)])
    return s.cut([Part.makeCylinder(2,40,V(-20,0,91),V(1,0,0)),Part.makeCylinder(5,14,V(0,0,-39))])
def hub():   # bearings 6004 (20 x 42 x 12) at both ends
    s=rev([(19,-36),(19,14),(67,14),(67,7),(28,5),(28,-18),(49,-18),(49,-24),(28,-24),(28,-36)])
    return s.cut([Part.makeCylinder(21,12.5,V(0,0,-36.5)),Part.makeCylinder(21,12.5,V(0,0,2))]+holes(4,5,55,5,15,math.pi/4)+holes(4,14,46,4,16)+holes(4,3.2,44,-25,-17,math.pi/4))
def rim():   # 10 x 7 inch, 4 studs on 110 mm
    s=rev([(145,-66),(145,-63),(130,-60),(126.8,-54),(126.8,-20),(122,-14),(122,34),(126.8,40),(126.8,73),(130,79),(145,82),(145,85),(128,82.5),(123.6,77),(123.6,42),(118.8,36),(118.8,-3),(30,-3),(30,-8),(118.8,-8),(118.8,-16),(123.6,-22),(123.6,-56),(128,-63)])
    return s.cut(holes(4,5.2,55,-9,-2,math.pi/4)+holes(8,15,92,-9,-2))
def tyre():   # 23 x 7-10, chevron tread
    c=9.4; out=[(127,-62),(140,-66),(165,-80),(205,-88),(245,-86),(268,-76),(278,-52),(281,0),(278,52),(268,76),(245,86),(205,88),(165,80),(140,66),(127,62)]
    inn=[(127,50),(142,56),(168,71),(205,80),(242,78),(260,69),(268,48),(270,0),(268,-48),(260,-69),(242,-78),(205,-80),(168,-71),(142,-56),(127,-50)]
    s=rev([(r,z+c) for r,z in out+inn]); L=[]; n=20
    for i in range(n):
        for k in(-1,1):
            q=[V(262,-9+k*0,4*k),V(262,9,4*k),V(262,33,80*k),V(262,15,80*k)]; b=Part.Face(Part.makePolygon(q+[q[0]])).extrude(V(34,0,0)); b.translate(V(0,0,c)); b.rotate(V(0,0,0),V(0,0,1),(i+(.5 if k>0 else 0))*360/n); L.append(b)
    env=rev([(255,-84+c),(262,-84+c),(286,-66+c),(292,-30+c),(292,30+c),(286,66+c),(262,84+c),(255,84+c)])
    lug=Part.makeCompound([b.common(env) for b in L]); return s.fuse([x for x in lug.Solids])
def extinguisher():
    s=rev([(0,0),(47,0),(52,6),(52,290),(46,315),(30,332),(16,338),(16,352),(0,352)])
    p=[Part.makeBox(46,26,24,V(-23,-13,350)),Part.makeBox(105,16,5,V(-15,-8,372)),Part.makeBox(95,16,5,V(-15,-8,392)),Part.makeBox(12,16,24,V(-23,-8,372)),Part.makeCylinder(13,8,V(0,-13,362),V(0,-1,0))]
    w=Part.makePolygon([V(-23,0,362),V(-62,0,350),V(-68,0,300),V(-68,0,120)]); h=[Part.makeCylinder(7,(b.Point-a.Point).Length,a.Point,b.Point-a.Point) for a,b in zip(w.Vertexes,w.Vertexes[1:])]+[Part.makeSphere(7,q.Point) for q in w.Vertexes[1:3]]
    return s.fuse(p+h)
# ---------------- 10.24:1 gearbox, two stages of 20/64 teeth, module 2.5. x-z plane, shafts along y
MOD,Z1,Z2=2.5,20,64; CD=MOD*(Z1+Z2)/2; OUT=(0.,365.); INP=(-60.,511.)
_d=math.dist(OUT,INP); _u=((INP[0]-OUT[0])/_d,(INP[1]-OUT[1])/_d); _h=math.sqrt(CD**2-_d**2/4); MID=((OUT[0]+INP[0])/2-_u[1]*_h,(OUT[1]+INP[1])/2+_u[0]*_h)
def spur(z,m,b,phase=0,bore=0):   # involute spur gear, 20 degree pressure angle, in the x-z plane, thickness along +y from y=0
    rp=m*z/2; ra=rp+m; rf=rp-1.25*m; rb=rp*math.cos(math.radians(20)); inv=lambda r:math.sqrt(max((r/rb)**2-1,0))-math.acos(min(rb/r,1)); half=math.pi/2/z+inv(rp)-.0012; P=[]
    r0=max(rb,rf); rs=[r0+(ra-r0)*k/6 for k in range(7)]
    for i in range(z):
        a=phase+2*math.pi*i/z; g=half-inv(r0)
        P+=[(rf,a-g-.004)]+[(r,a-(half-inv(r))) for r in rs]+[(r,a+(half-inv(r))) for r in rs[::-1]]+[(rf,a+g+.004)]
    Q=[V(r*math.cos(t),0,r*math.sin(t)) for r,t in P]; s=Part.Face(Part.makePolygon(Q+[Q[0]])).extrude(V(0,b,0))
    return s.cut(Part.makeCylinder(bore,b+2,V(0,-1,0),V(0,1,0))) if bore else s
def _at(s,c,y): s=s.copy(); s.translate(V(c[0],y,c[1])); return s
def _cy(c,r,y0,y1): return Part.makeCylinder(r,y1-y0,V(c[0],y0,c[1]),V(0,1,0))
def _hull(C,y0,y1):   # smooth outline around circles, given anticlockwise in the x-z plane
    n=len(C); N=[]
    for i in range(n):
        (a,ra),(b,rb)=C[i],C[(i+1)%n]; d=math.dist(a,b); t=math.atan2(b[1]-a[1],b[0]-a[0]); N.append(t-math.acos((ra-rb)/d))
    P=lambda i,t:V(C[i][0][0]+C[i][1]*math.cos(t),y0,C[i][0][1]+C[i][1]*math.sin(t)); E=[]
    for i in range(n):
        t0,t1=N[i-1],N[i]
        while t1<t0: t1+=2*math.pi
        E.append(Part.Arc(P(i,t0),P(i,(t0+t1)/2),P(i,t1)).toShape()); E.append(Part.LineSegment(P(i,t1),P((i+1)%n,N[i])).toShape())
    return Part.Face(Part.Wire(Part.__sortEdges__(E))).extrude(V(0,y1-y0,0))
def web(z,b,hubr,bore,phase):   # wheel with a thinned web and lightening holes
    g=spur(z,MOD,b,phase,bore); r=MOD*z/2-1.25*MOD-7; ring=Part.makeCylinder(r,b,V(0,0,0),V(0,1,0)).cut(Part.makeCylinder(hubr,b,V(0,0,0),V(0,1,0))); t=8
    for y in(-(b+t)/2,(b+t)/2): q=ring.copy(); q.translate(V(0,y,0)); g=g.cut(q)
    R=(r+hubr)/2; return g.cut([Part.makeCylinder(min(14,(r-hubr)/2-4),b+2,V(R*math.cos(k*math.pi/3),-1,R*math.sin(k*math.pi/3)),V(0,1,0)) for k in range(6)])
def gearbox():
    ang=lambda a,b:math.atan2(b[1]-a[1],b[0]-a[0]); t1=ang(INP,MID); t2=ang(MID,OUT); gap=math.pi/Z2
    C=lambda k:[(OUT,88+k),(INP,38+k),(MID,88+k)]
    house=_hull(C(6),-104,-12).cut(_hull(C(0),-96,-11)).fuse([_cy(INP,92,-104,-96)]+[_cy(c,r,-104,y) for c,r,y in((MID,30,-86),(OUT,38,-55))])
    house=house.cut([_cy(INP,40,-105,-95),_cy(MID,23.5,-98,-85),_cy(OUT,31,-104.5,-54),_hull([(MID,84),(OUT,84),(INP,34)][::-1] if False else C(-4),-95.9,-86).common(_cy(MID,84,-86.0,-85.9))]+[_cy((INP[0]+82*math.cos(q),INP[1]+82*math.sin(q)),3.3,-105,-95) for q in[math.pi/4+k*math.pi/2 for k in range(4)]])
    cover=_hull(C(6),-12,-4).fuse([_cy(MID,30,-20,-4),_cy(OUT,38,-19.5,62)]).cut([_cy(MID,23.5,-21,-8),_cy(OUT,31,-20,-6),_cy(OUT,20,-7,48),_cy(OUT,31,48,63)])
    B=[]
    for c,r in C(6):
        for k in range(12):
            q=(c[0]+(r+4)*math.cos(k*math.pi/6),c[1]+(r+4)*math.sin(k*math.pi/6))
            if all(math.dist(q,d)>s+1 for d,s in C(6)) and _hull(C(12),-60,-50).isInside(V(q[0],-55,q[1]),.1,False): B.append(q)
    house=house.fuse([_cy(q,7,-40,-12) for q in B]).cut(_hull(C(0),-85,-11)).cut([_cy(q,2.5,-32,-11) for q in B]+[_cy(OUT,31,-104.5,-54)])
    cover=cover.fuse([_cy(q,7,-12,-4) for q in B]).cut([_cy(q,3.3,-13,-3) for q in B])
    big=lambda s:max(s.Solids,key=lambda q:q.Volume)
    p1=_at(spur(Z1,MOD,24,t1,11),INP,-83); w1=_at(web(Z2,22,24,15,t1+math.pi+gap),MID,-82)
    ph=t2; p2=_at(spur(Z1,MOD,32.5,ph,0),MID,-53); w2=_at(web(Z2,30,30,20,t2+math.pi+gap),OUT,-51)
    mid=Part.makeCompound([]); mid=_cy(MID,12.5,-98,-86).fuse([_cy(MID,15,-86,-53),p2,_cy(MID,12.5,-20.6,-8.2)])
    out=_cy(OUT,17.5,-104,-54).fuse([_cy(OUT,20,-54,48),_cy(OUT,17.5,48,95)]).cut([_cy(OUT,10,-105,96)])
    ins=_cy(INP,11,-124,-57)
    ring=lambda c,ro,ri,y,w:Part.makeCompound([_cy(c,ro,y,y+w).cut(_cy(c,ro-(ro-ri)*.3,y-1,y+w+1)),_cy(c,ri+(ro-ri)*.3,y,y+w).cut(_cy(c,ri,y-1,y+w+1))]+[Part.makeSphere((ro-ri)*.24,V(c[0]+(ro+ri)/2*math.cos(k*math.pi/4),y+w/2,c[1]+(ro+ri)/2*math.sin(k*math.pi/4))) for k in range(8)])
    br=Part.makeCompound([ring(MID,23.5,12.5,-97,11),ring(MID,23.5,12.5,-19.5,11),ring(OUT,31,17.5,-103,14),ring(OUT,31,17.5,48,14)])
    return dict(GearboxHousing=big(house),GearboxCover=big(cover),Gear_Input_20T=p1,Gear_Middle_64T=w1,GearShaft_Middle_20T=big(mid),Gear_Output_64T=w2,GearShaft_Output=big(out),GearShaft_Input=ins,Gearbox_Bearings=br)
