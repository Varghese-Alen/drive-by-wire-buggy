"""Steer-by-wire and brake-by-wire units with their insides. Each builder works in a local frame (z = shaft axis) and returns
{name: (shape, density, colour, motion)}. motion: ('fix',) | ('col',ratio,x,y) turns with the column | ('mot',..) | ('nut',) slides.
Inside the bought parts (servo, planetary, clutch) the layout is typical, not a copy of one product."""
import Part, math
from FreeCAD import Vector as V, Matrix
S,A,CU,MAG,PL,RB=7.85e-6,2.7e-6,6.5e-6,7.4e-6,1.3e-6,1.2e-6
Z=V(0,0,1)
def c(r,z0,z1,x=0,y=0): return Part.makeCylinder(r,z1-z0,V(x,y,z0))
def ring(ro,ri,z0,z1,x=0,y=0): return c(ro,z0,z1,x,y).cut(c(ri,z0-1,z1+1,x,y))
def rev(p): return Part.Face(Part.makePolygon([V(r,0,z) for r,z in p+[p[0]]])).revolve(V(0,0,0),Z,360)
def sq(h,z0,z1,x=0,y=0,f=5): b=Part.makeBox(2*h,2*h,z1-z0,V(x-h,y-h,z0)); return b.makeFillet(f,[e for e in b.Edges if abs(e.tangentAt(e.FirstParameter).z)>.99])
def mv(s,x=0,y=0,z=0): s=s.copy(); s.translate(V(x,y,z)); return s
def comp(l): return Part.makeCompound(l)
def spur(z,m,z0,z1,phase=0,bore=0):   # involute gear, 20 degrees, tooth centred on the angle phase
    rp=m*z/2; ra=rp+m; rf=rp-1.25*m; rb=rp*math.cos(math.radians(20)); inv=lambda r:math.sqrt(max((r/rb)**2-1,0))-math.acos(min(rb/r,1)); half=math.pi/2/z+inv(rp)-.03*m/rp; r0=max(rb,rf); rs=[r0+(ra-r0)*k/4 for k in range(5)]; P=[]
    for i in range(z):
        a=phase+2*math.pi*i/z; g=half-inv(r0); P+=[(rf,a-g-.02*m/rp)]+[(r,a-max(half-inv(r),.004)) for r in rs]+[(r,a+max(half-inv(r),.004)) for r in rs[::-1]]+[(rf,a+g+.02*m/rp)]
    Q=[V(r*math.cos(t),r*math.sin(t),z0) for r,t in P]; s=Part.Face(Part.makePolygon(Q+[Q[0]])).extrude(V(0,0,z1-z0)); return s.cut(c(bore,z0-1,z1+1)) if bore else s
def bearing(ro,ri,z0,w,x=0,y=0,n=9):
    t=ro-ri; g=(ro+ri)/2; b=[Part.makeSphere(t*.23,V(x+g*math.cos(k*2*math.pi/n),y+g*math.sin(k*2*math.pi/n),z0+w/2)) for k in range(n)]
    return comp([ring(ro,ro-t*.28,z0,z0+w,x,y),ring(ri+t*.28,ri,z0,z0+w,x,y)]+b)
def pulley(n,z0,z1,bore,flange=True):   # HTD 5 mm pitch
    R=n*5/2/math.pi; s=c(R-.57,z0,z1).cut([c(1.6,z0-1,z1+1,(R-.57)*math.cos(2*math.pi*k/n),(R-.57)*math.sin(2*math.pi*k/n)) for k in range(n)])
    if flange: s=s.fuse([c(R+2.2,z0,z0+1.3),c(R+2.2,z1-1.3,z1)])
    return s.cut(c(bore,z0-1,z1+1))
def belt_centre(n1,n2,nb):   # centre distance for a belt with nb teeth, open drive
    L=nb*5; r1,r2=n1*5/2/math.pi,n2*5/2/math.pi; lo,hi=r2-r1+1,L/2
    for _ in range(80):
        C=(lo+hi)/2; a=math.asin((r2-r1)/C); q=2*C*math.cos(a)+r1*(math.pi-2*a)+r2*(math.pi+2*a); lo,hi=(C,hi) if q<L else (lo,C)
    return C
def belt(n1,n2,nb,z0,z1):   # big pulley n2 at the origin, small one n1 on +x
    C=belt_centre(n1,n2,nb); r1,r2=n1*5/2/math.pi,n2*5/2/math.pi; a=math.asin((r2-r1)/C)
    def loop(k):
        q=lambda x,r,t:V(x+(r+k)*math.cos(t),(r+k)*math.sin(t),z0); h=math.pi/2-a; E=[Part.Arc(q(0,r2,h),q(0,r2,math.pi),q(0,r2,-h)).toShape(),Part.LineSegment(q(0,r2,-h),q(C,r1,-h)).toShape(),Part.Arc(q(C,r1,-h),q(C,r1,0),q(C,r1,h)).toShape(),Part.LineSegment(q(C,r1,h),q(0,r2,h)).toShape()]
        return Part.Face(Part.Wire(E)).extrude(V(0,0,z1-z0))
    band=loop(1.1).cut(loop(-.55)); T=[]; h=math.pi/2-a; l=C*math.cos(a); arc2=r2*(2*math.pi-2*h); arc1=r1*2*h; s0=arc2/2   # s=0 on the far side of the big pulley, a tooth sits there
    for i in range(nb):
        s=(i*5)%(nb*5)
        if s<=s0: t=math.pi+s/r2; p=((r2-.6)*math.cos(t),(r2-.6)*math.sin(t))
        elif s<=s0+l: u=(s-s0)/l; p0=((r2-.6)*math.cos(-h),(r2-.6)*math.sin(-h)); p1=(C+(r1-.6)*math.cos(-h),(r1-.6)*math.sin(-h)); p=(p0[0]+u*(p1[0]-p0[0]),p0[1]+u*(p1[1]-p0[1]))
        elif s<=s0+l+arc1: t=-h+(s-s0-l)/r1; p=(C+(r1-.6)*math.cos(t),(r1-.6)*math.sin(t))
        elif s<=s0+2*l+arc1: u=(s-s0-l-arc1)/l; p1=((r2-.6)*math.cos(h),(r2-.6)*math.sin(h)); p0=(C+(r1-.6)*math.cos(h),(r1-.6)*math.sin(h)); p=(p0[0]+u*(p1[0]-p0[0]),p0[1]+u*(p1[1]-p0[1]))
        else: t=h+(s-s0-2*l-arc1)/r2; p=((r2-.6)*math.cos(t),(r2-.6)*math.sin(t))
        T.append(c(1.35,z0,z1,*p))
    return band.multiFuse(T),C
def servo(z0,z1):   # body from z0 (front flange) up to z1 (rear), shaft towards -z. 60 mm frame
    o={}; o['Housing']=(sq(30,z0,z1-34).cut([c(26.5,z0+9,z1-33),c(13,z0-1,z0+10)]+[c(2.7,z0-1,z0+8,x*23.3,y*23.3) for x in(-1,1) for y in(-1,1)]),A,(.20,.45,.25),('fix',))
    a,b=z0+16,z1-46; st=ring(26.5,15.5,a,b).cut([ring(23,15,a-1,b+1).common(Part.makeBox(12,4.2,b-a+4,V(12,-2.1,a-2)).rotated(V(0,0,0),Z,k*30)) for k in range(12)])
    o['StatorIron']=(st,S,(.62,.64,.68),('fix',)); coils=[]
    for k in range(12):
        q=Part.makeBox(6,3.9,b-a+10,V(16.4,-1.95,a-5)); coils.append(q.rotated(V(0,0,0),Z,k*30))
    ends=[ring(23,16.6,a-6,a-.5),ring(23,16.6,b+.5,b+6)]; o['Windings']=(comp(coils+ends),CU,(.72,.40,.16),('fix',))
    o['Rotor']=(ring(12.2,7,a+1,b-1),S,(.45,.45,.48),('mot',)); mg=[]
    for k in range(8):
        w=ring(14.6,12.2,a+1,b-1).common(Part.Face(Part.makePolygon([V(0,0,a),V(30,-10.8,a),V(30,10.8,a),V(0,0,a)])).extrude(V(0,0,b-a))); mg.append(w.rotated(V(0,0,0),Z,k*45))
    o['Magnets']=(comp(mg),MAG,(.55,.10,.12),('mot',)); o['Bearings']=(comp([bearing(13,7,z0+1,8),bearing(13,7,z1-44,8)]),S,(.75,.76,.80),('fix',))
    o['EncoderDisc']=(ring(20,7,z1-32,z1-30.8).cut([c(1.3,z1-34,z1-29,17*math.cos(k*math.pi/10),17*math.sin(k*math.pi/10)) for k in range(20)]),A,(.85,.85,.80),('mot',))
    o['DriveBoard']=(comp([c(25,z1-22,z1-20.4).cut(c(5,z1-23,z1-20))]+[Part.makeBox(6,6,4,V(-3+15*math.cos(k*math.pi/3),-3+15*math.sin(k*math.pi/3),z1-20.4)) for k in range(6)]+[c(5,z1-20.4,z1-6,0,0)]),PL*1.6,(.05,.35,.30),('fix',))
    o['RearCover']=(sq(30,z1-34,z1).cut(c(27,z1-35,z1-3)),A,(.16,.17,.19),('fix',)); return o
def planetary(z0,z1,zs):   # ring gear unit 10:1. Output shaft towards -z ends at zs, motor side at z1
    m=.4; o={}; o['Housing']=(sq(30,z0,z1).cut([c(24.5,z0+18,z1+1),c(14,z0-1,z0+19)]+[c(2.7,z1-9,z1+1,x*23.3,y*23.3) for x in(-1,1) for y in(-1,1)]),A,(.55,.58,.62),('fix',)); a,b=z0+27,z0+43
    o['RingGear_108T']=(c(24.5,a-2,b+2).cut(spur(108,m,a-3,b+3,math.pi/108)),S,(.60,.61,.65),('fix',)); o['Sun_12T']=(spur(12,m,a-1,b+1,0).fuse(c(2,b+1,z1+6)),S,(.85,.60,.15),('mot',))
    pins=[]
    for i in range(3):
        t=2*math.pi*i/3; x,y=12*math.cos(t),12*math.sin(t); o['Planet_48T_%d'%(i+1)]=(mv(spur(48,m,a,b,t+math.pi+math.pi/48,3.2),x,y),S,(.80,.72,.45),('planet',x,y)); pins.append(c(3,a-7,b+3,x,y))
    o['Carrier_OutputShaft']=(c(19,a-7,a-1.5).multiFuse(pins+[c(7,zs,a-6)]),S,(.45,.47,.52),('carrier',))
    o['Bearings']=(comp([bearing(14,7,z0+1,8),bearing(14,7,z0+9.5,8)]),S,(.75,.76,.80),('fix',)); return o
def steer():   # column axis = z, +z to the driver, servo on +x and hanging towards -z
    o={}; B,C=belt(20,60,75,-18.5,-3.5); big=pulley(60,-20,-2,18.5).cut([c(6,-21,-1,33*math.cos(k*math.pi/3),33*math.sin(k*math.pi/3)) for k in range(6)])
    o['Pulley_60T']=(big,A,(.70,.71,.74),('pul',)); o['Belt_375_5M']=(B,RB,(.10,.10,.11),('fix',)); o['Pulley_20T']=(mv(pulley(20,-20,-2,7).rotated(V(0,0,0),Z,9),C),S,(.70,.71,.74),('small',C))
    o['PulleyBearings']=(comp([bearing(18.5,12.5,-19,7),bearing(18.5,12.5,-10,7)]),S,(.75,.76,.80),('fix',)); o['PulleySleeve']=(ring(12.5,11.05,-21,-2),S,(.5,.5,.52),('col',))
    o['Clutch_ArmaturePlate']=(ring(36,19,-1.2,2),S,(.80,.55,.12),('pul',)); fr=rev([(20,2.3),(36.5,2.3),(36.5,14),(34.5,14),(34.5,7),(16.5,7),(16.5,38),(11.05,38),(11.05,5),(20,5)])
    o['Clutch_Rotor']=(fr.cut(Part.makeBox(4,4,40,V(10.5,-2,2))),S,(.45,.47,.52),('col',)); o['Clutch_Key']=(Part.makeBox(3,3.9,24,V(10.4,-1.95,8)),S,(.85,.60,.15),('col',))
    o['Clutch_Coil']=(ring(31,22,10,27),CU,(.72,.40,.16),('fix',)); o['Clutch_Magnet']=(rev([(20,8.5),(21.6,8.5),(21.6,28),(31.4,28),(31.4,8.5),(34,8.5),(34,15),(38,15),(38,42),(24,42),(24,34),(20,34)]),S,(.55,.10,.10),('fix',)); o['Clutch_Bearing']=(bearing(24,16.5,34.5,7,n=11),S,(.75,.76,.80),('fix',))
    for n,(s,d,q,m) in planetary(-72,-22,-92).items():
        o['Planetary_'+n]=(s,d,q,m)
    fl=lambda s:s.mirror(V(0,0,-47),Z)     # drawn with the shaft to -z, turned so it points at the pulley
    for n in [k for k in o if k.startswith('Planetary_')]:
        s,d,q,m=o[n]; o[n]=(mv(fl(s),C),d,q,(m[0],C+m[1],m[2]) if m[0]=='planet' else m+(C,))
    for n,(s,d,q,m) in servo(-202,-73).items(): s=s.mirror(V(0,0,-137.5),Z); o['Servo_'+n]=(mv(s,C),d,q,m+(C,) if m[0]!='fix' else m)
    o['Servo_Shaft']=(mv(c(6.9,-176,-73).cut(c(2.05,-79,-72)),C),S,(.45,.45,.48),('mot',C))
    return o,C
def sensor():   # dual angle sensor around the column, z from 0 to 18
    return {'AngleSensor_Case':(rev([(12.2,0),(24,0),(24,18),(12.2,18),(12.2,15.5),(21.5,15.5),(21.5,2.5),(12.2,2.5)]),PL,(.1,.35,.75),('fix',)),'AngleSensor_MagnetRing':(ring(15.5,11.05,4.5,9),MAG,(.55,.10,.12),('col',)),'AngleSensor_Board':(comp([ring(21,16.6,10,11.4)]+[Part.makeBox(3.4,4,1.2,V(17+0*k,-2,8.8)).rotated(V(0,0,0),Z,k*180) for k in(0,1)]),PL*1.6,(.05,.35,.30),('fix',))}
def screw(L,x0):   # ball screw 16 x 10 on the z axis with the nut at home
    o={}; h=Part.makeHelix(10,L-64,8.35); w=Part.Wire(h.Edges); pr=Part.Wire(Part.makeCircle(1.7,V(8.35,0,0),V(0,1,.19))); g=w.makePipeShell([pr],True,True); g.translate(V(0,0,26))
    s=c(7.9,24,L-18).cut(g); s=big_(s).multiFuse([c(5.9,-24,25),c(5,L-19,L-9)]); o['Screw_16x10']=(s,S,(.72,.74,.78),('scr',)); return o
def big_(s): return max(s.Solids,key=lambda q:q.Volume)
def brake():   # screw axis = z, +z towards the pedal, belt at z -18..-3, servo on +x beside the screw
    o={}; B,C=belt(24,24,48,-18,-3); L=160; o.update(screw(L,0)); o['Belt_240_5M']=(B,RB,(.10,.10,.11),('fix',)); o['Pulley_24T_Screw']=(pulley(24,-19,-2,5.9),A,(.70,.71,.74),('scr',)); o['Pulley_24T_Servo']=(mv(pulley(24,-19,-2,7),C),A,(.70,.71,.74),('mot',C))
    o['ScrewBearings_7001']=(comp([bearing(14,5.95,3,8),bearing(14,5.95,11.5,8)]),S,(.75,.76,.80),('fix',)); o['BeltCover']=(Part.makeBox(114,64,22,V(-27,-32,-22)).cut(Part.makeBox(108,58,22,V(-24,-29,-20))),A,(.30,.31,.33),('fix',))
    hs=Part.makeBox(40,40,160,V(-20,-20,0)); hs=hs.makeFillet(3,hs.Edges); hs=hs.cut([c(14,2.5,20),c(17.4,20,153),c(12.2,150,161),c(9,-1,4)]); o['ScrewHousing']=(hs,A,(.62,.64,.68),('fix',))
    n0=26; nut=c(14,n0,n0+44).fuse(c(17,n0+34,n0+44)).cut(c(8.6,n0-1,n0+45)); o['BallNut_SFU1610']=(nut,S,(.80,.55,.12),('nut',)); k=[]
    for i in range(34):
        t=i*2*math.pi/11; zz=n0+6+10*t/2/math.pi
        if zz<n0+38: k.append(Part.makeSphere(1.55,V(8.9*math.cos(t),8.9*math.sin(t),zz)))
    o['Balls']=(comp(k),S,(.92,.93,.95),('nut',)); o['PushTube']=(ring(12,8.8,n0+44,166).fuse(c(12,162,170)),S,(.55,.57,.62),('nut',)); o['RodSeal']=(ring(14.5,12.05,152.6,157).common(c(12.19,150,160)),RB,(.1,.1,.1),('fix',))
    for n,(s,d,q,m) in servo(1,130).items(): o['Servo_'+n]=(mv(s,C),d,q,m+(C,) if m[0]!='fix' else m)
    o['Servo_Shaft']=(c(6.9,-19,104,C),S,(.45,.45,.48),('mot',C)); return o,C
def master():   # tandem master cylinder on z, push rod side at 0, body 24..106
    o={}; o['MC_Body']=(c(17,24,106).fuse([Part.makeCylinder(6,14,V(14,0,48),V(1,0,0)),Part.makeCylinder(6,14,V(14,0,82),V(1,0,0))]).cut([c(10.3,23,101)]+[Part.makeCylinder(3,20,V(9,0,zz),V(1,0,0)) for zz in(48,82)]+[Part.makeCylinder(3,20,V(-9,0,zz),V(-1,0,0)) for zz in(62,96)]),A,(.65,.65,.68),('fix',))
    pis=lambda z:rev([(0,z),(10.2,z),(10.2,z+4),(8.2,z+4),(8.2,z+7),(10.2,z+7),(10.2,z+10),(5,z+10),(5,z+13),(0,z+13)]); sp=lambda z,l,n:comp([Part.Solid(Part.makeTorus(7.4,.9,V(0,0,z+l*(k+.5)/n),V(0,.12,1))) for k in range(n)])
    o['MC_PistonFront']=(pis(26),A,(.80,.55,.12),('p1',)); o['MC_PistonRear']=(pis(61),A,(.80,.55,.12),('p2',)); o['MC_Spring1']=(sp(37,23,6),S,(.45,.45,.48),('s1',)); o['MC_Spring2']=(sp(73,27,7),S,(.45,.45,.48),('s2',))
    o['MC_Seals']=(comp([ring(10.3,8.3,30.3,32.8),ring(10.3,8.3,65.3,67.8)]),RB,(.1,.1,.1),('p1',)); o['MC_PushRod']=(c(5,0,26).fuse(Part.makeSphere(6,V(0,0,24)).common(c(7,18,26))),S,(.5,.5,.52),('p1',)); return o
def place(shape,origin,ex,ez):   # local frame to the car
    ex,ez=V(ex).normalize(),V(ez).normalize(); ey=ez.cross(ex); return _pl(shape,Matrix(ex.x,ey.x,ez.x,origin.x,ex.y,ey.y,ez.y,origin.y,ex.z,ey.z,ez.z,origin.z,0,0,0,1))
def _pl(s,m):
    from FreeCAD import Placement
    s=s.copy(); s.Placement=Placement(m).multiply(s.Placement); return s
