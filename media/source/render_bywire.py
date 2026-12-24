"""Blender Cycles renders of the opened by-wire units, straight from the CAD meshes. blender -b -P render_bywire.py -- <stl folder> <out folder> <names> <samples>"""
import bpy,sys,os,json,math
from mathutils import Vector as V, Matrix
a=sys.argv[sys.argv.index('--')+1:]; D,OUT,names,sm=a[0],a[1],a[2].split(','),int(a[3]); J=json.load(open(os.path.join(D,'parts.json'))); view_=J.pop('_view'); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; Q={}
lin=lambda c:tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
for n,p in J.items():
    f=next((q for q in p['files'] if q.endswith('__cut.stl')),p['files'][0]); bpy.ops.wm.stl_import(filepath=os.path.join(D,f),global_scale=.001); o=bpy.context.selected_objects[0]; o.name=n; c=lin(p['colour']); g=sum(c)/3
    metal=0 if any(k in n for k in('Belt_','Board','Seals','RodSeal','AngleSensor_Case')) else .85; m=bpy.data.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=.38 if metal else .6
    o.data.materials.clear(); o.data.materials.append(m); bpy.context.view_layer.objects.active=o; bpy.ops.object.shade_auto_smooth(angle=math.radians(25)); Q[n]=(o,p)
S.render.engine='CYCLES'; cy=S.cycles; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.samples=sm; cy.max_bounces=6
try:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices(); [setattr(d,'use',d.type!='CPU') for d in p.devices]; cy.device='GPU'
except Exception as e: print('gpu',e)
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; bg=next(x for x in W.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.90,.80,.68,1); bg.inputs[1].default_value=.9
S.render.film_transparent=False; cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co; S.render.resolution_x,S.render.resolution_y=1920,1080; L=[]
def shoot(name,show,to,frm,up,dist,lens=85,sh=(0,0)):
    for n,(o,p) in Q.items(): o.hide_render=not show(n,p)
    to=V(to)/1000; f=V(frm).normalized(); co.location=to+f*dist; z=f; x=V(up).cross(z).normalized(); y=z.cross(x); R=Matrix((x,y,z)).transposed(); co.rotation_euler=R.to_euler(); cam.lens=lens; cam.clip_start=.01; cam.shift_x,cam.shift_y=sh
    for l in L: bpy.data.objects.remove(l)
    L.clear()
    for dx,dy,dz,sz,pw in((-.7,.7,.7,.5,13),(.9,.3,.6,.35,6),(0,1.0,-.1,.8,9)):
        l=bpy.data.lights.new('a','AREA'); l.size=sz; l.energy=pw; q=bpy.data.objects.new('a',l); q.location=to+x*dx+y*dy+z*dz; q.rotation_euler=(to-q.location).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(q); L.append(q)
    S.render.image_settings.file_format='WEBP'; S.render.image_settings.quality=92; S.render.filepath=os.path.join(OUT,name+'.webp'); bpy.ops.render.render(write_still=True); print('RENDERED',name,flush=True)
n0=V(view_['steer_open']); sd=V(view_['steer_servo']); ax=V(view_['steer_axis']); K=V(J['SBW_Clutch_Rotor']['at']); SV=V(J['SBW_Pulley_20T']['at'])
sbw=lambda n,p:n.startswith('SBW_') and 'Angle' not in n; col=lambda n,p:sbw(n,p) or n in('UpperColumn',)
for q in names:
    if q=='sbw_cutaway': shoot(q,col,(K+SV)/2-ax*55,n0+sd*.10+ax*.12,-1*sd,1.05,95)
    if q=='sbw_gears': shoot(q,lambda n,p:n.startswith(('SBW_Planetary','SBW_Pulley_20T','SBW_Servo')) ,SV-ax*70,n0*.75+ax*.95-sd*.15,-1*sd,.62,95)
    if q=='sbw_clutch': shoot(q,lambda n,p:n.startswith(('SBW_Clutch','SBW_Pulley','SBW_Belt')) or n=='UpperColumn',K+ax*8+sd*8,n0*.8+ax*.5-sd*.1,-1*sd,.52,90)
    if q=='sbw_rack': shoot(q,lambda n,p:n in('RackHousing','Rack','Pinion_20T','LowerColumn'),J['Pinion_20T']['at'],(V(J['Pinion_20T']['axis'])+V((0,-.55,.1))),(0,0,1),.62,90)
    if q=='bbw_cutaway': shoot(q,lambda n,p:p['unit']=='brake',(1315,-5,470),(.05,-.55,.95),(0,0,1),1.35,95)
    if q=='bbw_screw': shoot(q,lambda n,p:n.startswith('BBW_') and 'Servo_' not in n,(1215,-10,480),(-.1,-.35,.95),(0,0,1),.66,90)
    if q=='bbw_master': shoot(q,lambda n,p:n.startswith('MC_') or n=='BrakePedal_Al',(1452,-55,400),(-.15,-1,.35),(0,0,1),.42,90)
