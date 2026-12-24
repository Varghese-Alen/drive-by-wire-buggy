"""ANSYS corner models of the front A-arm and rear H-arm suspension (left side).
Tubes are PIPE288 beams, every pivot is a set of three springs, the knuckle or upright is rigid, the shock is locked.
Runs: 1) strength cases  2) unit loads for compliance (K&C) with several bush choices  3) large-rotation wheel travel to check the kinematics.
Usage: python corner_apdl.py <work folder>, then run corner.inp and sweep.inp in ANSYS, then python corner_post.py <work folder>"""
import json,math,os,sys
here=os.path.dirname(os.path.abspath(__file__)); H=json.load(open(os.path.join(here,'..','data','hardpoints.json'))); F=H['front'];R=H['rear']
D=json.load(open(os.path.join(here,'arm_design.json')))
lerp=lambda a,b,t:[x+(y-x)*t for x,y in zip(a,b)]
# radial, axial stiffness of an inner pivot including its bracket (N/mm)
BUSH={'polyurethane':(3300,1200),'nylon':(15000,8000),'rod_end':(25000,25000),'rigid':(1e7,1e7),'sweep':(1e5,1e5)}
JOINT=25000   # ball joint or bolted bronze pivot with its housing (N/mm)
W=dict(F=D['corner_load_N']['front'],R=D['corner_load_N']['rear'])
def cases(ax):
    w=W[ax]
    c={'bump_3g':[('CP','FZ',3*w)],'landing_5g':[('CP','FZ',5*w)],'cornering':[('CP','FZ',1.6*w),('CP','FY',-0.8*1.6*w)],'strike_3g':[('WC','FX',-3*w),('CP','FZ',2*w)]}
    if ax=='F': c['braking']=[('CP','FZ',1.4*w),('CP','FX',-0.8*1.4*w)]
    else: c['drive_and_bump']=[('CP','FZ',2*w),('WC','FX',744)]
    return c
UNIT={'lateral':[('CP','FY',-1000)],'braking':[('CP','FX',-1000)],'wheel_centre_fore_aft':[('WC','FX',1000)],'aligning':[('CP','MZ',1e5)]}
class M:
    def __init__(s,ax,bush,armE=205000.,nl=False):
        s.L=['/CLEAR,NOSTART','/PREP7','ET,1,PIPE288','KEYOPT,1,3,3','MP,EX,1,%g'%armE,'MP,PRXY,1,0.29','MP,EX,2,%s'%('2.05E7' if nl else '2.05E8'),'MP,PRXY,2,0.29',
             'SECTYPE,99,PIPE','SECDATA,60,29.9,12']; s.n=0; s.e=0; s.N={}; s.sec={}; s.r=0; s.J=[]; s.tubes=[]; s.fix=[]; s.nl=nl
        for i in range(3): s.L+=['ET,%d,COMBIN14'%(10+i),'KEYOPT,%d,2,%d'%(10+i,i+1),'ET,%d,COMBIN14'%(20+i),'KEYOPT,%d,2,%d'%(20+i,i+4)]
        s.L+=['ET,30,COMBIN14','KEYOPT,30,3,0']; s.ax=ax; s.b=BUSH[bush]; s.j={'rigid':1e7,'sweep':1e5}.get(bush,JOINT)
    def node(s,name,p): s.n+=1; s.N[name]=(s.n,p); s.L.append('N,%d,%.5f,%.5f,%.5f'%((s.n,)+tuple(p))); return name
    def section(s,od,t):
        if (od,t) not in s.sec: s.sec[od,t]=len(s.sec)+1; s.L+=['SECTYPE,%d,PIPE'%s.sec[od,t],'SECDATA,%g,%g,16'%(od,min(t,od*.4995))]
        return s.sec[od,t]
    def tube(s,label,a,b,od,t,n=10,rigid=False):
        k=99 if rigid else s.section(od,t); s.L+=['TYPE,1','MAT,%d'%(2 if rigid else 1),'SECNUM,%d'%k]; pa,pb=s.N[a][1],s.N[b][1]; prev=s.N[a][0]
        if rigid: n=1
        for i in range(1,n+1):
            if i<n: s.n+=1; s.L.append('N,%d,%.5f,%.5f,%.5f'%((s.n,)+tuple(lerp(pa,pb,i/n)))); cur=s.n
            else: cur=s.N[b][0]
            s.e+=1; s.L.append('EN,%d,%d,%d'%(s.e,prev,cur)); prev=cur
            if not rigid: s.tubes.append((s.e,label,od,t))
    def spring(s,label,a,b,k,rot=2e4):   # k = (x,y,z) N/mm; small rotational springs only stop free spin
        ids=[]
        for i in range(3):
            s.r+=1; s.e+=1; s.L+=['R,%d,%g'%(s.r,k[i]),'TYPE,%d'%(10+i),'REAL,%d'%s.r,'EN,%d,%d,%d'%(s.e,s.N[a][0],s.N[b][0])]; ids.append(s.e)
        for i in range(3):
            s.r+=1; s.e+=1; s.L+=['R,%d,%g'%(s.r,1. if s.nl else rot if i else 1.),'TYPE,%d'%(20+i),'REAL,%d'%s.r,'EN,%d,%d,%d'%(s.e,s.N[a][0],s.N[b][0])]
        s.J.append((label,ids))
    def ground(s,name): s.fix.append(s.N[name][0])
def build(ax,bush,armE=205000.,nl=False):
    m=M(ax,bush,armE,nl); kb=(m.b[1],m.b[0],m.b[0]); kj=(m.j,)*3; st=D['tubes']
    def pivot(n,p,k=kb): m.node(n+'_c',p); m.node(n,p); m.ground(n+'_c'); m.spring(n,n+'_c',n,k)
    if ax=='F':
        for n in('LF','LR','UF','UR'): pivot(n,F[n])
        for n in('LBJ','UBJ'): m.node(n+'_a',F[n]); m.node(n,F[n]); m.spring(n,n+'_a',n,kj)
        od,t=st['lower_arm']; c=D['cross_at']
        m.node('l1',lerp(F['LF'],F['LBJ'],c)); m.node('l2',lerp(F['LR'],F['LBJ'],c))
        for a,q in(('LF','l1'),('LR','l2')): m.tube('Lower arm',a,q,od,t); m.tube('Lower arm',q,'LBJ_a',od,t)
        m.tube('Lower arm cross',"l1","l2",*st['cross'])
        od,t=st['upper_arm']
        for i,a in enumerate(('UF','UR')):
            m.node('u%d'%i,lerp(F[a],F['UBJ'],c)); m.node('s%d'%i,lerp(F[a],F['UBJ'],.8)); m.tube('Upper arm',a,'u%d'%i,od,t); m.tube('Upper arm','u%d'%i,'s%d'%i,od,t); m.tube('Upper arm','s%d'%i,'UBJ_a',od,t,4)
        m.tube('Upper arm cross','u0','u1',*st['cross']); a,b=m.N['s0'][1],m.N['s1'][1]; m.node('sm',lerp(a,b,(a[0]-1440)/(a[0]-b[0]))); m.tube('','s0','sm',0,0,rigid=True); m.tube('','s1','sm',0,0,rigid=True)
        m.node('SL',F['SL']); m.tube('','sm','SL',0,0,rigid=True); su=F['SU']
        pivot('TRI',F['TRI'],kj); m.node('TRO_a',F['TRO']); m.node('TRO',F['TRO']); m.spring('TRO','TRO_a','TRO',kj); m.tube('Tie rod','TRI','TRO_a',*st['tie_rod'])
        wc=F['WC']; hub=['LBJ','UBJ','TRO']
    else:
        for n in('LIF','LIR'): pivot(n,R[n])
        od,t=st['h_arm']; ts=(465-R['LIF'][1])/(R['LOF'][1]-R['LIF'][1])   # brace station is the shock mount
        for o,k,sg,h in(('LOF','LIF',1,'sm'),('LOR','LIR',-1,'h2')):
            m.node(o,R[o]); m.node(h,lerp(R[k],R[o],ts)); m.tube('H-arm',k,h,od,t); m.node(o+'t',lerp(R[k],R[o],D['outer_tie_at'])); m.tube('H-arm',h,o+'t',od,t); m.tube('H-arm',o+'t',o,od,t,4)
            p=[D['upright_boss_half_width']*sg]+R[o][1:]; m.node(o+'_a',p); m.node(o+'_u',p); m.tube('H-arm outer sleeve',o,o+'_a',28,8,4); m.spring(o,o+'_a',o+'_u',kj)
        for q in(('sm','h2'),('LIF','h2'),('sm','LORt'),('LOFt','LORt')): m.tube('H-arm brace',*q,*st['h_brace'])
        m.node('SL',R['SL']); m.tube('','sm','SL',0,0,rigid=True); su=R['SU']
        pivot('UI',R['UI']); m.node('UO_a',R['UO']); m.node('UO',R['UO']); m.spring('UO','UO_a','UO',kj); m.tube('Upper link','UI','UO_a',*st['upper_link'])
        wc=R['WC']; hub=['LOF_u','LOR_u','UO']
    m.node('WC',wc); m.node('CP',[wc[0],wc[1],0.]); m.node('T1',[wc[0]+100,wc[1],wc[2]]); m.node('T2',[wc[0],wc[1]+100,wc[2]])
    for h in hub+['CP','T1','T2']: m.tube('','WC',h,0,0,rigid=True)
    m.node('SU',su); m.ground('SU')
    if not nl: m.r+=1; m.e+=1; m.L+=['R,%d,1E5'%m.r,'TYPE,30','REAL,%d'%m.r,'EN,%d,%d,%d'%(m.e,m.N['SL'][0],m.N['SU'][0])]; m.shock=m.e
    m.L+=['D,%d,ALL,0'%i for i in m.fix]+['FINISH']; return m
SKIP=os.environ.get('STRENGTH_ONLY')
def solve(m,tag,cs,meta,stress):
    L=m.L; g=[m.N[k][0] for k in('WC','T1','T2')]
    if stress: L+=['*DIM,S%s,ARRAY,%d,9'%('A',m.e)]
    for c,ld in cs.items():
        L+=['/SOLU','ANTYPE,STATIC','FDELE,ALL,ALL']+['F,%d,%s,%.4f'%(m.N[n][0],d,v) for n,d,v in ld]+['SOLVE','FINISH','/POST1','SET,LAST']
        name='%s_%s'%(tag,c); L+=['*CFOPEN,%s,csv'%name]
        for n in g+[m.N['CP'][0]]:
            for i,d in enumerate('XYZ'): L.append('*GET,Q%d,NODE,%d,U,%s'%(i,n,d))
            L+=['*VWRITE,Q0,Q1,Q2',"('U',3(',',E16.8))"]
        for lab,ids in m.J:
            for i,e in enumerate(ids): L.append('*GET,Q%d,ELEM,%d,SMISC,1'%(i,e))
            L+=['*VWRITE,Q0,Q1,Q2',"('J',3(',',E16.8))"]
        L+=['*GET,Q0,ELEM,%d,SMISC,1'%m.shock,'*VWRITE,Q0',"('K,',E16.8)",'*CFCLOS']
        if stress:
            L+=['ESEL,S,TYPE,,1','ESEL,R,MAT,,1']+['ETABLE,E%d,SMISC,%d'%(i,q) for i,q in enumerate((31,32,34,36,37,39,4,17,1))]+['*VGET,SA(1,%d),ELEM,1,ETAB,E%d'%(i+1,i) for i in range(9)]
            L+=['*CFOPEN,%s_t,csv'%name,'*VWRITE,'+','.join('SA(1,%d)'%(i+1) for i in range(9)),"(8(E14.6,','),E14.6)",'*CFCLOS','ALLSEL']
        L.append('FINISH'); meta[name]=dict(joints=[j[0] for j in m.J],tubes=m.tubes if stress else [],kind=tag,case=c)
if __name__=='__main__':
    out=sys.argv[1]; os.makedirs(out,exist_ok=True); A=['/BATCH','/NERR,,-1']; B=list(A); meta={}
    for ax in 'FR':
        m=build(ax,D['bush_choice']); solve(m,'%s_strength'%ax,cases(ax),meta,True); A+=m.L
        for b in [] if SKIP else list(BUSH)[:4]:
            m=build(ax,b,armE=2.05e9 if b=='rigid' else 205000.); solve(m,'%s_kc_%s'%(ax,b),UNIT,meta,False); A+=m.L
        m=build(ax,'nylon',armE=2.05e9); solve(m,'%s_kc_stiffarms'%ax,UNIT,meta,False); A+=m.L
        for sg,nm in((1,'up'),(-1,'down')):    # kinematic check: move the wheel centre with near rigid joints
            m=build(ax,'sweep',armE=2.05e6,nl=True); L=m.L; zmax=100 if sg>0 else 75; n=zmax//25; L+=['/SOLU','ANTYPE,STATIC','NLGEOM,ON','OUTRES,ALL,ALL','AUTOTS,ON','NSUBST,10,400,5','NEQIT,40','CNVTOL,F,200,0.02,2,1','CNVTOL,M,20000,0.02,2,1']
            for i in range(1,n+1): L+=['TIME,%d'%i,'D,%d,UZ,%g'%(m.N['WC'][0],sg*25*i),'SOLVE']
            L+=['FINISH','/POST1','*CFOPEN,%s_sweep_%s,csv'%(ax,nm)]
            for i in range(1,n+1):
                L+=['SET,,,,,%d'%i]
                for k in('WC','T1','T2'):
                    for q,d in enumerate('XYZ'): L.append('*GET,Q%d,NODE,%d,U,%s'%(q,m.N[k][0],d))
                    L+=['*VWRITE,Q0,Q1,Q2',"(E16.8,2(',',E16.8))"]
            L+=['*CFCLOS','FINISH']; B+=L
    for fn,q in(('corner',A),('sweep',B)): open(os.path.join(out,fn+'.inp'),'w').write('\n'.join(q)+'\n/EXIT,NOSAVE\n')
    json.dump(meta,open(os.path.join(out,'meta.json'),'w')); print(len(A),'lines',len(meta),'load cases')
