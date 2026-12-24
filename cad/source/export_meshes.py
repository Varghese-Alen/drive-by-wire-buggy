"""Writes one OBJ per part (metres) from the FreeCAD model, for renders and the 3D viewer. Run with freecadcmd; set ABAJA_ROOT and MESH_OUT."""
import FreeCAD as A, os, json
R=os.environ['ABAJA_ROOT']; O=os.environ['MESH_OUT']; os.makedirs(O,exist_ok=True); d=A.openDocument(os.path.join(R,'cad','aBAJA_2027_RevB.FCStd')); n=0; idx={}
for x in d.Objects:
    if x.TypeId!='Part::Feature': continue
    v,k=x.Shape.tessellate(1.0 if x.Label.startswith('Tyre') else .25); g=x.InList[0].Label if x.InList else ''
    with open(os.path.join(O,x.Label+'.obj'),'w') as f:
        f.write('o %s\n'%x.Label+''.join('v %.6f %.6f %.6f\n'%(p.x/1000,p.y/1000,p.z/1000) for p in v)+''.join('f %d %d %d\n'%tuple(i+1 for i in q) for q in k))
    idx[x.Label]=g; n+=len(k)
json.dump(idx,open(os.path.join(O,'index.json'),'w')); print('parts',len(idx),'triangles',n)
