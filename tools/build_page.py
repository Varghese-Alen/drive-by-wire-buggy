"""Builds index.html from the chapter READMEs and the result files. No packages needed: python tools/build_page.py"""
import csv,glob,html,json,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rd=lambda p:open(os.path.join(R,p),encoding='utf-8-sig').read(); C=lambda p:list(csv.DictReader(open(os.path.join(R,p),encoding='utf-8-sig')))
f=lambda v,n=3:round(float(v),n)
CH=[('build','Build order','BUILD.md'),('frame','Frame','01-frame/README.md'),('suspension','Suspension','02-suspension/README.md'),('steering','Steer-by-wire','03-steer-by-wire/README.md'),('brakes','Brakes','04-brakes/README.md'),('drive','Electric drive','05-electric-drive/README.md'),('autonomy','Self-driving','06-self-driving/README.md'),('wiring','Wiring','07-wiring/README.md'),('simulation','Simulation and IPG','08-simulation/README.md'),('drives','First drives','09-first-drives/README.md'),('assumed','Assumed measurements','ASSUMPTIONS.md')]
def md(text,base,cid):
    P=lambda u:u if re.match(r'https?:|#',u) else (lambda q:next(('#'+c for c,_,p in CH if p==q),q))(os.path.normpath(os.path.join(base,u)).replace('\\','/'))
    def inl(s):
        s=html.escape(s,quote=False); s=re.sub(r'`([^`]+)`',lambda m:'<a href="%s"><code>%s</code></a>'%(P(m[1]),m[1]) if os.path.isfile(os.path.join(R,P(m[1]))) else '<code>%s</code>'%m[1],s); s=re.sub(r'!\[([^\]]*)\]\(([^)]+)\)',lambda m:'<img src="%s" alt="%s" loading="lazy">'%(P(m[2]),m[1]),s); s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',lambda m:'<a href="%s">%s</a>'%(P(m[2]),m[1]),s); return re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
    L=text.split('\n'); o=[]; i=0
    while i<len(L):
        l=L[i]
        if not l.strip(): i+=1
        elif l.startswith('# '): i+=1
        elif l.startswith('#'): n=len(l)-len(l.lstrip('#')); o.append('<h%d>%s</h%d>'%(n+1,inl(l[n:].strip()),n+1)); i+=1
        elif l.startswith('<!-- chart:'): o.append('<figure class="chart" data-chart="%s"></figure>'%re.search(r'chart:(\w+)',l)[1]); i+=1
        elif l.startswith('<!-- checklist:'):
            q=re.search(r'checklist:([\w-]+)',l)[1]; o.append('<div class="check"><button class="btn copy" type="button">Copy</button><a href="checklists/%s.txt" download>Text file</a><a href="checklists/%s.csv" download>Spreadsheet</a><pre>%s</pre></div>'%(q,q,html.escape(rd('checklists/%s.txt'%q).strip()))); i+=1
            while i<len(L) and L[i].startswith('Checklist to copy'): i+=1
        elif l.startswith('<!--'): i+=1
        elif l.startswith('[!['):
            m=re.match(r'\[!\[([^\]]*)\]\(([^)]+)\)\]\(([^)]+)\)',l); o.append('<figure class="pic"><video controls muted loop playsinline preload="none" poster="%s" src="%s"></video><figcaption>%s</figcaption></figure>'%(P(m[2]),P(m[3]),m[1])); i+=1
        elif l.startswith('!['):
            if i+1<len(L) and L[i+1].startswith('<!-- chart:') and 'cage_stress' not in l: i+=1; continue
            m=re.match(r'!\[([^\]]*)\]\(([^)]+)\)',l); o.append('<figure class="pic"><img src="%s" alt="%s" loading="lazy"></figure>'%(P(m[2]),m[1])); i+=1
        elif l.startswith('|'):
            r=[]
            while i<len(L) and L[i].startswith('|'): r.append([c.strip() for c in L[i].strip().strip('|').split('|')]); i+=1
            if all('![' in c for c in r[2]): o.append('<div class="pair">'+''.join('<figure class="pic">%s<figcaption>%s</figcaption></figure>'%(inl(c),h) for c,h in zip(r[2],r[0]))+'</div>'); continue
            hd=''.join('<th scope="col">%s</th>'%inl(c) for c in r[0]); o.append('<div class="scroll"><table>'+('<thead><tr>%s</tr></thead>'%hd if any(r[0]) else '')+'<tbody>'+''.join('<tr>'+''.join('<td>%s</td>'%inl(c) for c in q)+'</tr>' for q in r[2:])+'</tbody></table></div>')
        elif re.match(r'\s*(-|\d+\.)\s',l):
            od=bool(re.match(r'\d+\.\s',l)); it=[]
            while i<len(L) and L[i].strip():
                m=re.match(r'(\s*)(-|\d+\.)\s+(.*)',L[i])
                if not m: it[-1][0]+=' '+L[i].strip(); i+=1; continue
                if m[1]: it[-1][1].append(m[3])
                else: it.append([m[3],[]])
                i+=1
            t='ol' if od else 'ul'
            o.append('<%s>'%t+''.join('<li>'+inl(x)+('<ul>'+''.join('<li>%s</li>'%inl(y) for y in sub)+'</ul>' if sub else '')+'</li>' for x,sub in it)+'</%s>'%t)
        elif l.startswith('>'): 
            q=[]
            while i<len(L) and L[i].startswith('>'): q.append(L[i][1:].strip()); i+=1
            o.append('<blockquote>%s</blockquote>'%inl(' '.join(q)))
        else:
            q=[]
            while i<len(L) and L[i].strip() and not re.match(r'(#|\||!\[|\[!\[|<!--|>|\s*-\s|\d+\.\s)',L[i]): q.append(L[i].strip()); i+=1
            o.append('<p>%s</p>'%inl(' '.join(q)))
    return '\n'.join(o)
S='02-suspension/data/'; cf,cr=C(S+'curves_front.csv'),C(S+'curves_rear.csv'); L=lambda n,q,y:{'name':n,'pts':[[f(r['travel_mm']),f(r[y])] for r in q]}
bb,vv=C('04-brakes/brake_balance.csv'),C('04-brakes/brake_balance_with_valve.csv'); co=C(S+'compliance.csv'); cg=lambda a,b:next(abs(f(r['toe_deg'])) for r in co if r['axle']==a and r['joint_choice']==b and r['unit_load_1kN_or_100Nm']=='lateral')
CE=json.load(open(os.path.join(R,'software/perception/results/camera_error.json')))
sf=C('01-frame/analysis/fea_summary.csv'); nm=dict(front='Front impact',rear='Rear impact',side='Side impact',roll='Rollover',bump3g='3 g front bump',bump3g_rear='3 g rear bump')
bus=[('Polyurethane','polyurethane'),('Nylon','nylon'),('Rod ends','rod_end')]
charts=dict(
 camber=dict(t='Camber through wheel travel',type='line',x='Wheel travel, mm (up is positive)',y='Camber, deg',s=[L('Front',cf,'camber_deg'),L('Rear',cr,'camber_deg')]),
 rollcentre=dict(t='Roll centre height through wheel travel',type='line',x='Wheel travel, mm (up is positive)',y='Height, mm',s=[L('Front',cf,'roll_centre_mm'),L('Rear',cr,'roll_centre_mm')]),
 bush=dict(t='Toe-out under 1 kN of cornering force, by bush',type='bar',unit='deg',cat=[a for a,_ in bus],s=[{'name':'Front','v':[cg('front',b) for _,b in bus]},{'name':'Rear','v':[cg('rear',b) for _,b in bus]}]),
 bump=dict(t='Travel used on a 100 mm bump',type='line',x='Speed, km/h',y='Upward travel, mm',s=[{'name':'Front','pts':[[f(r['speed_kph']),f(r['front_bump_mm'],1)] for r in C(S+'bump_ride.csv')]},{'name':'Rear','pts':[[f(r['speed_kph']),f(r['rear_bump_mm'],1)] for r in C(S+'bump_ride.csv')]}]),
 lock=dict(t='Braking before any wheel locks',type='line',x='Tyre grip',y='Deceleration, g',s=[{'name':'Without valve','pts':[[f(r['grip']),f(r['decel_at_first_lock_g'])] for r in bb]},{'name':'With valve','pts':[[f(r['grip']),f(r['decel_at_first_lock_g'])] for r in vv]}],note='Without the valve the rear wheels lock first from grip 0.7 upward.'),
 bbw=dict(t='Time to 90% brake force',type='bar',unit='ms',cat=[r['case'] for r in C('04-brakes/bbw_response.csv') if r['time_to_90pct_force_ms'] not in('','NaN')],s=[{'name':'Time','v':[f(r['time_to_90pct_force_ms'],0) for r in C('04-brakes/bbw_response.csv') if r['time_to_90pct_force_ms'] not in('','NaN')]}]),
 sbw=dict(t='Steering time to 90% of the move',type='bar',unit='ms',cat=[r['case'] for r in C('03-steer-by-wire/sbw_response.csv')],s=[{'name':'Time','v':[f(r['time_to_90pct_ms'],0) for r in C('03-steer-by-wire/sbw_response.csv')]}]),
 runaway=dict(t='Wheel turn before a runaway servo is stopped',type='bar',unit='deg',cat=['No limit, 10 deg trip','0.8 Nm limit, 5 deg trip','0.8 Nm, 900 rpm, 3 deg trip'],s=[{'name':'Wheel turn','v':[f(r['road_wheel_deg'],1) for r in C('03-steer-by-wire/sbw_runaway.csv')]}]),
 cage=dict(t='Cage safety factor by load case',type='bar',unit='',cat=[nm[r['case']] for r in sf if r['case'] in nm],s=[{'name':'Safety factor','v':[f(r['safety_factor_on_435MPa'],2) for r in sf if r['case'] in nm]}],ref=[1,'yield']),
 aeb=dict(t='Speed at impact when a person steps out late',type='bar',unit='km/h',cat=['Without braking','With automatic braking'],s=[{'name':'Speed','v':[30,f(next(r for r in C('08-simulation/scene_aeb.csv') if 'late' in r['scene'])['worst_impact_kmh'],1)]}]),
 found=dict(t='Objects found by the camera software, unseen drives',type='bar',unit='%',cat=['%d to %d m'%(b['from_m'],b['to_m']) for b in CE['bands']],s=[{'name':'Found','v':[round(100*b['found']/b['objects']) for b in CE['bands']]}]),
 faults=dict(t='Time for the controller to notice each fault',type='bar',unit='ms',cat=[r['fault'] for r in C('software/controller/fault_tests.csv')],s=[{'name':'Time','v':[f(r['found_ms'],0) for r in C('software/controller/fault_tests.csv')]}]))
def files(r):
    p=[x for x in r['files'].split() if os.path.isfile(os.path.join(R,x))]
    if not p: return '<a href="01-frame/tube_cut_list.csv">Cut list</a>' if 'tube' in r['files'] or 'tube' in r['cad_name'] else ''
    if len(p)>6: d=os.path.dirname(p[0]); return '%d files in <code>%s</code>'%(len(p),d)
    return '<br>'.join('<a href="%s" download>%s</a>'%(x,('Left ' if '_L.' in x and any('_R.' in y for y in p) else 'Right ' if '_R.' in x and any('_L.' in y for y in p) else '')+x.rsplit('.',1)[1].upper()) for x in p)
make=C('parts/fabrication-list.csv'); buy=C('parts/buy-list.csv'); KG=json.load(open(os.path.join(R,'08-simulation/results.json')))['kerb']['m']
data=dict(charts=charts,make=[[r['process'],r['part'],r['qty'],r['material'],r['stock'],r['finished_size_mm'],r['what_matters'],r['finish'],files(r)] for r in make],buy=[[r['type'],r['part'],r['specification'],r['qty'],r['check_before_buying']] for r in buy],comp=[[r['system'][2:],r['component'],r['specification'],r['qty'],f(r['total_mass_kg'],2),r['cad_model'],'%s, %s, %s'%(r['x_mm'],r['y_mm'],r['z_mm'])] for r in C('parts/component-list.csv')],frames=len(glob.glob(os.path.join(glob.escape(R),'media/360/spin_*.webp'))))
sec=''.join('<section id="%s" class="chapter" hidden><p class="no">%s</p><h2 class="title" tabindex="-1">%s</h2>%s</section>'%(c,'Workshop' if i==0 else 'Reference' if c=='assumed' else 'System %d'%i,t,md(rd(p),os.path.dirname(p),c)) for i,(c,t,p) in enumerate(CH))
nav=''.join('<a href="#%s"><span>%s</span>%s</a>'%(c,'' if i==0 or c=='assumed' else i,t) for i,(c,t,p) in enumerate(CH))
t=rd('tools/page_template.html').replace('{{NAV}}',nav).replace('{{SECTIONS}}',sec).replace('{{KERB}}','%.1f'%KG).replace('{{STEPS}}','<div class="scroll"><table><thead><tr><th scope="col">File</th><th scope="col">Size</th></tr></thead><tbody>'+''.join('<tr><td><a href="cad/step/%s" download>%s</a></td><td>%.1f MB</td></tr>'%(x,x,os.path.getsize(os.path.join(R,'cad/step',x))/1e6) for x in sorted(os.listdir(os.path.join(R,'cad/step'))))+'</tbody></table></div>').replace('{{DATA}}',json.dumps(data,ensure_ascii=False).replace('</','<\\/'))
open(os.path.join(R,'index.html'),'w',encoding='utf-8').write(t); print('index.html',len(t)//1024,'KB',len(make),'to make',len(buy),'to buy',len(data['comp']),'components',data['frames'],'frames')
miss=[u for u in set(re.findall(r'(?:src|href)="([^"#]+)"',t)) if not re.match(r'https?:|data:',u) and not os.path.exists(os.path.join(R,u))]; print('missing files:',[u for u in miss if '${' not in u])
