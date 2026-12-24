"""Solid stress check of the front knuckle and rear upright (7075-T6). Gmsh tet mesh, ANSYS SOLID187, loads from joint_loads.csv.
Usage: solid_check.py mesh|post <work> <folder with STEP> <gmsh.exe>"""
import sys,os,csv,math,subprocess,json
here=os.path.dirname(os.path.abspath(__file__)); data=os.path.join(here,'..','data'); mode,w=sys.argv[1:3]; H=json.load(open(os.path.join(data,'hardpoints.json'))); F,R=H['front'],H['rear']; os.makedirs(w,exist_ok=True); Sy=503.
JL={}
for r in csv.DictReader(open(os.path.join(data,'joint_loads.csv'))):
    if r['Fx_N']: JL[r['axle'],r['load_case'],r['joint']]=[-float(r[k]) for k in('Fx_N','Fy_N','Fz_N')]   # force on the knuckle
rad=lambda p,c,a:math.sqrt(sum((p[i]-c[i])**2 for i in range(3) if i!=a))
P={'front':('Knuckle_7075_L',{'LBJ':(F['LBJ'],2,8,None),'UBJ':(F['UBJ'],2,8,None),'TRO':(F['TRO'],2,6,None)},(F['WC'],1,12.5),['landing_5g','strike_3g','braking']),
   'rear':('RearUpright_7075_L',{'LOF':(R['LOF'],0,6.2,1),'LOR':(R['LOR'],0,6.2,-1),'UO':(R['UO'],0,5.2,None)},(R['WC'],1,31),['landing_5g','strike_3g','drive_and_bump'])}
if mode=='mesh':
    L=['/BATCH','/NERR,,-1']; info={}
    for ax,(part,js,(bc,ba,br),cs) in P.items():
        geo=os.path.join(w,part+'.geo'); msh=os.path.join(w,part+'.msh'); open(geo,'w').write('Merge "%s";\nMesh.MeshSizeMax=%s;Mesh.MeshSizeMin=1.5;Mesh.MeshSizeFromCurvature=14;Mesh.ElementOrder=2;Mesh.Algorithm3D=1;Mesh.Optimize=1;Mesh.MshFileVersion=2.2;Mesh.HighOrderOptimize=1;\nPhysical Volume(1)=Volume{:};\n'%(os.path.join(sys.argv[3],part+'.step').replace('\\','/'),sys.argv[5] if len(sys.argv)>5 else 5))
        subprocess.run([sys.argv[4],'-3',geo,'-o',msh,'-nt','4'],check=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,timeout=60)
        t=open(msh).read().split('\n'); i=t.index('$Nodes'); n=int(t[i+1]); N={int(q[0]):tuple(map(float,q[1:4])) for q in(x.split() for x in t[i+2:i+2+n])}; i=t.index('$Elements'); m=int(t[i+1]); E=[]
        for x in t[i+2:i+2+m]:
            q=list(map(int,x.split()))
            if q[1]==11: e=q[3+q[2]:]; e[8],e[9]=e[9],e[8]; E.append(e)
        use={k for e in E for k in e}; L+=['/CLEAR,NOSTART','/PREP7','ET,1,SOLID187','MP,EX,1,71700','MP,PRXY,1,0.33']+['N,%d,%.5f,%.5f,%.5f'%((k,)+N[k]) for k in sorted(use)]
        for e in E: L+=['EN,%d,%d,%d,%d,%d,%d,%d,%d,%d'%((E.index(e)+1 if False else 0,)+tuple(e[:8])) if False else 'E,'+','.join(map(str,e[:8])),'EMORE,%d,%d'%tuple(e[8:])]
        fix=[k for k in use if abs(rad(N[k],bc,ba)-br)<.15]; sets={}
        for j,(c,a,r,sg) in js.items(): sets[j]=[k for k in use if abs(rad(N[k],c,a)-r)<.12 and abs(N[k][a]-c[a])<(60 if a==2 else 70) and (sg is None or N[k][0]*sg>12)]
        near=lambda k:abs(rad(N[k],bc,ba)-br)<4 or any(abs(rad(N[k],c,a)-r)<4 and abs(N[k][a]-c[a])<70 for c,a,r,_ in js.values()); keep=[k for k in use if not near(k)]
        info[ax]=dict(nodes=len(use),elements=len(E),fixed=len(fix),loaded={j:len(s) for j,s in sets.items()}); json.dump(keep,open(os.path.join(w,ax+'_keep.json'),'w'))
        L+=['D,%d,ALL,0'%k for k in fix]+['FINISH']
        for c in cs:
            L+=['/SOLU','ANTYPE,STATIC','EQSLV,PCG,1E-8','FDELE,ALL,ALL']
            for j,s in sets.items(): L+=['F,%d,F%s,%.5f'%(k,d,v/len(s)) for k in s for d,v in zip('XYZ',JL[ax,c,j])]
            L+=['SOLVE','FINISH','/POST1','SET,LAST','*GET,NMX,NODE,0,NUM,MAX','*DIM,V%s,ARRAY,NMX,1'%(ax[0]+c[0]),'*VGET,V%s(1,1),NODE,1,S,EQV'%(ax[0]+c[0]),'NSORT,U,SUM','*GET,UMX,SORT,,MAX','NUSORT','*CFOPEN,%s_%s,csv'%(ax,c),'*VWRITE,SEQU,V%s(1,1),UMX'%(ax[0]+c[0]),"(F9.0,2(',',E14.6))",'*CFCLOS','FINISH']
    open(os.path.join(w,'solid.inp'),'w').write('\n'.join(L)+'\n/EXIT,NOSAVE\n'); json.dump(info,open(os.path.join(w,'info.json'),'w')); print(info)
else:
    rows=[]
    for ax,(part,js,b,cs) in P.items():
        keep=set(json.load(open(os.path.join(w,ax+'_keep.json'))))
        for c in cs:
            q=[(float(x[1]),float(x[2])) for x in csv.reader(open(os.path.join(w,'%s_%s.csv'%(ax,c)))) if int(float(x[0])) in keep]; s=max(q)[0]; rows.append([part[:-2],c,round(s),round(Sy/s,2),round(max(x[1] for x in q),3)]); print(*rows[-1])
    with open(os.path.join(data,'knuckle_upright_stress.csv'),'w',newline='') as f: o=csv.writer(f); o.writerow(['part','load_case','peak_stress_MPa_away_from_bores','safety_factor_on_503MPa','max_displacement_mm']); o.writerows(rows)
