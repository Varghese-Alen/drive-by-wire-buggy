import FreeCAD as A, os
R=os.environ['ABAJA_ROOT']; d=A.openDocument(os.path.join(R,'cad','aBAJA_2027_RevB.FCStd')); o=[x for x in d.Objects if x.TypeId=='Part::Feature']
import json; col=json.load(open(os.path.join(R,'cad','source','colours.json'))); xmin=min(x.Shape.BoundBox.XMin for x in o); off=-xmin; C=os.path.join(R,'08-simulation','carmaker'); open(os.path.join(C,'fr1_offset_mm.txt'),'w').write('%.1f'%off)
n=0;t=0
with open(os.path.join(C,'aBAJA_2027_body.obj'),'w') as f, open(os.path.join(C,'aBAJA_2027_body.mtl'),'w') as m:
    f.write('# metres, CarMaker Fr1: origin at rearmost point on ground, x forward, z up. Wheels and hubs excluded.\nmtllib aBAJA_2027_body.mtl\n')
    for x in o:
        if x.Label.startswith(('Rim_','Tyre_','FrontHub','StubAxle','RearHub')): continue
        if x.Label.startswith(('Gear_','GearShaft','Gearbox_Bear','MC_')) and x.Label!='MC_Body' or x.Label.startswith(('SBW_','BBW_')) and not any(q in x.Label for q in('Housing','Cover','Case','Magnet','Belt','PushTube','PushLink','LostMotion')) or 'Magnets' in x.Label: continue   # hidden inside other parts
        v,k=x.Shape.tessellate(2.5); c=col.get(x.Label,(.6,.6,.6)); m.write('newmtl %s\nKd %.2f %.2f %.2f\n'%((x.Label,)+tuple(c))); f.write('o %s\nusemtl %s\n'%(x.Label,x.Label))
        for p in v: f.write('v %.5f %.5f %.5f\n'%((p.x+off)/1000,p.y/1000,p.z/1000))
        for q in k: f.write('f %d %d %d\n'%tuple(i+1+n for i in q))
        n+=len(v); t+=len(k)
print('Fr1 offset',off,'triangles',t)
