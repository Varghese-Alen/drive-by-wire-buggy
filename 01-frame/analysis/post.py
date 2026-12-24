"""Combine axial, bending and torsion at both element ends into von Mises stress; write fea_summary.csv."""
import sys,os,math,csv; here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(here,'..','..','cad','source')); import frame as f
Sy=435.0; rows=[]
def near(p):
    best=('',1e9)
    for n,q,_,_ in f.tubes:
        for a,b in zip(q,q[1:]):
            t=max(0,min(1,sum((p[i]-a[i])*(b[i]-a[i]) for i in range(3))/f.dist(a,b)**2)); d=f.dist(p,f.lerp(a,b,t)); best=min(best,(n,d),key=lambda z:z[1])
    return best[0]
for c in ('front','rear','side','roll','torsion','bump3g','bump3g_rear'):
    u=None; mx=(0,None); n=0; over=0
    for r in csv.reader(open(os.path.join(sys.argv[1],c+'.csv'))):
        if r[0].strip()=='H':
            if u is None: u=[float(x) for x in r[1:3]]
            continue
        v=[float(x) for x in r[1:]]; sec=(f.PRI,f.SEC,f.SEC2,f.PRI2,f.SEC3)[round(v[11])-1]; I,_=f.sect(sec); n+=1; e=0
        for k,tq in ((0,6),(3,7)):
            s=abs(v[k])+math.hypot(v[k+1],v[k+2]); tau=abs(v[tq])*sec[0]/2/(2*I); e=max(e,math.sqrt(s*s+3*tau*tau))
        over+=e>Sy
        if e>mx[0]: mx=(e,near(v[8:11]),[round(x) for x in v[8:11]])
    rows.append([c,round(u[0],2),round(mx[0]),round(Sy/mx[0],2),mx[1],'%d %d %d'%tuple(mx[2]),n,over])
    if c=='torsion':
        w=2*f.atx(f.L['D'],f.L['G'],1440)[1]; th=math.degrees(math.atan(2*abs(u[1])/w)); print('torsional stiffness %.0f N.m/deg (couple %.0f N.m, %.3f deg)'%(1000*w/1000/th,w,th))
with open(os.path.join(here,'fea_summary.csv'),'w',newline='') as fh:
    w=csv.writer(fh); w.writerow('case,max_displacement_mm,max_stress_MPa,safety_factor_on_435MPa,tube,location_xyz_mm,elements,elements_over_yield'.split(',')); w.writerows(rows)
for r in rows: print(*r)
