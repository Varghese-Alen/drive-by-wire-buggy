% aBAJA 2027 - suspension and steering hardpoints and kinematics
% Frame: x forward from rear axle, y left, z up from ground, mm. Left side solved, right side mirrored.
% Targets: KPI 10.8, caster 10, scrub 54, trail 49.9, camber -2 / -1.5.
function kinematics
here = fullfile(fileparts(mfilename('fullpath')),'..','data');
v.wheelbase=1447.8; v.trackF=1270; v.trackR=1219.2; v.Rl=285; v.Rfree=292;
v.camberF=-2; v.camberR=-1.5; v.rackTravel=54; v.pinionR=20;
KPI=10.8; CAS=10; scrub=54; trail=49.9;
gnd=[v.wheelbase+trail, v.trackF/2-scrub, 0];
axisPt=@(z) [gnd(1)-z*tand(CAS), gnd(2)-z*tand(KPI), z];
F.LBJ=axisPt(205); F.UBJ=axisPt(385);
F.LF=[1580 195 305]; F.LR=[1330 195 305];
F.WC=[v.wheelbase v.trackF/2 v.Rl];
F.spin=[0 cosd(2) sind(2)];                  % -2 deg camber
rcT=180;
zU=fzero(@(z) rcF(setUca(F,z),v)-rcT,[400 520]);
F=setUca(F,zU);
% steering: outer tie rod on arm ahead of kingpin, fit inner point for least bump steer, offset for Ackermann
best=inf;
for dy=0:4:24
  G=F; k=axisPt(300); G.TRO=k+[95 dy 0];
  f=@(p) bump(G,p,v);
  [p,e]=fminsearch(f,[210 390],optimset('Display','off','TolX',1e-3));
  G.TRI=[G.TRO(1) p(1) p(2)];
  a=steerPair(G,v);
  c=abs(a.ack-90)/100+e*0.5;                 % aim for ~90 % Ackermann with low bump steer
  if c<best, best=c; Fb=G; ab=a; end
end
F=Fb;
F.SL=F.UF*0+[1450 0 0]; t=0.80; m=(F.UF+F.UR)/2; F.SL=m+t*(F.UBJ-m); F.SL(1)=1440; F.SU=[1440 264 744];   % upper mount set so a stock Fox Float 3 fits: 16.5 in extended, 4.7 in travel
u=F.UBJ-m; u(1)=0; u=u/norm(u); F.SL=F.SL+30*[0 -u(3) u(2)];   % shock eye sits 30 mm above the arm on a welded clevis
% rear: H-arm with single upper link
R.WC=[0 v.trackR/2 v.Rl]; R.LOF=[65 535 205]; R.LOR=[-65 535 205]; R.LIF=[170 262 290]; R.LIR=[-170 262 290];
R.UO=[-20 535 370]; R.UI=[-20 255 450];
zR=fzero(@(z) rcR(setfield(R,'UI',[-20 255 z]),v)-215,[375 560]); R.UI(3)=zR; %#ok<SFLD>
R.SL=[95 465 0]; R.SL(3)=interp1([262 535],[290 205],465); R.SU=[95 311 588];   % stock Float 3: 16.5 in extended, 4.7 in travel
u=[0 535-262 205-290]; u=u/norm(u); R.SL=R.SL+30*[0 -u(3) u(2)];
% travel sweeps
tr=-75:12.5:100; Tf=zeros(numel(tr),8); Tr=Tf;
for i=1:numel(tr)
  s=frontAt(F,tr(i),0); Tf(i,:)=[tr(i) s.dWC(1) s.dWC(2) s.camber s.toe s.caster s.ls s.dcp];
  q=rearAt(R,tr(i));    Tr(i,:)=[tr(i) 0 q.dWC(1) q.camber 0 0 q.ls q.dcp];
end
names={'travel_mm','dx_wc_mm','dy_wc_mm','camber_deg','toe_in_deg','caster_deg','shock_len_mm','dy_contact_mm'};
writetable(array2table(Tf,'VariableNames',names),fullfile(here,'kin_front.csv'));
writetable(array2table(Tr,'VariableNames',names),fullfile(here,'kin_rear.csv'));
rk=-54:10.8:54; S=zeros(numel(rk),3);
for i=1:numel(rk), a=frontAt(F,0,rk(i)); b=frontAt(F,0,-rk(i)); S(i,:)=[rk(i) a.toe -b.toe]; end
writetable(array2table(S,'VariableNames',{'rack_mm','left_deg','right_deg'}),fullfile(here,'kin_steer.csv'));
i0=find(tr==0); mrF=-gradient(Tf(:,7),tr(:)); mrR=-gradient(Tr(:,7),tr(:));
r.rcF=rcF(F,v); r.rcR=rcR(R,v); r.MRf=mrF(i0); r.MRr=mrR(i0); r.bumpsteer_max=max(abs(Tf(:,5)));
r.camber_rangeF=[min(Tf(:,4)) max(Tf(:,4))]; r.camber_rangeR=[min(Tr(:,4)) max(Tr(:,4))];
r.inner_deg=ab.in; r.outer_deg=ab.out; r.ackermann_pct=ab.ack;
r.turnR_outer_m=(v.wheelbase/sind(ab.out)+scrub)/1000; r.shockF=Tf(i0,7); r.shockR=Tr(i0,7);
r.shockF_range=[min(Tf(:,7)) max(Tf(:,7))]; r.shockR_range=[min(Tr(:,7)) max(Tr(:,7))];
r.pinion_deg_each_way=rad2deg(v.rackTravel/v.pinionR);
r.steer_ratio=r.pinion_deg_each_way/mean([ab.in ab.out]);
out.vehicle=v; out.front=F; out.rear=R; out.results=r;
fid=fopen(fullfile(here,'hardpoints.json'),'w'); fwrite(fid,jsonencode(out,'PrettyPrint',true)); fclose(fid);
disp(F); disp(R); disp(r); extended(F,R,v,here);
end
function F=setUca(F,z), F.UF=[1545 215 z]; F.UR=[1330 215 z]; end
function h=rcF(F,v), h=rc(F.LF,F.LR,F.LBJ,F.UF,F.UR,F.UBJ,v.trackF/2); end
function h=rcR(R,v), h=rc(R.LIF,R.LIR,(R.LOF+R.LOR)/2,R.UI,R.UI,R.UO,v.trackR/2); end
function h=rc(a,b,o,c,d,p,t)   % front-view roll centre, pivots parallel to x
m1=(o(3)-a(3))/(o(2)-a(2)); m2=(p(3)-c(3))/(p(2)-c(2));
y=((c(3)-m2*c(2))-(a(3)-m1*a(2)))/(m1-m2); z=a(3)+m1*(y-a(2)); h=-t*z/(y-t);
end
function e=bump(G,p,v)
G.TRI=[G.TRO(1) p(1) p(2)]; e=0;
for d=[-75 -50 -25 25 50 75 100], s=frontAt(G,d,0); e=e+s.toe^2; end
e=sqrt(e/7);
end
function a=steerPair(G,v)
x=frontAt(G,0,v.rackTravel); y=frontAt(G,0,-v.rackTravel); A=[x.toe y.toe]; a.in=max(abs(A)); a.out=min(abs(A));
k=2*(v.trackF/2-54); ideal=acotd(cotd(a.in)+k/v.wheelbase); a.ack=100*(a.in-a.out)/(a.in-ideal);
end
function s=frontAt(F,dz,rack)
g=@(th) pose(F,th,rack); f=@(th) getz(g(th))-dz; g0=dz/345; s=g(fzero(f,g0+[-0.09 0.09]));
end
function z=getz(s), z=s.dWC(3); end
function s=pose(F,th,rack)
L=rotx(F.LBJ,F.LF,th);
% upper ball joint on its circle about the UCA axis, at fixed distance from L
u=F.UBJ-F.UF; D2=norm(F.UBJ-F.LBJ)^2;
h=@(b) sum((rotx(F.UBJ,F.UF,b)-L).^2)-D2; b=fzero(h,th); U=rotx(F.UBJ,F.UF,b);
T0=F.TRI+[0 rack 0];
T=tri(L,norm(F.TRO-F.LBJ),U,norm(F.TRO-F.UBJ),T0,norm(F.TRO-F.TRI),F.TRO);
A0=fr(F.LBJ,F.UBJ,F.TRO); A1=fr(L,U,T); Rm=A1*A0'; mv=@(p) (L'+Rm*(p-F.LBJ)')';
w=mv(F.WC); sp=(Rm*F.spin')'; if sp(2)<0, sp=-sp; end
s.dWC=w-F.WC; s.camber=-asind(sp(3)/norm(sp)); s.toe=atan2d(-sp(1),sp(2))*-1; 
kp=U-L; s.caster=atan2d(-kp(1),kp(3));
sl=rotx(F_SL(F),F.UF,b); s.ls=norm(sl-F_SU(F));
c0=F.WC+[0 0 -F.WC(3)]; c1=w+[0 0 -1]*F.WC(3); s.dcp=c1(2)-c0(2)-F.WC(3)*sind(s.camber+2);
s.L=L; s.U=U; s.kpi=atan2d(-kp(2),kp(3)); yc=F.WC(2)+s.dcp; p=L+kp*((c1(3)-L(3))/kp(3)); s.scrub=yc-p(2); s.trail=p(1)-w(1); s.yc=yc;
end
function p=F_SL(F), if isfield(F,'SL'), p=F.SL; else, p=F.UBJ; end, end
function p=F_SU(F), if isfield(F,'SU'), p=F.SU; else, p=[0 0 0]; end, end
function q=rotx(p,o,t), d=p-o; c=cos(t); s=sin(t); q=o+[d(1) c*d(2)-s*d(3) s*d(2)+c*d(3)]; end
function M=fr(a,b,c), x=(b-a)/norm(b-a); z=cross(x,c-a); z=z/norm(z); y=cross(z,x); M=[x' y' z']; end
function p=tri(A,ra,B,rb,C,rc,guess)
ex=(B-A)/norm(B-A); i=dot(ex,C-A); ey=(C-A-i*ex); ey=ey/norm(ey); ez=cross(ex,ey); d=norm(B-A); j=dot(ey,C-A);
x=(ra^2-rb^2+d^2)/(2*d); y=(ra^2-rc^2+i^2+j^2)/(2*j)-i/j*x; z2=ra^2-x^2-y^2; z=sqrt(max(z2,0));
p1=A+x*ex+y*ey+z*ez; p2=A+x*ex+y*ey-z*ez; if norm(p1-guess)<norm(p2-guess), p=p1; else, p=p2; end
end
function q=rearAt(R,dz), f=@(t) gz(rp(R,t))-dz; g0=dz/273; q=rp(R,fzero(f,g0+[-0.12 0.12])); end
function z=gz(q), z=q.dWC(2); end
function q=rp(R,t)
O=R.LOF; I=R.LIF; L=rotx(O,I,t); L(1)=R.UO(1); u=R.UO; D2=(u(2)-O(2))^2+(u(3)-O(3))^2;
h=@(b) sum((rotx(u,R.UI,b)-L).^2)-D2; b=fzero(h,t); U=rotx(u,R.UI,b);
a0=atan2(u(3)-O(3),u(2)-O(2)); a1=atan2(U(3)-L(3),U(2)-L(2)); d=a1-a0;
w=rotx(R.WC,O,d); w=w-O+L; q.dWC=[w(2)-R.WC(2) w(3)-R.WC(3)]; q.camber=-1.5-rad2deg(d);
sl=rotx(R.SL,I,t); q.ls=norm(sl-R.SU); q.dcp=q.dWC(1)+R.WC(3)*sin(d); q.L=L; q.U=U;
end

function extended(F,R,v,here)   % full kinematic curves, steering geometry and build-error sensitivity
tr=(-75:5:100)'; A=[]; B=[];
for z=tr'
  a=frontAt(F,z,0); q=rearAt(R,z); up=[0 0 z];
  hF=rc(F.LF-up,F.LR-up,a.L-up,F.UF-up,F.UR-up,a.U-up,a.yc); hR=rc(R.LIF-up,R.LIR-up,q.L-up,R.UI-up,R.UI-up,q.U-up,R.WC(2)+q.dcp);
  A(end+1,:)=[z a.camber a.toe a.caster a.kpi a.scrub a.trail a.dcp hF a.ls]; B(end+1,:)=[z q.camber 0 q.dcp hR q.ls]; %#ok<AGROW>
end
A(:,11)=-gradient(A(:,10),tr); B(:,7)=-gradient(B(:,6),tr);
writetable(array2table(A,'VariableNames',{'travel_mm','camber_deg','toe_in_deg','caster_deg','kpi_deg','scrub_mm','trail_mm','half_track_change_mm','roll_centre_mm','shock_len_mm','motion_ratio'}),fullfile(here,'curves_front.csv'));
writetable(array2table(B,'VariableNames',{'travel_mm','camber_deg','toe_in_deg','half_track_change_mm','roll_centre_mm','shock_len_mm','motion_ratio'}),fullfile(here,'curves_rear.csv'));
S=[]; for k=-54:6:54, a=frontAt(F,0,k); b=frontAt(F,0,-k); id=NaN; if abs(k)>1, ai=max(abs([a.toe b.toe])); id=acotd(cotd(ai)+2*(v.trackF/2-54)/v.wheelbase); end, S(end+1,:)=[k a.toe -b.toe a.camber b.camber id]; end %#ok<AGROW>
writetable(array2table(S,'VariableNames',{'rack_mm','left_steer_deg','right_steer_deg','left_camber_deg','right_camber_deg','ideal_outer_deg'}),fullfile(here,'curves_steer.csv'));
G={}; base=mF(F,v); for n={'LF','LR','LBJ','UF','UR','UBJ','TRI','TRO','SL','SU'}, for ax=2:3, X=F; X.(n{1})(ax)=X.(n{1})(ax)+3; d=mF(X,v)-base; G(end+1,:)=[{'front',n{1},char('x'+ax-1)} num2cell(d)]; end, end %#ok<AGROW>
base=mR(R,v); for n={'LI','LO','UI','UO','SL','SU'}, for ax=2:3, X=R; if n{1}(1)=='L', m={[n{1} 'F'],[n{1} 'R']}; else, m=n; end, for j=1:numel(m), X.(m{j})(ax)=X.(m{j})(ax)+3; end, d=mR(X,v)-base; G(end+1,:)=[{'rear',n{1},char('x'+ax-1)} num2cell(d)]; end, end %#ok<AGROW>
T=cell2table(G,'VariableNames',{'axle','point','axis','d_bump_steer_deg','d_camber_change_deg','d_roll_centre_mm','d_motion_ratio'}); writetable(T,fullfile(here,'hardpoint_sensitivity.csv')); disp(T)
disp('front curves'); disp(A([1 16 end],:)); disp('rear'); disp(B([1 16 end],:)); disp(S([1 end],:));
end
function m=mF(F,v)
a=frontAt(F,-75,0); b=frontAt(F,100,0); c=frontAt(F,-5,0); d=frontAt(F,5,0); t=[a.toe b.toe]; [~,i]=max(abs(t)); m=[t(i) b.camber-a.camber rcF(F,v) (c.ls-d.ls)/10];
end
function m=mR(R,v), a=rearAt(R,-75); b=rearAt(R,100); c=rearAt(R,-5); d=rearAt(R,5); m=[0 b.camber-a.camber rcR(R,v) (c.ls-d.ls)/10]; end
