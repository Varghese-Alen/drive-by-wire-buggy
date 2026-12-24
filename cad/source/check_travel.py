"""Clearance of arms, links, shocks and half shafts to every cage tube through wheel travel (+100 bump, -75 droop) and full steer.
Each part is a cylinder; the 3-D positions come from solving the linkage with constant lengths."""
import json,math,os,sys,csv
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here); import frame as f
H=json.load(open(os.path.join(here,'..','..','02-suspension','data','hardpoints.json'))); F=H['front'];R=H['rear']
sub=lambda a,b:[x-y for x,y in zip(a,b)]; dot=lambda a,b:sum(x*y for x,y in zip(a,b)); add=lambda a,b,k=1:[x+k*y for x,y in zip(a,b)]; nrm=lambda a:math.sqrt(dot(a,a))
def seg(p1,q1,p2,q2):
    best=1e9
    for i in range(61):
        a=f.lerp(p1,q1,i/60); d=sub(q2,p2); t=max(0,min(1,dot(sub(a,p2),d)/dot(d,d))); best=min(best,f.dist(a,f.lerp(p2,q2,t)))
    return best
def rotx(p,c,th): y,z=p[1]-c[1],p[2]-c[2]; return (p[0],c[1]+y*math.cos(th)-z*math.sin(th),c[2]+y*math.sin(th)+z*math.cos(th))
def bis(fn,a,b):
    fa=fn(a)
    for _ in range(60):
        m=(a+b)/2; v=fn(m)
        if (v>0)==(fa>0): a,fa=m,v
        else: b=m
    return (a+b)/2
def near(fn,x0,span=.5,n=200):   # root of fn nearest x0
    g=[x0+span*(i/n)*s for i in range(n+1) for s in(1,-1)]; r=[]
    for i in range(-n,n):
        a,b=x0+span*i/n,x0+span*(i+1)/n
        if (fn(a)>0)!=(fn(b)>0): r.append(bis(fn,a,b))
    return min(r,key=lambda x:abs(x-x0))
out={}
def test(tag,p,q,r,trim=(0,0),z=0):
    L=f.dist(p,q); a=f.lerp(p,q,trim[0]/L); b=f.lerp(p,q,1-trim[1]/L)
    for n,pp,s,_ in f.tubes:
        for u,w in zip(pp,pp[1:]):
            c=seg(a,b,u,w)-r-s[0]/2; k=(tag,n)
            if c<out.get(k,(1e9,0))[0]: out[k]=(c,z)
for dz in range(-75,101,25):
    # front: lower arm angle for the wheel travel, upper arm closes on the ball-joint distance
    lf,uf=F['LF'],F['UF']; th=near(lambda t:rotx(F['LBJ'],lf,t)[2]-F['LBJ'][2]-dz,0); LB=rotx(F['LBJ'],lf,th); Lb=f.dist(F['LBJ'],F['UBJ']); ph=near(lambda t:f.dist(rotx(F['UBJ'],uf,t),LB)-Lb,th); UB=rotx(F['UBJ'],uf,ph)
    for a in('LF','LR'): test('Front lower arm',F[a],LB,12.7,z=dz)
    for a in('UF','UR'): test('Front upper arm',F[a],UB,12.7,z=dz)
    SL=rotx(F['SL'],uf,ph); test('Front shock body',SL,F['SU'],25,(8,24),dz)
    TO=[F['TRO'][0],F['TRO'][1],F['TRO'][2]+dz]
    for st in(-54,0,54): test('Tie rod',[F['TRI'][0],F['TRI'][1]+st,F['TRI'][2]],[TO[0],TO[1]+st,TO[2]],8,z=dz)
    li,ui=R['LIF'],R['UI']; th=near(lambda t:rotx(R['LOF'],li,t)[2]-R['LOF'][2]-dz,0); a0=[0]+R['LOF'][1:]; b0=[0]+R['UO'][1:]; Lb=f.dist(a0,b0); LO=rotx(R['LOF'],li,th); ph=near(lambda t:f.dist([0]+list(rotx(R['UO'],ui,t)[1:]),[0]+list(LO[1:]))-Lb,th); UO=rotx(R['UO'],ui,ph)
    test('Rear arm front tube',li,LO,12.7,z=dz); test('Rear arm rear tube',R['LIR'],[R['LOR'][0]]+list(LO[1:]),12.7,z=dz); test('Rear upper link',ui,UO,11,z=dz); test('Rear shock body',rotx(R['SL'],li,th),R['SU'],25,(8,24),dz)
    test('Half shaft',(0,105,365),(0,528,285+dz),12.7,z=dz)
rows=sorted((round(v[0],1),k[0],k[1],v[1]) for k,v in out.items() if v[0]<12)
with open(os.path.join(here,'..','travel_clearance.csv'),'w',newline='') as fh: w=csv.writer(fh); w.writerow(['min_clearance_mm','part','cage_tube','at_wheel_travel_mm']); w.writerows(rows)
for r in rows: print(*r)
print('contacts:',sum(r[0]<0 for r in rows))
