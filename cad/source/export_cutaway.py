"""Cuts the by-wire units open and writes one STL per part (car millimetres) with colour and motion data. Run with freecadcmd; set ABAJA_ROOT."""
import FreeCAD as A, Part, Mesh, MeshPart, os, json, sys
from FreeCAD import Vector as V
R=os.environ['ABAJA_ROOT']; O=os.path.join(R,'cad','bywire_cutaway'); os.makedirs(O,exist_ok=True); [os.remove(os.path.join(O,f)) for f in os.listdir(O) if f.endswith('.stl')]
d=A.openDocument(os.path.join(R,'cad','aBAJA_2027_RevB.FCStd')); P={x.Label:x.Shape for x in d.Objects if x.TypeId=='Part::Feature'}; M=json.load(open(os.path.join(R,'cad','source','bywire_motion.json'))); C=json.load(open(os.path.join(R,'cad','source','colours.json'))); out={}
def half(at,n,s=900):   # block that removes everything on the +n side of the point
    n=V(*n).normalize(); u=V(0,1,0).cross(n); u=u if u.Length>.1 else V(1,0,0).cross(n); u.normalize(); w=n.cross(u); a=V(*at); q=[a+u*(i*s)+w*(j*s) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; return Part.Face(Part.makePolygon(q+[q[0]])).extrude(n*s)
ax=V(*M['SBW_Clutch_Rotor']['axis']); sd=(V(*M['SBW_Pulley_20T']['at'])-V(*M['SBW_Clutch_Rotor']['at'])).normalize(); nS=ax.cross(sd); nS=nS if nS.y<0 else nS*-1   # open towards the right side of the car
kS=half(M['SBW_Clutch_Rotor']['at'],nS); kB=half(M['BBW_ScrewHousing']['at'],(0,0,1)); kM=half(M['MC_Body']['at'],(0,-1,0)); kR=half((M['Rack']['at'][0]-0,0,M['Rack']['at'][2]),list(V(*M['Pinion_20T']['axis'])*1))
FIX=('Housing','StatorIron','Windings','RearCover','RingGear','Clutch_','PulleyBearings','ScrewHousing','ScrewBearings','BeltCover','RodSeal','AngleSensor_Case','DriveBoard')
TURN=('SBW_Pulley_60T','BBW_BallNut','BBW_PushTube','SBW_PulleySleeve','BBW_Servo_Rotor','SBW_Servo_Rotor')
for n in list(M)+['RackHousing','LowerColumn','UpperColumn','BrakePedal_Al','BBW_LostMotionLink']:
    s=P[n]; cut=None; g='steer' if n.startswith('SBW_') or n in('RackHousing','LowerColumn','UpperColumn','Rack','Pinion_20T') else 'brake'
    if n.startswith('SBW_') and any(k in n for k in FIX+TURN): cut=s.cut(kS)
    elif n.startswith('BBW_') and any(k in n for k in FIX+TURN): cut=s.cut(kB)
    elif n in('MC_Body',): cut=s.cut(kM)
    elif n=='RackHousing': cut=s.cut(kR)
    for tag,q in(('whole',s),('cut',cut)):
        if q is None or tag=='whole' and cut is not None and (n in('RackHousing','MC_Body') or any(k in n for k in FIX) and 'Clutch_Rotor' not in n and 'Armature' not in n): continue
        m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.12,AngularDeflection=.35); m.write(os.path.join(O,'%s__%s.stl'%(n,tag))); out.setdefault(n,dict(unit=g,colour=C[n],**M.get(n,dict(kind='fix',at=[0,0,0],axis=[0,0,1])),files=[]))['files'].append('%s__%s.stl'%(n,tag))
out['_view']=dict(steer_open=list(nS),steer_servo=list(sd),steer_axis=list(ax)); json.dump(out,open(os.path.join(O,'parts.json'),'w'),indent=0); print('STL',sum(f.endswith('.stl') for f in os.listdir(O)),'MB %.1f'%(sum(os.path.getsize(os.path.join(O,f)) for f in os.listdir(O))/1e6))
