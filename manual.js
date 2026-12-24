/* The workshop manual: chapters, 360 view, charts and parts tables. Runs on its own page, or inside another page through a shadow root. */
window.abajaManual=function(root,D,embedded){
const $=(s,r=root)=>r.querySelector(s), $$=(s,r=root)=>[...r.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
/* chapters */
let stop=()=>{};
function show(id){const s=root.getElementById(id);$$('.chapter').forEach(c=>c.hidden=c!==s);$$('.chart',s).forEach(draw);if(id!=='overview')stop();return s}
function route(focus){let id=location.hash.slice(1),s=id&&root.getElementById(id);if(!s||!s.classList.contains('chapter'))id='overview';s=show(id);
 $$('.rail a').forEach(a=>{const on=a.hash==='#'+id;on?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current');if(on&&innerWidth<=900)a.parentNode.scrollLeft=a.offsetLeft-24});
 scrollTo(0,0);if(focus===true)$('h1,h2.title',s).focus({preventScroll:true})}
/* 360 viewer */
if($('#shot')){const N=D.frames,shot=$('#shot'),ang=$('#angle'),stage=$('#stage'),fr=[];let cur=0,timer=0,mode='360';
const V=[['360','360° view'],['exploded','Taken apart'],['frame','Frame'],['side','Side'],['top','Top'],['rear','Back']];
$('#views').innerHTML=V.map(v=>`<button data-v="${v[0]}" aria-pressed="${v[0]=='360'}">${v[1]}</button>`).join('');
ang.max=Math.max(0,N-1);
const src=i=>'media/360/spin_'+String(i).padStart(2,'0')+'.webp';
function turn(i){cur=((i%N)+N)%N;ang.value=cur;if(fr[cur]&&fr[cur].complete)shot.src=fr[cur].src;else shot.src=src(cur)}
function load(){for(let i=0;i<N;i++){fr[i]=new Image();fr[i].src=src(i)}}
stop=()=>{clearInterval(timer);timer=0;$('#play').textContent='Spin'};
$('#play').onclick=()=>{if(timer)return stop();$('#play').textContent='Stop';timer=setInterval(()=>turn(cur+1),110)};
ang.oninput=()=>{stop();turn(+ang.value)};
let drag=null;stage.onpointerdown=e=>{if(mode!=='360')return;stop();drag=[e.clientX,cur];stage.setPointerCapture(e.pointerId)};
stage.onpointermove=e=>{if(drag)turn(drag[1]-Math.round((e.clientX-drag[0])/stage.clientWidth*N))};stage.onpointerup=stage.onpointercancel=()=>drag=null;
$('#views').onclick=e=>{const b=e.target.closest('button');if(!b)return;mode=b.dataset.v;stop();$$('#views button').forEach(x=>x.setAttribute('aria-pressed',x===b));const t=mode==='360';stage.classList.toggle('turn',t);$('#turnbar').style.visibility=t?'':'hidden';shot.alt=t?'Buggy, drag to turn':'Buggy, '+b.textContent.toLowerCase();t?turn(cur):shot.src='media/'+mode+'.webp'};
if(N){stage.classList.add('turn');turn(0);addEventListener('load',load)}}
/* charts */
const COL=['var(--s1)','var(--s2)'];
function ticks(a,b,n){const r=b-a||1,p=10**Math.floor(Math.log10(r/n)),s=[1,2,2.5,5,10].map(k=>k*p).find(k=>r/k<=n);const o=[];for(let v=Math.floor(a/s+1e-9)*s;v<b+s*.999;v+=s)o.push(+v.toFixed(6));return o}
function draw(el){const c=D.charts[el.dataset.chart];if(!c)return;const w=Math.max(280,Math.min(776,el.clientWidth-(innerWidth<=900?28:44)));if(el._w===w)return;el._w=w;const leg=c.s.length>1?`<div class="legend">${c.s.map((s,i)=>`<span><i style="background:${COL[i]}"></i>${s.name}</span>`).join('')}</div>`:'';
 const fmt=v=>v+(c.unit?' '+c.unit:'');let svg,H,hit;
 if(c.type==='line'){H=300;const l=48,r=12,t=14,b=46,P=c.s.flatMap(s=>s.pts),xs=P.map(p=>p[0]),ys=P.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),Y=ticks(Math.min(...ys),Math.max(...ys),5),y0=Y[0],y1=Y[Y.length-1],X=v=>l+(v-x0)/(x1-x0)*(w-l-r),Yy=v=>H-b-(v-y0)/(y1-y0)*(H-t-b);
  const Xt=ticks(x0,x1,w<480?4:7).filter(v=>v>=x0-1e-9&&v<=x1+1e-9);
  svg=Y.map(v=>`<line x1="${l}" x2="${w-r}" y1="${Yy(v)}" y2="${Yy(v)}" stroke="${v===0&&y0<0?'var(--mid)':'var(--rule)'}"/><text x="${l-8}" y="${Yy(v)+5}" text-anchor="end">${v}</text>`).join('')+Xt.map(v=>`<text x="${X(v)}" y="${H-b+20}" text-anchor="middle">${v}</text>`).join('')+`<text x="${(l+w-r)/2}" y="${H-4}" text-anchor="middle">${c.x}</text>`+c.s.map((s,i)=>`<polyline fill="none" stroke="${COL[i]}" stroke-width="2" stroke-linejoin="round" points="${s.pts.map(p=>X(p[0]).toFixed(1)+','+Yy(p[1]).toFixed(1)).join(' ')}"/>`).join('')+`<g class="hv" visibility="hidden"><line y1="${t}" y2="${H-b}" stroke="var(--mid)"/>${c.s.map((s,i)=>`<circle r="5" fill="${COL[i]}" stroke="var(--sheet)" stroke-width="2"/>`).join('')}</g>`;
  hit=(px,tip,sv)=>{const v=x0+(px-l)/(w-l-r)*(x1-x0),g=$('.hv',sv);const p=c.s.map(s=>s.pts.reduce((a,b)=>Math.abs(b[0]-v)<Math.abs(a[0]-v)?b:a));g.setAttribute('visibility','visible');const x=X(p[0][0]);$('line',g).setAttribute('x1',x);$('line',g).setAttribute('x2',x);$$('circle',g).forEach((q,i)=>{q.setAttribute('cx',X(p[i][0]));q.setAttribute('cy',Yy(p[i][1]))});tip.innerHTML=c.x.split(',')[0]+' '+p[0][0]+'<br>'+c.s.map((s,i)=>s.name+' <b>'+p[i][1]+'</b>').join('<br>');return[x,Math.min(...p.map(q=>Yy(q[1])))-12]}}
 else{const narrow=w<520,l=narrow?0:Math.min(250,Math.max(...c.cat.map(q=>q.length))*7.6+14),bh=18,k=c.s.length,gh=(narrow?24:0)+k*(bh+2)+14,mx=Math.max(...c.s.flatMap(s=>s.v)),X=v=>l+v/mx*(w-l-84),bars=[];H=c.cat.length*gh+(c.ref?22:4);
  svg=c.cat.map((q,i)=>{const y=i*gh+4;return`<text style="fill:var(--ink)" x="${narrow?0:l-12}" y="${narrow?y+14:y+k*(bh+2)/2+4}" text-anchor="${narrow?'start':'end'}">${q}</text>`+c.s.map((s,j)=>{const yy=y+(narrow?24:0)+j*(bh+2),e=X(s.v[i]);bars.push([yy,i,j,e]);return`<path fill="${COL[j]}" d="M${l} ${yy}H${Math.max(l,e-4)}q4 0 4 4v${bh-8}q0 4 -4 4H${l}z"/><text class="v" x="${e+8}" y="${yy+14}">${fmt(s.v[i])}</text>`}).join('')}).join('')+(c.ref?`<line x1="${X(c.ref[0])}" x2="${X(c.ref[0])}" y1="0" y2="${H-20}" stroke="var(--ink)" stroke-dasharray="3 3"/><text x="${X(c.ref[0])}" y="${H-4}" text-anchor="middle">${c.ref[1]}</text>`:'');
  hit=(px,tip,sv,py)=>{const b=bars.reduce((a,q)=>Math.abs(q[0]+9-py)<Math.abs(a[0]+9-py)?q:a);tip.innerHTML=c.cat[b[1]]+'<br>'+(k>1?c.s[b[2]].name+' ':'')+'<b>'+fmt(c.s[b[2]].v[b[1]])+'</b>';return[Math.max(90,Math.min(w-90,(l+b[3])/2)),b[0]-6]}}
 const tab=c.type==='line'?`<table><thead><tr><th>${c.x}</th>${c.s.map(s=>`<th>${s.name}</th>`).join('')}</tr></thead><tbody>${c.s[0].pts.map((p,i)=>`<tr><td>${p[0]}</td>${c.s.map(s=>`<td>${s.pts[i][1]}</td>`).join('')}</tr>`).join('')}</tbody></table>`:`<table><tbody>${c.cat.map((q,i)=>`<tr><td>${q}</td>${c.s.map(s=>`<td>${k1(c)?s.name+' ':''}${fmt(s.v[i])}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
 el.innerHTML=`<h5>${c.t}</h5>${c.y?`<div style="font-size:15px;color:var(--ink2)">${c.y}</div>`:''}${leg}<div class="plot" style="margin-top:12px"><svg viewBox="0 0 ${w} ${H}" role="img" aria-label="${c.t}">${svg}</svg><div class="tip"></div></div>${c.note?`<p class="note">${c.note}</p>`:''}<details><summary>Show as table</summary><div class="scroll">${tab}</div></details>`;
 const pl=$('.plot',el),tip=$('.tip',el),sv=$('svg',el);pl.onpointermove=e=>{const b=sv.getBoundingClientRect(),s=w/b.width,[x,y]=hit((e.clientX-b.left)*s,tip,sv,(e.clientY-b.top)*s),h=tip.offsetWidth/2;tip.style.left=Math.max(h,Math.min(b.width-h,x/s))+'px';tip.style.top=y/s+'px';tip.style.opacity=1};pl.onpointerleave=()=>{tip.style.opacity=0;const g=$('.hv',sv);g&&g.setAttribute('visibility','hidden')}}
const k1=c=>c.s.length>1;
let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>$$('.chapter:not([hidden]) .chart').forEach(draw),120)});
/* parts */
const T={make:{all:'All processes',h:['Part','Material and stock','What matters','Files'],n:'Qty',row:r=>[`${esc(r[1])}${r[5]?`<small>${esc(r[5])} mm finished</small>`:''}`,`${esc(r[3])}${r[4]?`<small>${esc(r[4])}</small>`:''}`,`${esc(r[6])}${r[7]?`<small>${esc(r[7])}</small>`:''}`,r[8]],q:r=>r[2]},
 buy:{all:'All types',h:['Part','Specification','Check before buying'],n:'Qty',row:r=>[esc(r[1]),esc(r[2]),esc(r[4])],q:r=>r[3]},
 comp:{all:'All systems',h:['Part','CAD model','Mass, kg','Centre x, y, z, mm'],n:'Qty',row:r=>[`${esc(r[1])}${r[2]?`<small>${esc(r[2])}</small>`:''}`,esc(r[5]),r[4].toFixed(2),r[6]],q:r=>r[3]}};
for(const k in T){const c=T[k],q=$(`[data-q=${k}]`),f=$(`[data-f=${k}]`),G=[...new Set(D[k].map(r=>r[0]))];f.innerHTML=`<option value="">${c.all}</option>`+G.map(g=>`<option>${esc(g)}</option>`).join('');
 const go=()=>{const w=q.value.toLowerCase().trim(),R=D[k].filter(r=>(!f.value||r[0]===f.value)&&(!w||r.join(' ').replace(/<[^>]+>/g,' ').toLowerCase().includes(w)));$(`[data-sum=${k}]`).textContent=`${R.length} of ${D[k].length} lines`+(k==='comp'?`, ${R.reduce((a,r)=>a+r[4],0).toFixed(1)} kg`:'');
  $(`[data-t=${k}]`).innerHTML=R.length?G.map(g=>{const L=R.filter(r=>r[0]===g);return L.length?`<h4>${esc(g)}</h4><div class="scroll"><table class="${k}"><thead><tr>${c.h.map((h,i)=>`<th scope="col">${h}</th>${i?'':`<th scope="col" class="n">${c.n}</th>`}`).join('')}</tr></thead><tbody>${L.map(r=>'<tr>'+c.row(r).map((v,i)=>`<td>${v}</td>${i?'':`<td class="n">${c.q(r)}</td>`}`).join('')+'</tr>').join('')}</tbody></table></div>`:''}).join(''):'<p>No parts match. Clear the search or choose another group.</p>'};q.oninput=f.onchange=go;go()}
if(!embedded){addEventListener('hashchange',()=>route(true));route();addEventListener('load',()=>scrollTo(0,0))}
return show;
};
