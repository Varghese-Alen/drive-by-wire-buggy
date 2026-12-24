"""Writes the files a workshop needs. For every part that is made: STEP and STL. For flat parts also a DXF outline, 1:1 in mm.
Parts are laid flat or straightened to their own axes first. Run with freecadcmd; set ABAJA_ROOT. Writes parts/part_files.csv."""
import FreeCAD as A, Part, MeshPart, os, re, csv, math, shutil
from FreeCAD import Vector as V
R=os.environ['ABAJA_ROOT']; O=os.path.join(R,'cad','parts'); shutil.rmtree(O,ignore_errors=True)
CUT={r['tube'] for r in csv.DictReader(open(os.path.join(R,'01-frame','tube_cut_list.csv'),encoding='utf-8-sig'))}
RULE=[(r'Knuckle|RearUpright|GearboxHousing|GearboxCover|RackHousing|BBW_ScrewHousing|BrakePedal|AccelPedal|BBW_BeltCover','cnc'),
 (r'StubAxle|FrontHub|RearHub|LowerColumn|UpperColumn|BBW_PushTube|BBW_PushLink|SBW_PulleySleeve|TieRod','lathe'),
 (r'^Gear_|GearShaft_|Pinion_20T|^Rack$|SBW_Pulley_60T|SBW_Pulley_20T|BBW_Pulley_','gear'),
 (r'LowerArm|UpperArm|H_Arm|UpperLink|FrontTowBar|ASAL_TSAL_Cage','weld'),
 (r'Bracket_|FrontDisc|RearInboardDisc|RearTowTab|BBW_LostMotionLink','laser'),(r'Firewall|SkidPlate|BatteryTray|Dashboard|SidePanel|RoofPanel','sheet')]
def com(s): q=s.Solids or [s]; m=sum(x.Volume for x in q); return sum((x.CenterOfMass*(x.Volume/m) for x in q),V(0,0,0))
def kind(n): return 'tube' if n in CUT else next((k for p,k in RULE if re.search(p,n)),None)
def flat(s,tol=.06):   # biggest plane pair -> (normal, thickness) or None
    P=sorted([f for f in s.Faces if f.Surface.TypeId=='Part::GeomPlane'],key=lambda f:-f.Area)
    if not P: return None
    f=P[0]; n=f.normalAt(0,0)
    o=[abs((q.CenterOfMass-f.CenterOfMass).dot(n)) for q in P[1:] if q.Area>.7*f.Area and q.normalAt(0,0).dot(n)<-.999]
    if tol>.1 and o: return f,n,min(q for q in o if q>.5)      # bracket: plate with a spacer ring on each side, notched for the tube
    vs=[p.dot(n) for p in s.tessellate(1)[0]]; t=max(vs)-min(vs); return (f,n,t) if t>0 and abs(f.Area*t/s.Volume-1)<tol else None
def dxf(path,face,place,solid=None):
    L=['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']; g=face.copy(); g.Placement=place.multiply(g.Placement); n=0
    ring=set()
    for w in g.Wires:
        c=[e.Curve for e in w.Edges]
        if solid and not w.isSame(g.OuterWire) and all(q.TypeId=='Part::GeomCircle' for q in c): ring|={e.hashCode() for e in w.Edges}; L+=['0','CIRCLE','8','CUT','10','%.4f'%c[0].Center.x,'20','%.4f'%c[0].Center.y,'40','%.4f'%(c[0].Radius-.1)]      # 0.2 mm under size, reamed after welding
    for e in g.Edges:
        if e.hashCode() in ring: continue
        c=e.Curve; a,b=e.Vertexes[0].Point,e.Vertexes[-1].Point; n+=1
        if c.TypeId=='Part::GeomLine': L+=['0','LINE','8','CUT','10','%.4f'%a.x,'20','%.4f'%a.y,'11','%.4f'%b.x,'21','%.4f'%b.y]
        elif c.TypeId=='Part::GeomCircle' and e.isClosed(): L+=['0','CIRCLE','8','CUT','10','%.4f'%c.Center.x,'20','%.4f'%c.Center.y,'40','%.4f'%c.Radius]
        else:
            q=e.discretize(Deflection=.02); L+=['0','POLYLINE','8','CUT','66','1','70','0']
            for p in q: L+=['0','VERTEX','8','CUT','10','%.4f'%p.x,'20','%.4f'%p.y]
            L+=['0','SEQEND']
    open(path,'w').write('\n'.join(L+['0','ENDSEC','0','EOF',''])); return n
d=A.openDocument(os.path.join(R,'cad','aBAJA_2027_RevB.FCStd')); rows=[]
for x in d.Objects:
    if x.TypeId!='Part::Feature' or not(k:=kind(x.Label)): continue
    s=x.Shape.copy(); n=x.Label; D=os.path.join(O,k); os.makedirs(D,exist_ok=True); s=s.removeSplitter() if k in('laser','sheet') else s; bodies=sorted(s.Solids,key=lambda q:-q.Volume); bodies=[q for q in bodies if q.Volume>.02*bodies[0].Volume]; parts=[(n,s)] if not(k in('laser','sheet') and len(bodies)>1) else [('%s_%d'%(n,i+1),b) for i,b in enumerate(bodies)]
    if not parts: continue
    for m,b in parts:
        f=flat(b,.3 if 'Bracket' in m else .06) if k in('laser','sheet') else None   # brackets are notched for the tube: the outline is the longer face
        if f: nrm=f[1]; o=f[0].CenterOfMass; e=max([q for q in f[0].Edges],key=lambda q:q.Length); u=(e.Vertexes[-1].Point-e.Vertexes[0].Point) if len(e.Vertexes)>1 else (V(1,0,0)-nrm*nrm.x)
        elif k=='tube' or k in('lathe','gear'):
            cy=[q for q in b.Faces if q.Surface.TypeId=='Part::GeomCylinder']; nrm=max(cy,key=lambda q:q.Area).Surface.Axis if cy else V(0,0,1); o=com(b); u=V(1,0,0)-nrm*nrm.x
        else: nrm=V(0,0,1); o=com(b); u=V(1,0,0)
        if u.Length<.2: u=V(0,1,0)-nrm*nrm.y
        u=(u-nrm*u.dot(nrm)).normalize(); w=nrm.cross(u); P=A.Placement(A.Matrix(u.x,w.x,nrm.x,o.x,u.y,w.y,nrm.y,o.y,u.z,w.z,nrm.z,o.z,0,0,0,1)).inverse(); q=b.copy(); q.Placement=P.multiply(q.Placement); bb=q.optimalBoundingBox(False)
        F=['cad/parts/%s/%s.step'%(k,m),'cad/parts/%s/%s.stl'%(k,m)]; q.exportStep(os.path.join(R,F[0])); MeshPart.meshFromShape(Shape=q,LinearDeflection=.08,AngularDeflection=.3).write(os.path.join(R,F[1])); hol=''
        if f: F.append('cad/parts/%s/%s.dxf'%(k,m)); dxf(os.path.join(R,F[2]),f[0],P,'Bracket' in m)
        rows.append([k,x.Label,m,round(b.Volume/1000,1),'%.0f x %.0f x %.1f'%(bb.XLength,bb.YLength,f[2] if f else bb.ZLength),len(b.Solids),'yes' if f else '',' '.join(F)])
rows.sort(); w=csv.writer(open(os.path.join(R,'parts','part_files.csv'),'w',newline='')); w.writerow('process,cad_name,file_name,volume_cm3,size_mm,bodies,flat,files'.split(',')); w.writerows(rows)
c={}; [c.__setitem__(r[0],c.get(r[0],0)+1) for r in rows]; print('PARTS',len(rows),c,'DXF',sum(r[6]=='yes' for r in rows))
print('NOFLAT',[r[2] for r in rows if r[0] in('laser','sheet') and not r[6]])
