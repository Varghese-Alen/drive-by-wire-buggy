import FreeCAD as A, os, MeshPart, Part
R=os.environ['ABAJA_ROOT']; d=A.openDocument(os.path.join(R,'cad','aBAJA_2027_RevB.FCStd')); o={x.Label:x.Shape for x in d.Objects if x.TypeId=='Part::Feature'}
s=Part.Compound([o['Tyre_F_L'],o['Rim_F_L'],o['FrontHub_L']]); s.translate(A.Vector(-1447.8,-635,-285))
m=MeshPart.meshFromShape(Shape=s,LinearDeflection=1.5,AngularDeflection=.5); m.transform(A.Matrix(.001,0,0,0,0,.001,0,0,0,0,.001,0,0,0,0,1)); m.write(os.path.join(R,'08-simulation','carmaker','wheel_front_left.stl')); print('wheel',m.CountFacets,m.BoundBox)
