"""Reads the ANSYS corner results: arm stresses, joint loads, compliance and the travel check."""
import csv,json,math,os,sys
here=os.path.dirname(os.path.abspath(__file__)); w=sys.argv[1]; data=os.path.join(here,'..','data'); meta=json.load(open(os.path.join(w,'meta.json'))); Sy=435.
rd=lambda f:[[x.strip() for x in r] for r in csv.reader(open(os.path.join(w,f)))]
def att(U,ax):   # wheel attitude change from three rigid points 100 mm apart: toe-in + , camber + = top out
    wc,t1,t2=U; s=[(b-a) for a,b in zip(wc,t2)]; f=[(b-a) for a,b in zip(wc,t1)]
    toe=math.degrees(-math.atan2(f[1],100+f[0])); cam=-math.degrees(math.asin((s[2])/100)); return toe,cam
S=[];J=[];K=[]
for n,m in meta.items():
    r=rd(n+'.csv'); U=[[float(x) for x in q[1:]] for q in r if q[0]=='U']; js=[[float(x) for x in q[1:]] for q in r if q[0]=='J']; sh=[float(q[1]) for q in r if q[0]=='K'][0]; ax=n[0]
    if m['tubes']:
        rows=rd(n+'_t.csv'); best={}
        for e,lab,od,t in m['tubes']:
            v=[float(x) for x in rows[e-1]]; t=min(t,od*.4995); I=math.pi/64*(od**4-(od-2*t)**4); s=0
            for k,tq in((0,6),(3,7)): a=abs(v[k])+math.hypot(v[k+1],v[k+2]); tau=abs(v[tq])*od/2/(2*I); s=max(s,math.sqrt(a*a+3*tau*tau))
            b=best.setdefault(lab,[0,0]); b[0]=max(b[0],s); b[1]=min(b[1],v[8])
        for lab,(s,N) in best.items(): S.append(['front' if ax=='F' else 'rear',m['case'],lab,round(s),round(Sy/max(s,1),2),round(N)])
        for lab,q in zip(m['joints'],js): J.append(['front' if ax=='F' else 'rear',m['case'],lab]+[round(x) for x in q]+[round(math.sqrt(sum(x*x for x in q)))])
        J.append(['front' if ax=='F' else 'rear',m['case'],'Shock','','','',round(abs(sh))])
    else:
        toe,cam=att(U[:3],ax); K.append(['front' if ax=='F' else 'rear',m['kind'].split('_kc_')[1],m['case'],round(toe,5),round(cam,5),round(U[0][0],4),round(U[0][1],4),round(U[3][0],4),round(U[3][1],4)])
def out(f,h,r):
    with open(os.path.join(data,f),'w',newline='') as fh: q=csv.writer(fh); q.writerow(h); q.writerows(r)
out('arm_stress.csv',['axle','load_case','member','peak_stress_MPa','safety_factor_on_435MPa','min_axial_N'],S); out('joint_loads.csv',['axle','load_case','joint','Fx_N','Fy_N','Fz_N','resultant_N'],J)
out('compliance.csv',['axle','joint_choice','unit_load_1kN_or_100Nm','toe_deg','camber_deg','wheel_centre_x_mm','wheel_centre_y_mm','contact_x_mm','contact_y_mm'],K)
T=[]
for ax,kf in(('F','kin_front.csv'),('R','kin_rear.csv')):
    ref={float(r['travel_mm']):r for r in csv.DictReader(open(os.path.join(data,kf)))}; c0=float(ref[0]['camber_deg'])
    for nm,sg in(('down',-1),('up',1)):
        r=[[float(x) for x in q] for q in rd('%s_sweep_%s.csv'%(ax,nm))]
        for i in range(len(r)//3):
            z=sg*25*(i+1); toe,cam=att(r[3*i:3*i+3],ax); q=ref[z]; T.append(['front' if ax=='F' else 'rear',z,round(cam+c0,3),float(q['camber_deg']),round(toe,4),float(q['toe_in_deg']),round(r[3*i][1],3),float(q['dy_wc_mm'])])
T.sort(); out('travel_check_ansys_vs_matlab.csv',['axle','travel_mm','camber_ansys','camber_matlab','toe_ansys','toe_matlab','dy_ansys_mm','dy_matlab_mm'],T)
print('WORST PER MEMBER'); 
for ax in('front','rear'):
    for lab in dict.fromkeys(s[2] for s in S if s[0]==ax): q=[s for s in S if s[0]==ax and s[2]==lab]; print(ax,lab,' | '.join('%s %d SF%.2f'%(s[1],s[3],s[4]) for s in q))
print('JOINT MAX'); 
for ax in('front','rear'):
    for lab in dict.fromkeys(s[2] for s in J if s[0]==ax): q=max((s for s in J if s[0]==ax and s[2]==lab),key=lambda s:s[6]); print(ax,lab,q[1],q[6])
print('COMPLIANCE'); [print(*k) for k in K]; print('TRAVEL'); [print(*t) for t in T]
