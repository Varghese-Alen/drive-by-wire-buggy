"""aBAJA 2027 vehicle CAD, built in FreeCAD 1.1 from frame.py + hardpoints.json. Writes STEP, FCStd and a mass table.
Run: freecadcmd.exe build_cad.py   (set ABAJA_ROOT to the project folder)"""
import FreeCAD as A, Part, math, json, os, sys, csv, Import
from FreeCAD import Vector as V
ROOT=os.environ['ABAJA_ROOT']; sys.path.insert(0,os.path.join(ROOT,'cad','source')); import frame as f, own_parts as own, bywire_detail as bw
H=json.load(open(os.path.join(ROOT,'02-suspension','data','hardpoints.json'))); F=H['front']; R=H['rear']; veh=H['vehicle']; WB=veh['wheelbase']
OUT=os.path.join(ROOT,'cad')
STEEL,AL,PP=7.85e-6,2.70e-6,0.95e-6
motion={}  # moving parts of the by-wire units, for the cutaway animation
items=[]  # group,name,shape,mass,colour,source
def v(p): return V(*[float(c) for c in p])
def mir(s): return s.mirror(V(0,0,0),V(0,1,0))
def put(group,name,shape,mass=None,rho=None,col=(.6,.6,.6),src='new design'):
    if mass is None: mass=shape.Volume*rho
    items.append((group,name,shape,mass,col,src))
def lr(group,name,shape,**k): put(group,name+'_L',shape,**k); put(group,name+'_R',mir(shape),**k)
def cyl(a,b,r,ri=0):
    a,b=v(a),v(b); d=b-a; s=Part.makeCylinder(r,d.Length,a,d)
    return s.cut(Part.makeCylinder(ri,d.Length,a,d)) if ri else s
def box(x0,x1,y0,y1,z0,z1,fil=0):
    s=Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0)); return s.makeFillet(fil,s.Edges) if fil else s
def fuse(l):
    s=l[0].multiFuse(l[1:]) if len(l)>1 else l[0]
    try: s=s.removeSplitter()
    except Exception: pass
    return s
def big(s): return max(s.Solids,key=lambda q:q.Volume) if s.Solids else s
# ---------------- roll cage, every tube coped to the tubes above it in priority
def pipe(pts,r):
    P=[v(p) for p in pts]
    if len(P)==2: return Part.makeCylinder(r,(P[1]-P[0]).Length,P[0],P[1]-P[0])
    es=[]; prev=P[0]; Rb=114.0; ax_=lambda q,d:Part.Face(Part.Wire(Part.Circle(q,d,r).toShape()))   # straight cylinders plus torus bends, so every CAD system reads exact solids
    for i in range(1,len(P)-1):
        u=(P[i-1]-P[i]).normalize(); w=(P[i+1]-P[i]).normalize(); th=u.getAngle(w)
        if math.pi-th<1e-3: continue
        t=Rb/math.tan(th/2); a=P[i]+u*t; b=P[i]+w*t; bis=(u+w).normalize(); mid=P[i]+bis*(Rb/math.sin(th/2)-Rb)
        c_=P[i]+bis*(Rb/math.sin(th/2)); es+=[Part.makeCylinder(r,(a-prev).Length,prev,a-prev),ax_(a,(P[i]-a).normalize()).revolve(c_,(a-c_).cross(b-c_).normalize(),math.degrees((a-c_).getAngle(b-c_)))]; prev=b
    es.append(Part.makeCylinder(r,(P[-1]-prev).Length,prev,P[-1]-prev)); return es[0].multiFuse(es[1:])
order=['RRH','ALC','BLC','RHO','CLC','FBMUP','FBMLOW','LFS','FLC','ELC','GLC','SIM','NOSE','FAB','RLC','TLC']
rank=lambda n:next((i for i,o in enumerate(order) if n.startswith(o)),99)
T=sorted(f.tubes,key=lambda t:rank(t[0])); outer=[pipe(p,s[0]/2) for _,p,s,_ in T]
cut=[]
for i,(n,p,s,k) in enumerate(T):
    if len(p)>2 and n.startswith(('LFS','SIM')): inner=None
    t=outer[i].cut(pipe(p,s[0]/2-s[1]))
    hits=[outer[j] for j in range(i) if outer[j].BoundBox.intersect(outer[i].BoundBox) and outer[j].common(outer[i]).Volume>1]
    if hits:   # drop loose offcuts at the joints, keep both halves of a tube that another tube crosses
        t=t.cut(hits); q=t.Solids; mx=max(x.Volume for x in q); q=[x for x in q if x.Volume>.1*mx]; t=q[0] if len(q)==1 else Part.makeCompound(q)
    col=(.75,.12,.10) if k=='primary' else (.85,.55,.10) if k=='secondary' else (.55,.57,.60)
    put('01_RollCage',n,t,rho=STEEL,col=col); cut.append((n,k,s,p,t))
with open(os.path.join(ROOT,'01-frame','tube_cut_list.csv'),'w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['tube','class','OD_mm','wall_mm','max_cut_length_mm','bends','mass_kg','material'])
    for n,k,s,p,t in cut:
        L=sum(f.dist(a,b) for a,b in zip(p,p[1:])); w.writerow([n,k,s[0],s[1],round(L+s[0]),len(p)-2,round(t.Volume*STEEL,3),'AISI 4130'])
g=f.L; m=f.m
def plate(pts,t):   # polygon plate thickened along its normal
    def one(q):
        fc=Part.Face(Part.makePolygon([v(p) for p in q]+[v(q[0])])); return fc.extrude(fc.normalAt(0,0)*t)
    try: return one(pts)
    except Exception: return Part.makeCompound([one([pts[0],pts[i],pts[i+1]]) for i in range(1,len(pts)-1)])
def off(p,dx=0,dz=0,dy=0): return (p[0]+dx,p[1]+dy,p[2]+dz)
# ---------------- panels
bk=-18
put('02_Panels','Firewall_Al_2mm',plate([off(g['A'],bk),off(g['S'],bk),off(g['K'],bk),off(g['B'],bk),off(m(g['B']),bk),off(m(g['K']),bk),off(m(g['S']),bk),off(m(g['A']),bk)],-2).cut(outer),rho=AL,col=(.80,.82,.85))
put('02_Panels','SkidPlate_Al_3mm',plate([off(g['A'],0,-19),off(g['F'],0,-19),off(m(g['F']),0,-19),off(m(g['A']),0,-19)],3),rho=AL,col=(.70,.72,.75))
put('02_Panels','RoofPanel_PP_5mm',plate([off(g['B'],0,17),off(g['C'],0,17),off(m(g['C']),0,17),off(m(g['B']),0,17)],5).cut(outer),rho=PP,col=(.12,.13,.15))
D2=f.lerp(g['D'],g['F'],0); 
s1=plate([off(g['A'],dy=17),off(g['F'],dy=17),off(g['S'],dy=17)],2); s2=plate([off(g['F'],dy=17),off(g['D'],dy=17),off(g['S'],dy=17)],2)   # folded S-F so the side braces stay inside
lr('02_Panels','SidePanel_PP_2mm',Part.makeCompound([s1.cut(outer),s2.cut(outer)]),rho=PP,col=(.10,.25,.55))
# ---------------- front suspension (left, mirrored)
LB,UB,LF,LR_,UF,UR=[F[k] for k in('LBJ','UBJ','LF','LR','UF','UR')]
UOD,UT=22,1.65; HOD,HT=25.4,3.05   # upper arm tube OD, wall; H-arm tube OD
def arm(a,b,o,bush=22,od=25.4,t=1.65,cross=.45):
    r=od/2; tb=[cyl(a,o,r),cyl(b,o,r),cyl(f.lerp(a,o,cross),f.lerp(b,o,cross),8)]
    ey=[cyl(off(p,-bush),off(p,bush),15) for p in(a,b)]; ball=cyl(off(o,dz=-14),off(o,dz=14),19)
    s=fuse(tb+ey+[ball]); s=s.cut([cyl(f.lerp(a,o,.06),f.lerp(a,o,.93),r-t),cyl(f.lerp(b,o,.06),f.lerp(b,o,.93),r-t),cyl(f.lerp(a,o,cross),f.lerp(b,o,cross),5.5)]+[cyl(off(p,-bush-1),off(p,bush+1),6) for p in(a,b)]+[cyl(off(o,dz=-15),off(o,dz=15),8)]); return s
def clevis(P,Q,sl,ho,w=46,L=44):   # welded shock mount: 4 mm base on the tubes, two 4 mm ears, 10 mm bolt. P-Q sets the arm slope, ho = tube radius
    d=v(Q)-v(P); u=V(0,d.y,d.z).normalize(); n=V(0,-u.z,u.y); c=v(sl); X=V(1,0,0)
    def slab(x0,x1,l,h0,h1):
        q=[c+u*a+n*b for a,b in((-l,h0),(l,h0),(l,h1),(-l,h1))]; q=[p+X*x0 for p in q]; return Part.Face(Part.makePolygon(q+[q[0]])).extrude(X*(x1-x0))
    base=slab(-w/2,w/2,L/2,ho-30,ho-26); ears=[slab(s*15-2,s*15+2,14,ho-27,0).fuse(Part.makeCylinder(14,4,c+X*(s*15-2),X)) for s in(-1,1)]
    return fuse([base]+ears).cut(Part.makeCylinder(5.1,60,c-X*30,X))
lr('03_FrontSuspension','LowerArm',arm(LF,LR_,LB,od=UOD,t=UT),rho=STEEL,col=(.15,.20,.60)); _ua=arm(UF,UR,UB,od=UOD,t=UT)
lr('03_FrontSuspension','UpperArm',fuse([_ua,clevis(f.lerp(UF,UR,.5),UB,F['SL'],UOD/2,w=70)]),rho=STEEL,col=(.15,.20,.60))
WC=F['WC']; spx=(WC[0],LB[1]+8,WC[2])
kn=[cyl(off(LB,dz=16),off(LB,dz=40),20),cyl(off(UB,dz=-40),off(UB,dz=-16),18),cyl(off(LB,dz=30),spx,17),cyl(off(UB,dz=-30),spx,16),cyl((WC[0],520,WC[2]),(WC[0],572,WC[2]),34),cyl((WC[0]+10,530,WC[2]+10),off(F['TRO'],dy=0),12),cyl(off(F['TRO'],dz=-12),off(F['TRO'],dz=12),15)]
kn=fuse(kn).cut([cyl(off(LB,dz=10),off(LB,dz=45),8),cyl(off(UB,dz=-45),off(UB,dz=-10),8),cyl(off(F['TRO'],dz=-13),off(F['TRO'],dz=13),6),cyl((WC[0],515,WC[2]),(WC[0],580,WC[2]),12.5)])
lr('03_FrontSuspension','Knuckle_7075',kn,rho=2.81e-6,col=(.62,.64,.68))
def place(s,axis,to,rotq=None):  # put part whose local Z axis is its spin axis onto +y at point
    q=s.copy(); q.Placement=A.Placement(v(to),A.Rotation(V(0,0,1),v(axis))); return q
hub=own.hub(); stub=own.stub(); rim=own.rim(); tyre=own.tyre(); ext=own.extinguisher()
lr('03_FrontSuspension','StubAxle',place(stub,(0,1,0),(WC[0],560,WC[2])),rho=STEEL,col=(.4,.4,.42))
lr('03_FrontSuspension','FrontHub',place(hub,(0,1,0),(WC[0],610,WC[2])),rho=2.81e-6,col=(.7,.7,.72))
def disc(y,ro,ri,x): return cyl((x,y-2,285),(x,y+2,285),ro,ri)
lr('05_Brakes','FrontDisc_160x4',disc(584,80,38,WB).cut([cyl((WB+44*math.cos(a),580,285+44*math.sin(a)),(WB+44*math.cos(a),588,285+44*math.sin(a)),3.2) for a in[math.pi/4+i*math.pi/2 for i in range(4)]]),rho=STEEL,col=(.45,.45,.47)); lr('05_Brakes','FrontCaliper',box(WB-95,WB-50,566,602,262,308,3).cut(cyl((WB,581,285),(WB,587,285),82)),mass=.45,col=(.75,.1,.1))
def wheel(x,yc,cam,tag):
    pl=A.Placement(V(x,yc,285),A.Rotation(V(1,0,0),-cam-90)); 
    a=rim.copy(); a.Placement=pl; b=tyre.copy(); b.Placement=pl
    lr('06_Wheels','Rim_'+tag,a,mass=2.1,col=(.8,.8,.82),src='purchase envelope'); lr('06_Wheels','Tyre_'+tag,b,mass=5.2,col=(.08,.08,.08),src='purchase envelope')
wheel(WB,veh['trackF']/2,-2,'F'); wheel(0,veh['trackR']/2,-1.5,'R')
def shock(lo,up,tag):
    d=v(up)-v(lo); u=d.normalize(); a,b=v(lo),v(up); q=lambda t:a+(b-a)*t
    s=[Part.makeCylinder(12,24,a-V(12,0,0),V(1,0,0)),Part.makeCylinder(12,24,b-V(12,0,0),V(1,0,0)),cyl(q(.02),q(.55),14),cyl(q(.42),q(.97),25)]
    s=fuse(s).cut([Part.makeCylinder(5,30,p-V(15,0,0),V(1,0,0)) for p in(a,b)]); lr('03_FrontSuspension' if tag=='F' else '04_RearSuspension','AirShock_'+tag,s,mass=1.25,col=(.85,.55,.05),src='envelope for Fox Float 3')
shock(F['SL'],F['SU'],'F'); shock(R['SL'],R['SU'],'R')
def tab(p,to,t=4,w=34):  # double-shear bracket pair from a pivot to its frame tube
    a,b=v(p),v(to); d=b-a; d.x=0; L=max(d.Length,20); u=d.normalize() if d.Length>1e-6 else V(0,1,0); n=V(1,0,0).cross(u); r=[]
    for s in(-1,1):
        c=a+V(s*26-t/2,0,0); q=[c-n*15,c+n*15,c+n*20+u*L,c-n*20+u*L]; pl=Part.Face(Part.makePolygon(q+[q[0]])).extrude(V(t,0,0)); r.append(pl.fuse(Part.makeCylinder(15,t,c,V(1,0,0))).cut(Part.makeCylinder(5,t+2,c-V(1,0,0),V(1,0,0))))
    return Part.makeCompound([x.cut(outer) for x in r])
for n,p,to in(('LF',LF,f.atx(g['F'],g['E'],1580)),('LR',LR_,f.atx(g['F'],g['E'],1330)),('UF',UF,f.atx(f.fm0,f.fm1,1545)),('UR',UR,f.atx(f.fm0,f.fm1,1330)),('SU',F['SU'],f.atx(g['D'],g['G'],1440))): lr('03_FrontSuspension','Bracket_'+n,tab(p,to),rho=STEEL,col=(.35,.35,.38))
# ---------------- rear suspension
LOF,LOR,LIF,LIR,UO,UI=[R[k] for k in('LOF','LOR','LIF','LIR','UO','UI')]
ts=(465-LIF[1])/(LOF[1]-LIF[1]); hs=f.lerp(LIF,LOF,ts); hr=f.lerp(LIR,LOR,ts); ot,oq=f.lerp(LIF,LOF,.88),f.lerp(LIR,LOR,.88); br=((hs,hr),(LIF,hr),(hs,oq),(ot,oq)); hx=v(LOF)-v(LIF); hr_=HOD/2-HT   # N-braced: both bays triangulated
h=[cyl(LIF,LOF,HOD/2),cyl(LIR,LOR,HOD/2)]+[cyl(a,b,11) for a,b in br]+[cyl(off(LOF,20),(44,LOF[1],LOF[2]),14),cyl((-44,LOR[1],LOR[2]),off(LOR,-20),14),cyl(off(LIF,-22),off(LIF,22),15),cyl(off(LIR,-22),off(LIR,22),15)]
h=fuse(h).cut([cyl(f.lerp(LIF,LOF,.07),f.lerp(LIF,LOF,.94),hr_),cyl(f.lerp(LIR,LOR,.07),f.lerp(LIR,LOR,.94),hr_)]+[cyl(f.lerp(a,b,.07),f.lerp(a,b,.93),9.35) for a,b in br]+[cyl(off(LOF,21),off(LOR,-21),6),cyl(off(LIF,-23),off(LIF,23),6),cyl(off(LIR,-23),off(LIR,23),6)])
h=fuse([h,clevis(LIF,LOF,R['SL'],HOD/2)])
lr('04_RearSuspension','H_Arm',h,rho=STEEL,col=(.15,.20,.60))
ul=fuse([cyl(UI,UO,11),cyl(off(UI,-15),off(UI,15),14),cyl(off(UO,-15),off(UO,15),14)]).cut([cyl(f.lerp(UI,UO,.08),f.lerp(UI,UO,.92),9.35),cyl(off(UI,-16),off(UI,16),5),cyl(off(UO,-16),off(UO,16),5)]); lr('04_RearSuspension','UpperLink',ul,rho=STEEL,col=(.15,.20,.60))
up=fuse([box(-46,42,540,566,232,385),box(-42,42,522,566,190,235),box(-46,6,522,548,345,385)]).cut([cyl((0,535,285),(0,570,285),31),cyl((80,535,205),(-80,535,205),6.2),box(-36.5,-3.5,515,552,350,390),cyl((-50,535,370),(10,535,370),5.2)])
lr('04_RearSuspension','RearUpright_7075',big(up),rho=2.81e-6,col=(.62,.64,.68))
rh=fuse([cyl((0,530,285),(0,600,285),17.5),cyl((0,592,285),(0,600,285),67)]).cut([cyl((0,520,285),(0,610,285),12.7)]+[cyl((55*math.cos(a),590,285+55*math.sin(a)),(55*math.cos(a),610,285+55*math.sin(a)),5) for a in[math.pi/4+i*math.pi/2 for i in range(4)]])
lr('04_RearSuspension','RearHub',rh,rho=STEEL,col=(.7,.7,.72))
for n,p,to in(('LIF',LIF,f.atx(g['A'],g['T'],170)),('LIR',LIR,f.atx(g['A'],g['T'],-170)),('SU',R['SU'],f.atx(g['S'],g['R'],95)),('UI',UI,f.atx(f.rm0,f.rm1,-20))): lr('04_RearSuspension','Bracket_'+n,tab(p,off(to,dy=6)),rho=STEEL,col=(.35,.35,.38))
# ---------------- powertrain (behind firewall)
IN=(-60,0,511)
for n_,g_ in own.gearbox().items(): put('07_Powertrain',n_,g_,rho=AL if n_.startswith(('GearboxH','GearboxC')) else STEEL,col=(.55,.58,.62))
put('07_Powertrain','Motor_PMSM_48V',fuse([cyl((IN[0],-124,IN[2]),(IN[0],-225,IN[2]),82),cyl((IN[0],-104,IN[2]),(IN[0],-124,IN[2]),92)]),mass=13.5,col=(.20,.45,.25),src='purchase envelope')
for n,y0 in(('L',99),('R',111)): _=fuse([cyl((0,y0+9,365-(y0-96)*.19),(0,528,285),12.7),cyl((0,y0,367-(y0-96)*.19),(0,y0+54,357-(y0-96)*.19),35),cyl((0,470,296),(0,525,286),35)]); put('07_Powertrain','HalfShaft_'+n,_ if n=='L' else mir(_),mass=2.6,col=(.70,.10,.35))   # the right shaft starts further out: the housing reaches y = -104
put('07_Powertrain','Battery_16s_LFP_51V2_60Ah',box(110,345,-205,205,322,545,8),mass=30.0,col=(.95,.75,.10),src='purchase envelope')
put('07_Powertrain','BatteryTray_Al',box(105,350,-215,215,316,320),rho=AL,col=(.6,.62,.65))
put('07_Powertrain','MotorController',box(120,310,-130,60,560,640,4),mass=4.0,col=(.25,.27,.30),src='purchase envelope')
put('07_Powertrain','DCDC_Converters',box(120,300,80,190,560,620,4),mass=1.6,col=(.30,.32,.36),src='purchase envelope')
put('07_Powertrain','AIR_Fuse_Box',box(-205,-110,20,150,560,625,4),mass=1.5,col=(.85,.45,.05),src='purchase envelope')
put('05_Brakes','RearInboardDisc_180x4',cyl((0,166,355),(0,170,355),90,30),rho=STEEL,col=(.45,.45,.47)); put('05_Brakes','RearCaliper',box(45,95,150,186,325,385,3).cut(cyl((0,165,355),(0,171,355),92)),mass=.45,col=(.75,.1,.1))
# ---------------- steering and SBW
P0=(1556.8,0,411.5); lc=(v(P0)-v((1200,0,720))).normalize(); pa=v(P0)+lc*16; pb=v(P0)-lc*26; P1=(1200,0,720); P2=(955,0,858)
TI=F['TRI']; TO=F['TRO']; ry=TI[1]; rk=[cyl((TI[0],-ry+25,TI[2]),(TI[0],ry-25,TI[2]),20,12.5)]
put('08_Steering_SBW','RackHousing',rk[0].fuse(cyl(pb,pa,28)).cut([cyl((TI[0],-ry,TI[2]),(TI[0],ry,TI[2]),13),cyl(pb-lc*2,pa-lc*4,23)]),mass=1.9,col=(.80,.45,.10))
lr('08_Steering_SBW','TieRod',cyl(TI,TO,8,5.5),rho=STEEL,col=(.80,.45,.10))
put('08_Steering_SBW','LowerColumn',cyl(P0,P1,9.5),rho=STEEL,col=(.5,.5,.52)); put('08_Steering_SBW','UpperColumn',cyl(P1,P2,11,8),rho=STEEL,col=(.5,.5,.52))
ax=(v(P2)-v(P1)).normalize(); wc=v(P2); e1=V(0,1,0); e2=ax.cross(e1); rim_=Part.makeTorus(135,14,wc,ax); dr=[e1*math.cos(math.radians(a))+e2*math.sin(math.radians(a)) for a in(90,210,330)]
ctr=Part.makeCylinder(20,40,wc-ax*20,ax).multiFuse([Part.makeCylinder(7,115,wc+d*15,d) for d in dr]).cut([Part.makeCylinder(11.2,60,wc-ax*30,ax),rim_])
put('08_Steering_SBW','SteeringWheel',Part.makeCompound([ctr,rim_]),mass=1.3,col=(.1,.1,.1))
c0=v(f.lerp(P1,P2,.12)); c1=v(f.lerp(P1,P2,.42)); sd=e1*math.cos(math.radians(35))+e2*math.sin(math.radians(35)); sd=sd if sd.z<0 else e1*math.cos(math.radians(35))-e2*math.sin(math.radians(35)); base=c0+sd*82; su_=ax.cross(sd)   # servo and gearbox point forward, under the dash
def sqbar(c,a,u,w,x0,x1,h):
    q=[c+a*x0+u*(i*h)+w*(j*h) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; return Part.Face(Part.makePolygon(q+[q[0]])).extrude(a*(x1-x0))
bore=cyl(P1,P2,11.2)



def unit(group,prefix,parts,origin,ex,ez):
    ex,ez=V(ex).normalize(),V(ez).normalize(); ey=ez.cross(ex)
    for n_,(s_,d_,c_,m_) in parts.items():
        put(group,prefix+n_,bw.place(s_,v(origin),ex,ez),rho=d_,col=c_,src='bought unit, typical inside' if n_.startswith(('Servo','Planetary','Clutch','AngleSensor','MC_')) else 'new design'); motion[prefix+n_]=dict(kind=m_[0],at=[origin[k]+ex[k]*(m_[1] if len(m_)>1 else 0)+ey[k]*(m_[2] if len(m_)>2 else 0) for k in range(3)],axis=[ez.x,ez.y,ez.z])
sb,SC=bw.steer(); unit('08_Steering_SBW','SBW_',sb,tuple(c0),sd,ax); unit('08_Steering_SBW','SBW_',bw.sensor(),tuple(v(f.lerp(P1,P2,.62))),sd,ax)
# 20-tooth module 2 pinion on the column end, and teeth cut in the rack
dv=v(P0)-v((TI[0],0,TI[2])); dv=dv-lc*dv.dot(lc); D_=dv.Length; w_=dv.normalize(); q0=v(P0); print('rack to pinion axis %.2f mm'%D_)
rc=V(TI[0],0,TI[2]); pl_=D_-20; yv=V(0,1,0); pt=lambda y,h,l=-15:rc+w_*h+yv*y+lc*l   # h is the height above the rack centre, the pitch line is at pl_
rack=cyl((TI[0],-ry,TI[2]),(TI[0],ry,TI[2]),12.5); flat=Part.Face(Part.makePolygon([pt(-64,pl_+2),pt(64,pl_+2),pt(64,20),pt(-64,20),pt(-64,pl_+2)])).extrude(lc*30); gap=[]
for i in range(-10,10):
    y_=(i+.5)*2*math.pi; t2=math.tan(math.radians(20)); q=[(y_-math.pi/2-2.1*t2,pl_+2.1),(y_+math.pi/2+2.1*t2,pl_+2.1),(y_+math.pi/2-2.5*t2,pl_-2.5),(y_-math.pi/2+2.5*t2,pl_-2.5)]; q=[pt(*k_) for k_ in q]; gap.append(Part.Face(Part.makePolygon(q+[q[0]])).extrude(lc*30))
put('08_Steering_SBW','Rack',rack.cut([flat]+gap),rho=STEEL,col=(.6,.6,.62)); motion['Rack']=dict(kind='rack',at=list(rc),axis=[0,1,0])
put('08_Steering_SBW','Pinion_20T',bw.place(bw.spur(20,2,-14,11,math.pi/20,0),q0,w_*-1,lc),rho=STEEL,col=(.80,.55,.12)); motion['Pinion_20T']=dict(kind='col',at=list(q0),axis=list(lc))
# ---------------- pedals and BBW
def pedal(y,x=1400): return fuse([box(x-6,x+6,y-10,y+10,350,560),box(x-14,x-4,y-32,y+32,535,600)])
put('05_Brakes','BrakePedal_Al',pedal(-55),rho=2.7e-6,col=(.7,.7,.72)); put('07_Powertrain','AccelPedal_Al',pedal(-150),rho=2.7e-6,col=(.7,.7,.72))
put('05_Brakes','Reservoir_Dual',box(1430,1490,-80,-30,560,605,4),mass=.25,col=(.9,.9,.8))

put('05_Brakes','BBW_LostMotionLink',box(1406.5,1412,-52,-10,485,515),rho=STEEL,col=(.55,.1,.1))
bb_,BC=bw.brake(); unit('05_Brakes','BBW_',bb_,(1140,-20,480),V(0,1,0),V(1,0,0)); unit('05_Brakes','',bw.master(),(1406,-55,395),V(0,0,1),V(1,0,0))
put('05_Brakes','BBW_PushLink',fuse([cyl((1310,-20,480),(1406,-20,499),6),Part.makeSphere(9,V(1314,-20,481))]),rho=STEEL,col=(.5,.5,.52)); motion['BBW_PushLink']=dict(kind='nut',at=[1310,-20,480],axis=[1,0,0])
# ---------------- cockpit
def rect(x,z,y,hw,n,t):   # rectangle centred at y, half width hw, thickness t along n (side-view normal)
    q=[V(x,y-hw,z),V(x,y+hw,z),V(x+n[0]*t,y+hw,z+n[1]*t),V(x+n[0]*t,y-hw,z+n[1]*t)]; return Part.makePolygon(q+[q[0]])
def pad(secs,r):
    p=Part.makeLoft([rect(*q) for q in secs],True,True)
    try: k=p.makeFillet(r,p.Edges); return k if k.isValid() else p
    except Exception: return p
nb=(.985,.17); np_=(-.127,.992); bk_=lambda z:500-(z-380)*.175   # seat back line
st=[pad([(bk_(395),395,0,175,nb,42),(bk_(850),850,0,185,nb,42)],9),pad([(bk_(840),840,0,150,nb,46),(bk_(1090),1090,0,105,nb,46)],12),pad([(510,378,0,175,np_,42),(865,424,0,170,np_,42)],9)]
for y in(-187,187): st+=[pad([(bk_(395),395,y,20,nb,95),(bk_(800),800,y,20,nb,95),(bk_(880),880,y*.93,18,nb,48)],7),pad([(505,378,y,20,np_,110),(780,413,y,20,np_,85),(862,424,y,19,np_,50)],7)]
seat=st[0]
for q_ in st[1:]: seat=seat.fuse(q_)   # one at a time: the merged clean-up gave an invalid solid
assert seat.isValid() and len(seat.Solids)==1
put('09_Cockpit','Seat',seat,mass=5.5,col=(.90,.70,.10),src='envelope: one-piece bucket seat')
def belt(a,b,w=24,t=3):   # flat webbing between two points, width across y
    a,b=v(a),v(b); d=(b-a).normalize(); y=V(0,1,0); y=(y-d*y.dot(d)).normalize(); n=d.cross(y); q=[a+y*w,a-y*w,b-y*w,b+y*w]; return Part.Face(Part.makePolygon(q+[q[0]])).extrude(n*t)
hb=[]; fx=lambda z,k=46:bk_(z)+k
for y in(-1,1): hb+=[belt((fx(905),y*70,905),(fx(560),y*62,560)),belt((fx(560),y*62,560),(628,y*22,452)),belt((520,y*165,440),(628,y*24,452))]
hb+=[belt((700,0,452),(628,0,452)),Part.makeCylinder(30,14,V(628,0,452),V(.12,0,.99))]
put('09_Cockpit','Harness_5pt',Part.makeCompound(hb),mass=2.2,col=(.7,.1,.1),src='purchase envelope')
q=ext.copy(); q.translate(V(895,-248,330)); put('09_Cockpit','FireExtinguisher',q,mass=2.0,col=(.85,.05,.05),src='purchase envelope')
put('09_Cockpit','Dashboard',box(1089,1091,-190,190,715,835).cut(outer+[bore.makeOffsetShape(2,0.1),Part.makeCylinder(41,60,c0-ax*18,ax)]),mass=1.0,col=(.15,.15,.17)); put('09_Cockpit','KillSwitch_Cockpit',fuse([cyl((800,362,690),(800,340,690),20),cyl((800,340,690),(800,325,690),16)]),mass=.15,col=(.95,.05,.05),src='purchase envelope')
put('09_Cockpit','KillSwitch_External',fuse([cyl((215,-262,1330),(180,-262,1330),20),cyl((180,-262,1330),(165,-262,1330),16)]),mass=.15,col=(.95,.05,.05),src='purchase envelope')
# ---------------- autonomy
put('10_Autonomy','SVC_Compute_IPX5_Box',box(180,330,-150,30,710,785,4),mass=1.8,col=(.05,.35,.30),src='purchase envelope')
put('10_Autonomy','LLC_CAN_Box',box(180,310,50,160,710,765,4),mass=.8,col=(.05,.35,.30))
put('10_Autonomy','StereoCamera_Front',box(838,866,-85,85,1405,1440,4),mass=.45,col=(.1,.3,.8),src='purchase envelope'); put('10_Autonomy','Radar_Front',box(1652,1680,-50,50,575,640,3),mass=.35,col=(.1,.3,.8),src='purchase envelope')
put('10_Autonomy','GNSS_Antenna',cyl((500,0,1502),(500,0,1518),35),mass=.2,col=(.95,.95,.95),src='purchase envelope'); put('10_Autonomy','GNSS_INS_Receiver',box(200,280,-60,20,650,690,3),mass=.3,col=(.1,.3,.8),src='purchase envelope')
for n,y,c in(('ASAL_Blue',70,(.05,.2,.95)),('TSAL_Red',-70,(.95,.1,.05))): put('10_Autonomy',n,fuse([cyl((232,y,1502.5),(232,y,1512),32),cyl((232,y,1510),(232,y,1560),27)]),mass=.35,col=c,src='purchase envelope')
cg=[cyl((180,s*125,1502.5),(180,s*125,1585),5) for s in(-1,1)]+[cyl((284,s*125,1502.5),(284,s*125,1585),5) for s in(-1,1)]+[cyl((x,-125,1585),(x,125,1585),5) for x in(180,284)]+[cyl((180,y,1585),(284,y,1585),5) for y in(-125,0,125)]
put('10_Autonomy','ASAL_TSAL_Cage',fuse(cg),rho=STEEL,col=(.5,.5,.52)); put('09_Cockpit','BrakeLight',box(205,232,-60,60,1330,1365,3),mass=.2,col=(.95,.05,.05),src='purchase envelope'); put('09_Cockpit','ReverseLight_Alarm',box(205,232,75,135,1330,1365,3),mass=.25,col=(.95,.95,.95),src='purchase envelope')
put('10_Autonomy','WiringHarness_Allowance',box(400,404,-3,3,316,320),mass=6.0,col=(.2,.2,.2),src='mass allowance')
# ---------------- tow points
tw=[cyl((1628,s*130,f.FZ),(1692,s*130,f.FZ),14) for s in(-1,1)]+[cyl((1692,-130,f.FZ),(1692,130,f.FZ),14)]+[Part.makeSphere(14,V(1692,s*130,f.FZ)) for s in(-1,1)]
put('01_RollCage','FrontTowBar',fuse(tw).cut([cyl((1628,s*130,f.FZ),(1692,s*130,f.FZ),12) for s in(-1,1)]+outer),rho=STEEL,col=(.55,.57,.60))
tt=fuse([plate([(-238,45,276),(-238,-45,276),(-290,-22,276),(-290,22,276)],8),cyl((-290,0,276),(-290,0,284),22)]); zb=tt.BoundBox
put('01_RollCage','RearTowTab_8mm',tt.cut([Part.makeCylinder(12.8,60,V(-287,0,250),V(0,0,1))]+outer),rho=STEEL,col=(.55,.57,.60))
# ---------------- outputs
def props(extra=[]):
    M=0; S=V(0,0,0); rows=[]
    for gr,n,s,ms,c,src in items:
        so=s.Solids or [s]; vol=sum(abs(q.Volume) for q in so) or 1; cgv=V(0,0,0)
        for q in so: cgv+=q.CenterOfMass*(abs(q.Volume)/vol)
        J=[0,0,0]
        for q in so:
            mi=q.MatrixOfInertia; k=ms/vol; d=q.CenterOfMass-cgv; mq=ms*abs(q.Volume)/vol; sg=1 if q.Volume>0 else -1
            J[0]+=sg*mi.A11*k+mq*(d.y**2+d.z**2); J[1]+=sg*mi.A22*k+mq*(d.x**2+d.z**2); J[2]+=sg*mi.A33*k+mq*(d.x**2+d.y**2)
        rows.append((gr,n,ms,cgv,J,src))
    return rows
rows=props()
with open(os.path.join(ROOT,'parts','mass_table.csv'),'w',newline='') as fh:
    w=csv.writer(fh); w.writerow('group,part,mass_kg,x_mm,y_mm,z_mm,Ixx_kgm2,Iyy_kgm2,Izz_kgm2,source'.split(','))
    for r in rows: w.writerow([r[0],r[1],round(r[2],3),round(r[3].x,1),round(r[3].y,1),round(r[3].z,1)]+['%.4f'%(j/1e6) for j in r[4]]+[r[5]])
M=sum(r[2] for r in rows); cg=sum((r[3]*r[2] for r in rows),V(0,0,0))*(1/M); print('KERB MASS %.1f kg  CG x %.0f y %.0f z %.0f'%(M,cg.x,cg.y,cg.z))
bad=[(n,len(s.Solids),s.isValid()) for _,n,s,_,_,_ in items if not s.isValid() or not s.Solids]; print('parts',len(items),'invalid/no-solid:',bad)
bb=Part.makeCompound([s for *_,s,_,_,_ in [(i[0],i[1],i[2],0,0,0) for i in items]]).BoundBox; print('OVERALL L %.0f W %.0f H %.0f  z %.0f..%.0f'%(bb.XLength,bb.YLength,bb.ZLength,bb.ZMin,bb.ZMax))
doc=A.newDocument('aBAJA_2027'); grp={}; cols={}
for gr,n,s,ms,c,src in items:
    if n.startswith('WiringHarness'): continue
    if gr not in grp: grp[gr]=doc.addObject('App::Part',gr)
    o=doc.addObject('Part::Feature',n); o.Shape=s; o.Label=n; grp[gr].addObject(o); cols[n]=c
json.dump(cols,open(os.path.join(OUT,'source','colours.json'),'w')); doc.recompute(); doc.saveAs(os.path.join(OUT,'aBAJA_2027_RevB.FCStd'))
Import.export([o for o in doc.Objects if o.TypeId=='App::Part'],os.path.join(OUT,'step','aBAJA_2027_RevB_assembly.step'))
for gr in grp: Part.makeCompound([i[2] for i in items if i[0]==gr]).exportStep(os.path.join(OUT,'step',gr+'.step'))
json.dump(motion,open(os.path.join(OUT,'source','bywire_motion.json'),'w')); print('DONE')
