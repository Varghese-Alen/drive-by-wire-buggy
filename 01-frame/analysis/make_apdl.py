"""Writes ANSYS APDL beam models of the cage (PIPE288, joints rigid) from frame.py."""
import sys,os,math; here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(here,'..','..','cad','source'))
import frame as f, json
HP=json.load(open(os.path.join(here,'..','..','02-suspension','data','hardpoints.json'))); HR=HP['results']
out=sys.argv[1]; pts=[]
def key(p):
    for i,q in enumerate(pts):
        if f.dist(p,q)<1.5: return i
    pts.append(p); return len(pts)-1
segs=[]
ends=[p for _,q,_,_ in f.tubes for p in q]
# extra hardpoint attachment nodes and coplanar crossings
g=f.L; m=f.m
extra=dict(FL1=f.atx(g['F'],g['E'],1330),FL2=f.atx(g['F'],g['E'],1580),FU1=f.atx(f.fm0,f.fm1,1330),FU2=f.atx(f.fm0,f.fm1,1545),FS=f.atx(g['D'],g['G'],1440),
 RL1=f.atx(g['A'],g['T'],170),RL2=f.atx(g['A'],g['T'],-170),RU=f.atx(f.rm0,f.rm1,-20),RS=f.atx(g['S'],g['R'],95))
def lineint(p,q,a,b):
    best=min(((f.dist(f.lerp(p,q,i/4000),f.lerp(a,b,(f.lerp(p,q,i/4000)[1]-a[1])/(b[1]-a[1]))),i) for i in range(4001)))
    return f.lerp(p,q,best[1]/4000)
bt=f.atz(g['S'],g['K'],900); x1=lineint(f.l0,f.l1,bt,m(bt))
allp=ends+[p for e in extra.values() for p in (e,m(e))]+[x1,(-230,0,0)]
for n,p,s,k in f.tubes:
    for a,b in zip(p,p[1:]):
        d=f.dist(a,b); on=[]
        for q in allp:
            t=sum((q[i]-a[i])*(b[i]-a[i]) for i in range(3))/d**2
            if -1e-6<=t<=1+1e-6 and f.dist(q,f.lerp(a,b,t))<1.5: on.append((t,q))
        on=[(0,a)]+sorted(on)+[(1,b)]; ids=[]
        for t,q in on:
            i=key(q)
            if not ids or ids[-1]!=i: ids.append(i)
        segs+= [(ids[i],ids[i+1],{f.PRI:1,f.SEC:2,f.SEC2:3,f.PRI2:4,f.SEC3:5}[s],n) for i in range(len(ids)-1)]
N=lambda p:key(p)+1
def pair(k): return [N(extra[k]),N(m(extra[k]))]
fr=pair('FL1')+pair('FL2')+pair('FU1')+pair('FU2'); rr=pair('RL1')+pair('RL2')+pair('RU')+pair('RS')
mass=326.9   # finished car plus 113 kg driver
v=60/3.6; F1=mass*v/0.25; F2=mass*v/0.5
def nl(*names): return [N(g[n]) for n in names]+[N(m(g[n])) for n in names]
mid=f.lerp(g['S'],g['D'],.5)
bump=3*0.42/2*mass*9.81/HR['MRf']; sh=[a-b for a,b in zip(HP['front']['SL'],HP['front']['SU'])]; sl=math.hypot(*sh); u=[-c/sl for c in sh]
fs=N(extra['FS']); br=3*0.62/2*mass*9.81/HR['MRr']; rh=[a-b for a,b in zip(HP['rear']['SU'],HP['rear']['SL'])]; rl=math.hypot(*rh); ru=[c/rl for c in rh]
cases=dict(
 front=(rr,[(n,'FX',-F1/4) for n in nl('E','G')]),
 rear=(fr,[(n,'FX',F1/4) for n in nl('R','T')]),
 side=([N(m(extra[k])) for k in ('FL1','FL2','RL1','RL2','RU','FU1','FU2')],[(n,'FY',-F2/3) for n in (N(g['S']),N(mid),N(g['D']))]),
 roll=(nl('A','F','T'),[(N(g[k]),c,s*F2/2*0.7071) for k in ('B','C') for c,s in (('FY',-1),('FZ',-1))]),
 torsion=(rr,[(N(extra['FS']),'FZ',1000),(N(m(extra['FS'])),'FZ',-1000)]),
 bump3g=(rr,[(fs,'FY',bump*u[1]),(fs,'FZ',bump*u[2])]),
 bump3g_rear=(fr,[(N(extra['RS']),'FY',br*ru[1]),(N(extra['RS']),'FZ',br*ru[2])]))
L=['/BATCH','/PREP7','ET,1,PIPE288','KEYOPT,1,3,3','MP,EX,1,205000','MP,PRXY,1,0.29','MP,DENS,1,7.85E-9','ET,2,MASS21','KEYOPT,2,3,2']
for i,sc in ((1,f.PRI),(2,f.SEC),(3,f.SEC2),(4,f.PRI2),(5,f.SEC3)): L+=['SECTYPE,%d,PIPE'%i,'SECDATA,%s,%s,16'%sc]
used={i for q in segs for i in q[:2]}
L+=['K,%d,%.3f,%.3f,%.3f'%((i+1,)+tuple(p)) for i,p in enumerate(pts) if i in used]
for i,q in enumerate(segs): L+=['L,%d,%d'%(q[0]+1,q[1]+1),'LSEL,S,LINE,,%d'%(i+1),'LATT,1,,1,,,,%d'%q[2],'ALLSEL']
# lumped masses (kg) for inertia relief: driver on seat tubes and belt tube, driveline and battery on rear bay, nose hardware
lump=[(80,'UST1','UST2'),(33,'BELT',),(62,'GBX1','GBX2','TLC'),(18,'FABMID',),(12,'GLC','ELC')]
masses=[]
for q in lump:
    ps=[p for n,pp,_,_ in f.tubes if any(n==t or n in (t+'_L',t+'_R') for t in q[1:]) for p in (pp[0],pp[-1])]; masses+=[(key(p)+1,q[0]/len(ps)) for p in ps]
agg={}
for k,mv in masses: agg[k]=agg.get(k,0)+mv
for j,(k,mv) in enumerate(agg.items()): L+=['R,%d,%.6E'%(10+j,mv/1000),'KSEL,S,KP,,%d'%k,'KATT,1,%d,2'%(10+j),'KMESH,ALL','ALLSEL']
L+=['LESIZE,ALL,12','LMESH,ALL','*GET,NC,NODE,0,COUNT','ESEL,S,TYPE,,1','*GET,NE,ELEM,0,COUNT','ALLSEL','*DIM,R,ARRAY,NE,12','FINISH','/SHOW,PNG,,0','/GRAPHICS,FULL','/ESHAPE,1','/VIEW,1,1,1,0.6','/VUP,1,Z','/RGB,INDEX,100,100,100,0','/RGB,INDEX,0,0,0,15']
# joint = any junction end; report peak stress over whole model and the fraction of nodes above it
for c,(fix,load) in cases.items():
    ir=c.startswith('bump')
    L+=['ALLSEL','/SOLU','ANTYPE,STATIC','IRLF,%d'%(1 if ir else 0),'DKDELE,ALL,ALL','DDELE,ALL,ALL','FKDELE,ALL,ALL','FDELE,ALL,ALL']+(['DK,%d,%s,0'%(N(p),d) for p,ds in ((g['A'],('UX','UY','UZ')),(m(g['A']),('UX','UZ')),(g['F'],('UZ',))) for d in ds] if ir else ['DK,%d,ALL,0'%n for n in fix])+['FK,%d,%s,%.3f'%x for x in load]+['SOLVE','FINISH','/POST1','SET,LAST','ESEL,S,TYPE,,1',
     'NSORT,U,SUM,0','*GET,UMX,SORT,,MAX','NUSORT','KSEL,S,KP,,%d'%N(extra['FS']),'NSLK,S','*GET,NA,NODE,0,NUM,MIN','*GET,UZL,NODE,NA,U,Z','ALLSEL','ESEL,S,TYPE,,1','*GET,E0,ELEM,0,NUM,MIN']
    for i,q in enumerate((31,32,34,36,37,39,4,17)): L+=['ETABLE,E%d,SMISC,%d'%(i,q)]
    L+=['*VGET,R(1,%d),ELEM,E0,ETAB,E%d'%(i+1,i) for i in range(8)]+['*VGET,R(1,%d),ELEM,E0,CENT,%s'%(9+i,x) for i,x in enumerate('XYZ')]+['*VGET,R(1,12),ELEM,E0,ATTR,SECN']
    L+=['*CFOPEN,%s,csv'%c,'*VWRITE,UMX,UZL',"('H',2(',',E14.6))",'*VWRITE,'+','.join('R(1,%d)'%(i+1) for i in range(12)),"('E',12(',',E14.6))",'*CFCLOS',
     '/TITLE,aBAJA 2027 cage %s - von Mises MPa'%c,'PLNSOL,S,EQV','FINISH']
L+=['/SHOW,CLOSE','/EXIT,NOSAVE']
os.makedirs(out,exist_ok=True); open(os.path.join(out,'cage.inp'),'w').write('\n'.join(L)+'\n')
print('nodes',len(pts),'segments',len(segs),'F_front %.0f N F_side %.0f N bump shock %.0f N'%(F1,F2,bump))
