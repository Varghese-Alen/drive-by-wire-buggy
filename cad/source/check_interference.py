"""Finds solid overlaps between parts that should not touch. Joint/mount pairs are listed as expected contacts.
Optional arguments through the environment: SHARD=k/n runs every n-th pair, for running parts side by side. Pairs inside one by-wire unit are checked by bywire_detail tests."""
import FreeCAD as A, os, csv
ROOT=os.environ['ABAJA_ROOT']; d=A.openDocument(os.path.join(ROOT,'cad','aBAJA_2027_RevB.FCStd'))
o=[(x.Label,x.InListRecursive[0].Label if x.InListRecursive else '',x.Shape) for x in d.Objects if x.TypeId=='Part::Feature']
rows=[]; k,n=map(int,os.environ.get('SHARD','0/1').split('/')); c=0; unit=lambda q:next((p for p in('SBW_','BBW_','MC_') if q.startswith(p)),q)
for i in range(len(o)):
    for j in range(i+1,len(o)):
        a,b=o[i],o[j]
        if a[1]==b[1]=='01_RollCage' or a[0].startswith('Tyre') and b[0].startswith('Rim') or b[0].startswith('Tyre') and a[0].startswith('Rim'): continue
        if not a[2].BoundBox.intersect(b[2].BoundBox): continue
        if unit(a[0])==unit(b[0]): continue
        c+=1
        if c%n!=k: continue
        try: vol=sum(abs(s.Volume) for s in a[2].common(b[2]).Solids)/1000
        except Exception as e: vol=-1
        if vol>0.3 or vol<0: rows.append((round(vol,1),a[1],a[0],b[1],b[0]))
rows.sort(reverse=True)
with open(os.path.join(ROOT,'cad','interference.csv' if n==1 else 'interference_%d.csv'%k),'w',newline='') as f: w=csv.writer(f); w.writerow(['overlap_cm3','group_a','part_a','group_b','part_b']); w.writerows(rows)
print('pairs over 0.3 cm3:',len(rows)); [print(*r) for r in rows if not r[4].endswith('_R') and not r[2].endswith('_R')]
