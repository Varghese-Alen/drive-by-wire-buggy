"""Collects the CarMaker inputs from the design files. Run after build_cad.py and abaja_sim.m."""
import json,csv,os,shutil
here=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(here,'..','..','02-suspension','data'); S=json.load(open(os.path.join(here,'..','results.json'))); H=json.load(open(os.path.join(D,'hardpoints.json')))
T=[r for r in csv.DictReader(open(os.path.join(here,'..','..','parts','mass_table.csv')))]; X0=float(open(os.path.join(here,'fr1_offset_mm.txt')).read())/1000
wheel=('Rim_','Tyre_','FrontHub','RearHub','FrontDisc'); carr=('Knuckle','StubAxle','FrontCaliper','RearUpright')
def grp(rows):
    m=sum(float(r['mass_kg']) for r in rows); c=[sum(float(r['mass_kg'])*float(r[k]) for r in rows)/m/1000 for k in('x_mm','y_mm','z_mm')]; I=[0]*3
    for r in rows:
        q=float(r['mass_kg']); d=[float(r[k])/1000-c[i] for i,k in enumerate(('x_mm','y_mm','z_mm'))]
        for i,k in enumerate(('Ixx_kgm2','Iyy_kgm2','Izz_kgm2')): I[i]+=float(r[k])+q*sum(d[j]**2 for j in range(3) if j!=i)
    return m,[c[0]+X0,c[1],c[2]],I
sel=lambda ks,suf=None:[r for r in T if r['part'].startswith(ks) and (suf is None or r['part'].endswith('_L')) and (suf is None or (float(r['x_mm'])>700)==(suf=='F'))]
parts={'Body (sprung, no driver)':grp([r for r in T if not r['part'].startswith(wheel+carr)])}
for s in 'FR': parts['Wheel carrier '+s+'L']=grp(sel(carr,s)); parts['Wheel '+s+'L']=grp(sel(wheel,s))
rows=[]; a=lambda sec,n,v,u,src:rows.append((sec,n,v,u,src))
f3=lambda v:' '.join('%.3f'%x for x in v)
for n,(m,c,I) in parts.items(): a('Bodies',n+' mass','%.2f'%m,'kg','CAD'); a('Bodies',n+' position in Fr1 (x y z)',f3(c),'m','CAD'); a('Bodies',n+' inertia (Ixx Iyy Izz)',f3(I),'kg m2','CAD; products of inertia not computed')
a('Bodies','Driver (trim load) mass / position','75 / %s'%f3((0.66+X0,0,0.64)),'kg / m','ASSUMED seated CG')
v=H['vehicle']; r=H['results']
a('Vehicle','Wheelbase','%.4f'%(v['wheelbase']/1000),'m','design'); a('Vehicle','Track front / rear','%.4f / %.4f'%(v['trackF']/1000,v['trackR']/1000),'m','design')
a('Vehicle','Fr1 origin','%.3f m behind the rear axle, on the ground'%X0,'','CAD')
for i,s in enumerate(('front','rear')):
    a('Suspension','Spring rate at shock '+s,'%.0f'%S['spring_rate_Npm'][i],'N/m','sized for %.1f Hz'%(1.5,1.7)[i]); a('Suspension','Motion ratio (shock/wheel) '+s,'%.3f'%(r['MRf'],r['MRr'])[i],'-','kinematics')
    a('Suspension','Damping at shock '+s,'%.0f'%S['damper_shock_Nspm'][i],'N s/m','sized for 0.35 critical; TEST the real shock'); a('Suspension','Shock length at design height '+s,'%.1f'%(r['shockF'],r['shockR'])[i],'mm','kinematics')
a('Suspension','Bump / rebound travel','100 / 75','mm','design'); a('Suspension','Kinematics table front','kin_front.csv','','MATLAB'); a('Suspension','Kinematics table rear','kin_rear.csv','','MATLAB'); a('Suspension','Stabiliser bars','none','','design')
a('Steering','Type','rack and pinion',''+'','design'); a('Steering','Rack travel each way','%.1f'%v['rackTravel'],'mm','design'); a('Steering','Pinion pitch radius','%.1f'%v['pinionR'],'mm','design, module 2, 20 teeth'); a('Steering','Rack travel per wheel angle','%.5f'%(v['pinionR']/1000),'m/rad','design')
a('Steering','Column angle per road wheel angle','%.2f'%r['steer_ratio'],'-','kinematics'); a('Steering','Steer kinematics table','kin_steer.csv','','MATLAB')
a('Brake','Pressure to brake torque front / rear, per wheel','4.0 / 2.3','Nm/bar','assumed for motorcycle calipers'); a('Brake','Tandem master cylinder bore','20.6','mm','design'); a('Brake','Pedal ratio','%.2f'%(217/45),'-','CAD'); a('Brake','Brake-by-wire first-order lag used here','0.06','s','ASSUMED; measure on rig')
a('Tires','Size','23x7-10; unloaded radius 0.292; loaded 0.285','m','design'); a('Tires','Tyre model data','MISSING','','No measured data. Use the CarMaker tyre generator, then correct from test')
a('Powertrain','Layout','single motor, rear axle, fixed ratio, no differential','','design'); a('Powertrain','Overall ratio','10.24','-','design, 20:64 twice'); a('Powertrain','Motor peak torque / power','45 / 7.5','Nm / kW','TARGET for purchase'); a('Powertrain','Battery','51.2 V, 60 Ah, power held to 8.5 kW','','TARGET; rule limit 9 kW, 60 V'); a('Powertrain','Driveline efficiency','0.92','-','ASSUMED')
a('Powertrain','Autonomous speed limit','30 km/h; reverse 10 km/h','','Rule D.3.2')
for n,p in (('Stereo camera',(866,0,1422)),('Radar',(1680,0,607)),('GNSS antenna',(500,0,1518)),('Front hitch',(1706,0,506))): a('Sensors',n+' position in Fr1',f3((p[0]/1000+X0,p[1]/1000,p[2]/1000)),'m','CAD')
with open(os.path.join(here,'CarMaker_parameters.csv'),'w',newline='') as f: w=csv.writer(f); w.writerow(['CarMaker_section','parameter','value','unit','source_or_status']); w.writerows(rows)
for k in ('front','rear','steer'): shutil.copy(os.path.join(D,'kin_%s.csv'%k),here)
print(len(rows),'parameters'); [print(' | '.join(x)) for x in rows[:16]]
