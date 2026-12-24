"""Blender 5.3 Cycles renders of the CAD meshes. blender -b -P render.py -- <mesh folder> <out folder> <mode> [args]
modes: still <name> <samples> | spin <first> <last> <count> <samples> | explode <first> <last> <count> <samples>"""
import bpy,sys,os,json,math
from mathutils import Vector as V
a=sys.argv[sys.argv.index('--')+1:]; MESH,OUT,mode=a[:3]; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; idx=json.load(open(os.path.join(MESH,'index.json')))
import csv   # part groups come from the mass table
G={q['part']:q['group'] for q in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','parts','mass_table.csv'),encoding='utf-8-sig'))}; idx={n:G.get(n,g) for n,g in idx.items()}; print('ungrouped',[n for n in idx if n not in G])
def mat(name,col,metal=0,rough=.4,coat=0,emit=0,bump=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; b=next(x for x in n.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    if bump: t=n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=bump; q=n.nodes.new('ShaderNodeBump'); q.inputs['Strength'].default_value=.12; n.links.new(t.outputs[0],q.inputs['Height']); n.links.new(q.outputs[0],b.inputs['Normal'])
    return m
M=dict(frame=mat('frame',(.012,.013,.015),.2,.32,.6),plum=mat('plum',(.085,.012,.022),.1,.3,.8),alu=mat('alu',(.55,.56,.58),1,.34),steel=mat('steel',(.35,.35,.36),1,.3),disc=mat('disc',(.5,.5,.51),1,.22),rubber=mat('rubber',(.012,.012,.012),0,.82,bump=220),
 panel=mat('panel',(.10,.014,.028),0,.38,.5),roof=mat('roof',(.02,.021,.022),0,.5),black=mat('black',(.015,.015,.016),0,.42),seat=mat('seat',(.030,.029,.028),0,.75,bump=400),gold=mat('gold',(.62,.40,.13),1,.3),servo=mat('servo',(.02,.022,.025),.6,.35),battery=mat('battery',(.62,.50,.33),0,.4),box=mat('box',(.05,.055,.06),.7,.4),orange=mat('orange',(.75,.18,.02),0,.4),red=mat('red',(.6,.012,.012),0,.3,.5),blue=mat('blue',(.01,.10,.75),0,.2,emit=1.5),redl=mat('redl',(.8,.02,.01),0,.2,emit=1),white=mat('white',(.75,.74,.71),0,.35),lens=mat('lens',(.01,.012,.02),0,.05,1))
R=[('SBW_Belt','rubber'),('BBW_Belt_','rubber'),('BBW_BeltCover','servo'),('SBW_Servo','servo'),('BBW_Servo','servo'),('SBW_Planetary','alu'),('SBW_Pulley','alu'),('BBW_Pulley','alu'),('SBW_Clutch','plum'),('SBW_Angle','box'),('BBW_ScrewH','alu'),('BBW_','steel'),('MC_','alu'),('RackHousing','alu'),('Rack','steel'),('Pinion','steel'),('Tyre','rubber'),('Rim','alu'),('Firewall','alu'),('Skid','alu'),('Roof','roof'),('SidePanel','panel'),('LowerArm','plum'),('UpperArm','plum'),('H_Arm','plum'),('UpperLink','plum'),('Knuckle','alu'),('RearUpright','alu'),('FrontHub','steel'),('RearHub','steel'),('StubAxle','steel'),('FrontDisc','disc'),('RearInboardDisc','disc'),('FrontCaliper','red'),('RearCaliper','red'),('AirShock','gold'),('Bracket','frame'),('Gearbox_Bear','steel'),('GearboxCover','alu'),('Gearbox','alu'),('Gear_','steel'),('GearShaft','steel'),('Motor_PMSM','servo'),('HalfShaft','steel'),('BatteryTray','alu'),('Battery','battery'),('MotorController','box'),('DCDC','box'),('AIR_','orange'),('RackHousing','alu'),('Rack','steel'),('TieRod','steel'),('LowerColumn','steel'),('UpperColumn','steel'),('SteeringWheel','black'),('SBW_Clutch','red'),('SBW_Belt','alu'),('SBW_Servo','servo'),('SteeringEncoder','blue'),('BrakePedal','alu'),('AccelPedal','alu'),('Tandem','alu'),('Reservoir','white'),('BBW_Servo','servo'),('BBW_Ball','alu'),('BBW_','red'),('Seat','seat'),('Harness','red'),('FireExt','red'),('Dashboard','black'),('KillSwitch','red'),('SVC_','box'),('LLC_','box'),('Stereo','lens'),('Radar','lens'),('GNSS_Ant','white'),('GNSS','box'),('ASAL_Blue','blue'),('TSAL','redl'),('BrakeLight','redl'),('Reverse','white')]
O={}
for n,g in idx.items():
    if n.startswith('Wiring'): continue
    bpy.ops.wm.obj_import(filepath=os.path.join(MESH,n+'.obj'),forward_axis='Y',up_axis='Z'); o=bpy.context.selected_objects[0]; o.name=n; o.data.materials.clear()
    k=next((m for p,m in R if n.startswith(p)),'frame'); o.data.materials.append(M[k])
    bpy.context.view_layer.objects.active=o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_auto_smooth(angle=math.radians(28)); O[n]=(o,g)
root=bpy.data.objects.new('car',None); S.collection.objects.link(root); C=V((.724,0,0))
for o,_ in O.values(): o.parent=root
S.render.engine='CYCLES'; cy=S.cycles; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=6; cy.adaptive_threshold=.03; cy.transparent_max_bounces=64; S.render.use_persistent_data=True
try:
    p=bpy.context.preferences.addons['cycles'].preferences
    for t in('OPTIX','CUDA'):
        try: p.compute_device_type=t; p.get_devices(); break
        except Exception: pass
    for d in p.devices: d.use=d.type!='CPU'
    cy.device='GPU'
except Exception as e: print('gpu',e)
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; bg=next(x for x in W.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.80,.72,.61,1); bg.inputs[1].default_value=.55
fl=bpy.data.materials.new('floor'); fl.use_nodes=True; b=next(x for x in fl.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.66,.56,.44,1); b.inputs['Roughness'].default_value=.55
def sweep():
    pts=[(-9,0),(5,0)]+[(5+2.5*math.sin(t*math.pi/20),2.5-2.5*math.cos(t*math.pi/20)) for t in range(1,11)]+[(7.5,9)]; vs=[];fs=[]
    for i,(x,z) in enumerate(pts): vs+=[(-14,x,z),(14,x,z)]
    for i in range(len(pts)-1): fs.append((2*i,2*i+1,2*i+3,2*i+2))
    me=bpy.data.meshes.new('floor'); me.from_pydata(vs,[],fs); [setattr(q,'use_smooth',True) for q in me.polygons]; o=bpy.data.objects.new('floor',me); S.collection.objects.link(o); me.materials.append(fl); return o
floor=sweep(); rig=bpy.data.objects.new('rig',None); S.collection.objects.link(rig)
def area(loc,size,power,col,to=(0,0,.6)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=power; l.color=col; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(o); o.parent=rig
area((-3.2,-2.6,3.6),(2.6,2.6),230,(1,.95,.88)); area((3.6,-1.2,2.2),(1.2,3),90,(.86,.92,1)); area((.5,3.2,3.2),(4,1.2),190,(1,.97,.93)); area((0,-.3,4.4),(3,1.6),110,(1,1,1))
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); S.camera=co; cam.dof.use_dof=False
def view(az,el,dist,look=(0,0,.62),lens=70,off=(0,0)):   # camera stays at -Y side of the studio; the car turns
    root.rotation_euler=(0,0,math.radians(az)); r=root.rotation_euler.to_matrix(); root.location=-(r@C); e=math.radians(el); L=V(look); co.location=L+V((0,-dist*math.cos(e),dist*math.sin(e))); co.rotation_euler=(L-co.location).to_track_quat('-Z','Y').to_euler(); cam.lens=lens; cam.shift_x,cam.shift_y=off
def res(w,h): S.render.resolution_x,S.render.resolution_y=w,h
def shot(name,samples,q=92): cy.samples=samples; S.render.image_settings.file_format='WEBP'; S.render.image_settings.quality=q; S.render.filepath=os.path.join(OUT,name); bpy.ops.render.render(write_still=True); print('RENDERED',name,flush=True)
def only(f,ghost=True):   # full colour for chosen parts, others faint
    g=bpy.data.materials.get('ghost')
    if not g:
        g=bpy.data.materials.new('ghost'); g.use_nodes=True; t=g.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.42,.37,.31,1); b.inputs['Alpha'].default_value=.10; b.inputs['Roughness'].default_value=.6
    for n,(o,gr) in O.items():
        if f(n,gr): continue
        if ghost and gr in('01_RollCage','06_Wheels'): o.data.materials[0]=g; o.visible_shadow=False
        else: o.hide_render=True
def world(p): return root.matrix_world@V(p)
def aim(p,az,el,dist,lens=70):  # look at a point given in vehicle metres
    view(az,el,dist); bpy.context.view_layer.update(); view(az,el,dist,look=tuple(world(p)),lens=lens)
def apart():   # how far each part moves in the taken apart view
    D={}
    sh={'01_RollCage':(0,0,0),'02_Panels':(0,0,0),'03_FrontSuspension':(.45,0,0),'04_RearSuspension':(-.45,0,0),'05_Brakes':(0,0,-.0),'06_Wheels':(0,0,0),'07_Powertrain':(-.75,0,.45),'08_Steering_SBW':(.35,0,.75),'09_Cockpit':(0,0,.55),'10_Autonomy':(-.2,0,.7)}
    for n,(o,g) in O.items():
        d=V(sh.get(g,(0,0,0))); s=1 if n.endswith('_L') else -1 if n.endswith('_R') else 0; fr=1 if ('_F' in n or n.startswith('Front')) else -1
        if g=='06_Wheels': d=V((.45*fr,.75*s,0))
        elif g in('03_FrontSuspension','04_RearSuspension'): d+=V((0,.40*s,0))
        elif n.startswith('Front') and g=='05_Brakes': d=V((.45,.55*s,0))
        elif n.startswith('RearInb') or n.startswith('RearCal') : d=V((-.75,.25,.45))
        elif g=='05_Brakes': d=V((.35,-.1,.75))
        elif n.startswith('SidePanel'): d=V((0,.55*s,0))
        elif n.startswith('Roof'): d=V((0,0,.35))
        elif n.startswith('Firewall'): d=V((-.30,0,.15))
        elif n.startswith('Skid'): d=V((0,0,0))
        elif n.startswith(('GNSS_Ant','Stereo','ASAL','TSAL')): d=V((0,0,.55))
        D[n]=d
    return D
if mode=='spin':
    i0,i1,n,sm=map(int,a[3:7]); res(1280,720)
    for i in range(i0,i1): view(-35+i*360/n,11,7.4,(0,0,.74),62); shot('spin_%02d.webp'%i,sm,84)
elif mode=='explode':   # the car comes apart: frame 0 is whole, the last frame is fully apart
    from bpy_extras.object_utils import world_to_camera_view as proj
    i0,i1,n,sm=map(int,a[3:7]); res(1280,800); D=apart(); P0={k:o.location.copy() for k,(o,_) in O.items()}
    for i in range(i0,i1):
        t=i/(n-1); t=t*t*(3-2*t)
        for k,(o,_) in O.items(): o.location=P0[k]+D[k]*t
        view(-64+24*t,11+9*t,7.6+3.6*t,(0,0,.74+.06*t),66); shot('ex_%02d.webp'%i,sm,94)
    bpy.context.view_layer.update()
    for k,(o,_) in O.items():
        if k.startswith(('Tyre','Battery','Motor','Steering','BBW_S','SBW_S','Roof','LowerArm','AirShock','Stereo','GNSS','Brake','Front','H_Arm')) : c=sum((o.matrix_world@V(v) for v in o.bound_box),V())/8; r=proj(S,co,c); print('AT',k,round(r.x*100,1),round(100-r.y*100,1))
else:
    res(1920,1080); grp=lambda *k:(lambda n,g:any(n.startswith(q) or g==q for q in k))
    BASE={n:(o.location.copy(),o.data.materials[0],o.hide_render) for n,(o,_) in O.items()}
    for name in a[3].split(','):
     sm=int(a[4])
     for n,(o,_) in O.items(): o.location,o.data.materials[0],o.hide_render=BASE[n]; o.visible_shadow=True
     if name=='hero': view(-38,9,7.6,(0,0,.74),66)
     elif name=='rear': view(142,14,7.6,(0,0,.72),66)
     elif name=='side': view(0,3,7.0,(0,0,.70),75)
     elif name=='top': floor.location.z=0; view(0,78,7.4,(0,0,.5),75)
     elif name=='front_suspension': aim((1.44,.40,.44),-62,12,2.6,70)
     elif name=='rear_suspension': O['Tyre_R_L'][0].hide_render=True; O['Rim_R_L'][0].hide_render=True; aim((.02,.40,.38),-160,24,2.3,70)
     elif name=='steering': only(grp('08_Steering_SBW','Knuckle','UpperArm','LowerArm','Dashboard','DASHX')); aim((1.33,0,.62),-48,24,3.5,70)
     elif name=='brakes': only(grp('05_Brakes','HalfShaft','Gearbox','Knuckle','RearUpright')); aim((.80,0,.38),-32,30,5.2,70)
     elif name=='drive': only(grp('07_Powertrain','RearInboardDisc','RearCaliper','RearUpright','RearHub','H_Arm')); aim((.10,0,.45),145,24,2.9,70)
     elif name=='autonomy': only(grp('10_Autonomy','08_Steering_SBW','BBW_')); view(-38,14,7.4,(0,0,.76),66)
     elif name=='frame': only(grp('01_RollCage'),False); view(-38,12,7.4,(0,0,.74),66)
     elif name=='exploded':
         for n,d in apart().items(): O[n][0].location=O[n][0].location+d
         view(-40,20,11.2,(0,0,.80),66)
     shot(name+'.webp',sm)
