"""aBAJA 2027 roll cage: single source for CAD, FEA and rule checks.
Frame: x forward from rear axle, y left, z up from ground (mm). Rule numbers: aBAJA 2027 Rulebook Rev00."""
import math, json, os, sys
PRI=(31.75,1.65); SEC=(25.4,1.25); SEC2=(25.4,2.11); PRI2=(31.75,2.41); SEC3=(25.4,3.05); SEAT_Z=370.0; SEAT_AFT_X=490.0
rx=lambda z:440-(z-300)*math.tan(math.radians(10))   # rear hoop plane, 10 deg
L=dict(A=(440,262,300),S=(rx(690),428,690),K=(rx(1080),400,1080),B=(rx(1480),250,1480),C=(850,230,1480),D=(1130,340,690),
       F=(1180,250,244),E=(1620,170,254),G=(1640,170,690),R=(-230,200,640),T=(-230,176,280))
def m(p): return (p[0],-p[1],p[2])
def lerp(p,q,t): return tuple(p[i]+(q[i]-p[i])*t for i in range(3))
def atz(p,q,z): return lerp(p,q,(z-p[2])/(q[2]-p[2]))
def atx(p,q,x): return lerp(p,q,(x-p[0])/(q[0]-p[0]))
def dist(p,q): return math.sqrt(sum((a-b)**2 for a,b in zip(p,q)))
tubes=[]   # name, points, section, kind
def add(n,pts,sec,kind): tubes.append((n,[tuple(map(float,p)) for p in pts],sec,kind))
def both(n,pts,sec,kind): add(n+'_L',pts,sec,kind); add(n+'_R',[m(p) for p in pts],sec,kind)
def cross(n,p,sec,kind): add(n,[p,m(p)],sec,kind)
g=L
both('RRH',[g['A'],g['S'],g['K'],g['B']],PRI2,'primary')
cross('ALC',g['A'],PRI,'primary'); cross('BLC',g['B'],PRI,'primary')
both('RHO',[g['B'],g['C']],PRI,'primary'); cross('CLC',g['C'],PRI,'primary')
both('FBMUP',[g['C'],g['D']],PRI,'primary'); both('FBMLOW',[g['D'],g['F']],PRI,'primary')
both('LFS',[g['A'],g['F'],g['E']],PRI,'primary'); cross('FLC',g['F'],PRI,'primary'); cross('ELC',g['E'],PRI,'primary')
cross('GLC',g['G'],PRI,'primary')
both('SIM',[g['S'],g['D'],g['G']],PRI,'secondary')
both('NOSE',[g['G'],g['E']],SEC,'secondary')
FZ=506; fm0=atz(g['D'],g['F'],FZ); fm1=atz(g['G'],g['E'],FZ)   # clears the upper arm through full bump
both('FMID',[fm0,fm1],SEC2,'support'); cross('FTOWX',fm1,SEC,'support')
both('SIDEV1',[lerp(g['S'],g['D'],.5),g['A']],SEC,'support'); both('SIDEV2',[lerp(g['S'],g['D'],.5),g['F']],SEC,'support')
# rear bracing (B.2.2.13.2): triangle B-R-S plus R-T-A
both('FABUP',[g['B'],g['R']],SEC,'secondary'); both('FABMID',[g['R'],g['S']],SEC,'secondary')
both('FABV',[g['R'],g['T']],SEC,'secondary'); both('FABLOW',[g['T'],g['A']],SEC2,'secondary')
cross('RLC',g['R'],SEC,'secondary'); cross('TLC',g['T'],SEC,'support')
rm0=atz(g['A'],g['S'],405); rm1=atz(g['R'],g['T'],405); TX=45; rn=atx(rm0,rm1,TX)   # tower node, behind the shock and below the upper link
both('RDIAG1',[g['S'],rn],SEC2,'support')   # no brace from here to T: the half shaft sweeps that space
both('RMID',[rm0,rm1],SEC3,'support')
cross('GBX1',atx(g['A'],g['T'],95),SEC,'support'); cross('GBX2',atx(g['A'],g['T'],-120),SEC,'support')
add('RXD',[g['R'],m(g['T'])],SEC,'support')
# LDB and shoulder belt tube, coplanar with RRH
l0=atz(g['A'],g['S'],355); l1=m(atz(g['K'],g['B'],1420)); add('LDB',[l0,l1],SEC,'secondary')
cross('BELT',atz(g['S'],g['K'],900),SEC,'support')
# RHO diagonal, ends within 76 mm of B/C
add('RHOD',[atx(g['B'],g['C'],285),m(atx(g['B'],g['C'],797))],SEC,'secondary')
cross('UST1',atx(g['A'],g['F'],620),SEC,'support'); cross('UST2',atx(g['A'],g['F'],800),SEC,'support')
rk=atx(g['F'],g['E'],1540); # front shock tower: SIM - FMID - LFS vertical plus cross tube at the shock mounts (added after FEA)
sk=atx(g['D'],g['G'],1440); both('SHKV1',[atx(g['D'],g['G'],1400),atx(fm0,fm1,1400)],SEC3,'support'); both('SHKV2',[atx(fm0,fm1,1400),atx(g['F'],g['E'],1400)],SEC3,'support'); cross('SHKX',sk,SEC2,'support')
both('FMV',[atx(fm0,fm1,1285),atx(g['F'],g['E'],1285)],SEC2,'support')   # brace at front arm rear pivots
rs=atx(g['S'],g['R'],95); both('RSV1',[atx(g['S'],g['R'],TX),rn],SEC2,'support'); both('RSV2',[rn,atx(g['A'],g['T'],TX)],SEC2,'support'); cross('RSX',rs,SEC2,'support')  # rear shock tower
cross('DASHX',atz(g['C'],g['D'],830),PRI,'primary')   # knee-level lateral tie, carries steering column
cross('RACKX',atx(fm0,fm1,1540),SEC,'support')

def sect(s): 
    od,t=s; I=math.pi/64*(od**4-(od-2*t)**4); return I, math.pi/4*(od**2-(od-2*t)**2)
def ang(u,v):
    d=sum(a*b for a,b in zip(u,v)); return math.degrees(math.acos(max(-1,min(1,d/math.hypot(*u)/math.hypot(*v)))))
def vec(p,q): return tuple(b-a for a,b in zip(p,q))
def check():
    out=[]
    def r(rule,what,val,lim,ok): out.append((rule,what,val,lim,'PASS' if ok else 'FAIL'))
    I,_=sect(PRI); EI=205000*I; Sb=435*I/(PRI[0]/2); Ir=math.pi/64*(25**4-19**4); Sr=365*Ir/12.5
    r('B.2.2.15','Primary bending stiffness (N.mm2)','%.3g'%EI,'>= 2.76e9',EI>=2.76e9)
    r('B.2.2.15','Primary bending strength (N.m)','%.0f'%(Sb/1e3),'>= %.0f'%(Sr/1e3),Sb>=Sr)
    r('B.2.2.15','Primary wall (mm)',PRI[1],'>= 1.57',PRI[1]>=1.57)
    r('B.2.2.3','Secondary OD x wall (mm)','%s x %s'%SEC,'>= 25.4 x 0.89',SEC[0]>=25.4 and SEC[1]>=.89)
    for n,p,q in (('RHO B-C','B','C'),('FBMup C-D','C','D'),('FBMlow D-F','D','F'),('LFS A-F','A','F'),('LFS F-E','F','E'),('SIM S-D','S','D'),('SIM D-G','D','G'),('FAB B-R','B','R'),('FAB R-S','R','S'),('RRH A-S','A','S')):
        d=dist(g[p],g[q]); r('B.2.2.1',n+' straight length (mm)','%.0f'%d,'<= 1016',d<=1016)
    d=dist(g['S'],g['K'])+dist(g['K'],g['B']); r('B.2.2.1','RRH S-B bent length (mm)','%.0f'%d,'<= 838',d<=838)
    a=ang(vec(g['S'],g['K']),vec(g['K'],g['B'])); r('B.2.2.1','RRH bend between named points (deg)','%.1f'%a,'<= 30',a<=30)
    t=math.degrees(math.atan2(g['A'][0]-g['B'][0],g['B'][2]-g['A'][2])); r('B.2.2.6','RRH inclination (deg)','%.1f'%t,'0-20',0<=t<=20)
    for h,lim in ((686,736),(356,813)):
        z=SEAT_Z+h; seg=(g['S'],g['K']) if z<g['K'][2] else (g['K'],g['B']); w=2*(atz(*seg,z)[1]-PRI[0]/2)
        r('B.2.2.6','RRH inside width %d mm above seat'%h,'%.0f'%w,'>= %d'%lim,w>=lim)
    for n in 'ABCEFGR':
        w=2*g[n][1]; lim=457 if n=='A' else 203.5; r('B.2.2.5','Lateral member at %s (mm)'%n,'%.0f'%w,'>= %s'%lim,w>=lim)
    h=g['S'][2]-SEAT_Z; r('B.2.2.10','SIM height above seat (mm)','%.0f'%h,'203-356',203<=h<=356)
    h=g['B'][2]-PRI[0]/2-SEAT_Z; r('B.2.2.8','B and C height above seat (mm)','%.0f'%h,'> 1041.4',h>1041.4)
    d=g['C'][0]-SEAT_AFT_X; r('B.2.2.8','C forward of seat aft point (mm)','%.0f'%d,'>= 305',d>=305)
    a=math.degrees(math.atan2(abs(g['D'][0]-g['C'][0]),g['C'][2]-g['D'][2])); r('B.2.2.12','FBMup to vertical (deg)','%.1f'%a,'<= 45',a<=45)
    sv=lambda p,q:(q[0]-p[0],q[2]-p[2])
    for n,a in (('at B',ang(sv(g['B'],g['R']),sv(g['B'],g['A']))),('at R',ang(sv(g['R'],g['B']),sv(g['R'],g['S']))),('at S',ang(sv(g['S'],g['R']),sv(g['S'],g['B'])))):
        r('B.2.2.13','Rear bracing triangle '+n+' (deg)','%.1f'%a,'>= 20',a>=20)
    a=ang(vec(g['A'],g['T']),(0,-1,0)); r('B.2.2.13.2','Member at A from ALC (deg)','%.1f'%a,'>= 45',a>=45)
    ab=dist(l0,g['A']),dist(l1,m(g['B'])); r('B.2.2.7','LDB ends to A and B (mm)','%.0f, %.0f'%ab,'< 127',max(ab)<127)
    a=min(ang(vec(l0,l1),vec(g['A'],g['S'])),ang(vec(l0,l1),vec(m(g['K']),m(g['B'])))); r('B.2.2.7','LDB to RRH (deg)','%.1f'%a,'>= 20',a>=20)
    rd=[p for n,p,_,_ in tubes if n=='RHOD'][0]; d=(abs(rd[0][0]-g['B'][0]),abs(rd[1][0]-g['C'][0])); r('B.2.2.8','RHO diagonal ends to B/C (mm)','%.0f, %.0f'%d,'< 76',max(d)<76)
    return out
def mass(): return sum(sect(s)[1]*sum(dist(a,b) for a,b in zip(p,p[1:]))*7.85e-6 for _,p,s,_ in tubes)
if __name__=='__main__':
    c=check(); bad=[x for x in c if x[4]!='PASS']
    for x in c: print('%-10s %-46s %-14s %-14s %s'%x)
    print('tubes',len(tubes),'centreline mass %.1f kg'%mass(),'FAILS',len(bad))
    if len(sys.argv)>1:
        with open(os.path.join(sys.argv[1],'rollcage_rule_check.csv'),'w') as f:
            f.write('rule,check,value,limit,status\n'); [f.write(','.join('"%s"'%i for i in x)+'\n') for x in c]
        with open(os.path.join(sys.argv[1],'tube_list.csv'),'w') as f:
            f.write('tube,kind,OD_mm,wall_mm,centreline_length_mm,points\n')
            for n,p,s,k in tubes: f.write('%s,%s,%s,%s,%.0f,"%s"\n'%(n,k,s[0],s[1],sum(dist(a,b) for a,b in zip(p,p[1:])),' '.join('(%.0f %.0f %.0f)'%q for q in p)))
