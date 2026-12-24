"""Every CAD part, left and right merged: component-list.csv. Reads mass_table.csv and 01-frame/tube_cut_list.csv."""
import csv,os,re
h=os.path.dirname(os.path.abspath(__file__)); T=list(csv.DictReader(open(os.path.join(h,'mass_table.csv'),encoding='utf-8-sig')))
C={r['tube']:r for r in csv.DictReader(open(os.path.join(h,'..','01-frame','tube_cut_list.csv'),encoding='utf-8-sig'))}
S={'01':'1 Frame','02':'1 Frame','03':'2 Suspension','04':'2 Suspension','05':'4 Brakes','06':'2 Suspension','07':'5 Electric drive','08':'3 Steer-by-wire','09':'8 Cockpit and safety','10':'6 Self-driving'}
W={'SBW':'steer-by-wire','BBW':'brake-by-wire','DCDC':'DC-DC','AIR':'contactor','SVC':'main','Compute':'computer','IPX5':'','LLC':'low-level controller','CAN':'','ASAL':'auto lamp','TSAL':'traction-live lamp','Al':'aluminium','PP':'polypropylene','F':'front','R':'rear','7075':'7075','5pt':'5-point','3to1':'3:1','Accel':'accelerator','Tandem':'tandem'}
KEEP=('LFP','GNSS','INS','PMSM','RTK')
FIX={'ASAL_TSAL_Cage':'Lamp guard','ASAL_Blue':'Blue auto lamp','TSAL_Red':'Red traction-live lamp','H_Arm':'H-arm','GNSS_INS_Receiver':'GNSS and inertial unit','AIR_Fuse_Box':'Contactor and fuse box','AccelPedal_Al':'Accelerator pedal','BrakePedal_Al':'Brake pedal','Battery_16s_LFP_51V2_60Ah':'Battery, 16s LFP 51.2 V 60 Ah','Motor_PMSM_48V':'Traction motor, 48 V PMSM','ReverseLight_Alarm':'Reverse light and alarm','WiringHarness_Allowance':'Wiring loom (mass allowance)',
 'SVC_Compute_IPX5_Box':'Main computer in sealed box','LLC_CAN_Box':'Low-level controller in box','Harness_5pt':'Harness, 5 point','GearShaft_Middle_20T':'Gearbox middle shaft, 20 teeth','GearShaft_Input':'Gearbox input shaft','GearShaft_Output':'Gearbox output shaft','Reservoir_Dual':'Brake fluid reservoir, two chambers','DCDC_Converters':'DC converters','Pinion_20T':'Steering pinion, 20 teeth','Rack':'Steering rack'}
UNIT=[('SBW_Clutch_','Steering clutch: '),('SBW_Planetary_','Steering gearbox: '),('SBW_Servo_','Steering servo: '),('SBW_AngleSensor_','Column angle sensor: '),('SBW_','Steering drive: '),('BBW_Servo_','Brake servo: '),('BBW_','Brake drive: '),('MC_','Master cylinder: '),('Gear_','Gearbox: '),('Rim_F','Front rim'),('Rim_R','Rear rim'),('Tyre_F','Front tyre'),('Tyre_R','Rear tyre'),('AirShock_F','Front air shock'),('AirShock_R','Rear air shock')]
def words(n):
    n=re.sub(r'(?<=[a-z])(?=[A-Z])',' ',n); n=re.sub(r'(\d+)_5M',r'\1 mm, 5M',n); n=re.sub(r'_(\d+)T\b',r', \1 teeth',n); n=re.sub(r'(\d+)T_',r'\1 teeth ',n); o=[]
    for w in n.replace('_',' ').split(): o.append(W[w] if w in W else w if w in KEEP or w[0].isdigit() or any(c.isdigit() for c in w) else w.lower())
    return ' '.join(' '.join(o).split())
def nice(n):
    if n in FIX: return FIX[n]
    q=re.match(r'^Bracket_(\w+)$',n)
    if q: return 'Bracket for suspension point '+q.group(1)
    for a,b in UNIT:
        if n.startswith(a): return b+words(n[len(a):]) if b[-1]==' ' else b
    s=words(n); return s[0].upper()+s[1:]
rows={}
for r in T:
    p=r['part']; b=re.sub(r'_[LR](001)?$','',p); side=b!=p; k=(r['group'],b); m=float(r['mass_kg']); g=r['source']; c=C.get(p)
    if c: spec='%s tube %s x %s mm, %s mm%s'%(c['material'],c['OD_mm'],c['wall_mm'],c['max_cut_length_mm'],', %s bends'%c['bends'] if c['bends'] not in('0','') else ''); name='Frame tube '+b
    else: spec=''; name=nice(b)
    model='Typical inside of a bought unit' if 'typical' in g else 'Space block for a bought part' if ('envelope' in g or 'allowance' in g or re.search('Caliper|Reservoir|Contactor',b)) else 'Shape of a bought part' if re.match('Tyre|Rim|Gearbox_Bear|SBW_Belt|BBW_Belt_|SBW_PulleyB|FireExt|SteeringWheel|HalfShaft|BBW_(Screw_|ScrewBear|Ball|Rod)',b) else 'Designed here'
    q=rows.setdefault(k,[S[r['group'][:2]],name,spec,0,0,model,b,round(float(r['x_mm'])),round(abs(float(r['y_mm']))) if side else round(float(r['y_mm'])),round(float(r['z_mm']))]); q[3]+=1; q[4]+=m
with open(os.path.join(h,'component-list.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['system','component','specification','qty','total_mass_kg','cad_model','cad_name','x_mm','y_mm','z_mm']); O=sorted(rows.values(),key=lambda q:(q[0],-q[4]))
    for q in O: q[4]=round(q[4],3); w.writerow(q)
print(len(O),'components',sum(q[3] for q in O),'parts',round(sum(q[4] for q in O),1),'kg')
