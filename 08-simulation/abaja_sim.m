% aBAJA 2027 - sizing and closed-loop event checks (first-principles model, not CarMaker)
% Reads ../02-suspension/data/hardpoints.json, mass_table.csv, kin_*.csv. Writes results.json, figures and CarMaker values.
function abaja_sim
here=fileparts(mfilename('fullpath')); D=fullfile(here,'..','02-suspension','data'); g=9.81;
H=jsondecode(fileread(fullfile(D,'hardpoints.json'))); v=H.vehicle; r=H.results; T=readtable(fullfile(here,'..','parts','mass_table.csv'),'TextType','string','Delimiter',',','ReadVariableNames',true,'NumHeaderLines',0);
WB=v.wheelbase/1000; Rl=v.Rl/1000; hitch=1.706;
% ---- mass properties, kerb and with driver (75 kg and rulebook 113 kg)
P=[T.x_mm T.y_mm T.z_mm]/1000; J=[T.Ixx_kgm2 T.Iyy_kgm2 T.Izz_kgm2]; m=T.mass_kg;
comb=@(md) mprops([m;md],[P;0.66 0 0.64],[J;md*[0.075 0.085 0.045]]);
K=mprops(m,P,J); A=comb(75); B=comb(113); un=T.group=="06_Wheels"|contains(T.part,["Hub","Knuckle","Upright","StubAxle","FrontDisc","FrontCaliper"]);
S.kerb=K; S.driver75=A; S.driver113=B; S.unsprung_kg=sum(m(un));
front=T.x_mm>700; muF=sum(m(un&front)); muR=sum(m(un&~front));
WF=A.m*A.c(1)/WB; WR=A.m-WF; S.axle_front_kg=WF; S.axle_rear_kg=WR; S.front_pct=100*WF/A.m;
S.SSF=(mean([v.trackF v.trackR])/2000)/A.c(3);
% ---- ride: spring rates for target frequencies
fF=1.5; fR=1.7; msF=(WF-muF)/2; msR=(WR-muR)/2; kwF=(2*pi*fF)^2*msF; kwR=(2*pi*fR)^2*msR;
S.wheel_rate_Npm=[kwF kwR]; S.spring_rate_Npm=[kwF/r.MRf^2 kwR/r.MRr^2]; z=0.35;
S.damper_wheel_Nspm=2*z*[sqrt(kwF*msF) sqrt(kwR*msR)]; S.damper_shock_Nspm=S.damper_wheel_Nspm./[r.MRf r.MRr].^2;
S.static_defl_mm=1000*g*[msF/kwF msR/kwR];
% ---- brakes: motorcycle calipers, assumed torque per bar per wheel
Cf=4.0; Cr=2.3; Amc=pi/4*20.6^2; mu=0.8;
FzF=@(a,M) M.m*(M.c(1)*g+a*M.c(3))/WB; FzR=@(a,M) M.m*g-FzF(a,M); a=mu*g;
pF=mu*FzF(a,B)*Rl/(2*Cf); pR=mu*FzR(a,B)*Rl/(2*Cr); pl=max(pF,pR); S.lock_pressure_bar=[pF pR]; 
Fmc=pl*0.1*Amc; S.master_force_N=Fmc; ratio=217/45; S.pedal_force_N=Fmc/ratio;
actRatio=45/150; S.bbw_force_N=Fmc*actRatio; S.bbw_spec_N=1.2*S.bbw_force_N; strokeMC=12; % MC rod 45 mm, BBW link 150 mm, pad 217 mm above pivot
 S.bbw_stroke_mm=strokeMC/actRatio;
% ---- steering effort, parked, worst case (113 kg driver)
N=B.m*B.c(1)/WB*g/2; b=0.178; e=0.054; Mk=mu*N*sqrt(b^2/8+e^2); lift=N*e*sind(10.8)*sind(35); arm=0.095;
Fr=2*(Mk+lift)/arm; S.rack_force_N=Fr; S.column_Nm=Fr*v.pinionR/1000/0.85; S.sbw_spec_Nm=1.2*S.column_Nm; S.sbw_motor_Nm=S.sbw_spec_Nm/3/0.95;
S.col_deg_per_road_deg=r.steer_ratio; S.sbw_col_rpm_at_40dps=40*r.steer_ratio/6;
% ---- powertrain: 51.2 V, battery power held below 9 kW, 10.24 reduction
i=10.24; eta=0.92; em=0.88; Tmax=45; Pb=8500; Pm=Pb*em; Crr=0.05; CdA=1.1; vv=(0:0.1:16)';
F=min(Tmax*i*eta/Rl, Pm*eta./max(vv,.1)); res=B.m*g*Crr+0.6*CdA*vv.^2; ix=find(F>res,1,'last'); vrpm=6000*2*pi/60/i*Rl; S.top_speed_kph=3.6*min(vv(ix),vrpm);
S.motor_rpm_at_30=30/3.6/Rl*i*60/2/pi; S.max_grade_pct=100*tan(asin(min(1,(F(1)-B.m*g*Crr)/(B.m*g)))); S.fuse_A_max=9000/51.2;
S.range_h_at_30=3.07*0.85/((A.m*g*Crr+0.6*CdA*(30/3.6)^2)*(30/3.6)/1000/eta/em);
% ---- AEB, 100 pts: reach 30+-3 km/h inside 45 m, stop 6 m (+-3) from car
rng(1); n=0; Tab=[]; fig=figure('Visible','off','Position',[0 0 1100 420]); subplot(1,2,1); hold on; grid on
for mu_=[0.5 0.7 0.9], for M={A,B}, for s=1:10
  o=aeb(M{1},mu_,WB,Rl,i*eta,Tmax,Crr,Cf,Cr,hitch); n=n+1; Tab(n,:)=[mu_ M{1}.m o.v45 o.vmax o.gap o.dec]; if s==1, plot(o.x,o.v*3.6); end %#ok<AGROW>
end, end, end
yline(33,'r--'); yline(27,'r--'); xline(45,'k:'); xlabel('distance from start (m)'); ylabel('speed (km/h)'); title('AEB: six conditions, one run each');
S.aeb=struct('runs',n,'gap_mean',mean(Tab(:,5)),'gap_min',min(Tab(:,5)),'gap_max',max(Tab(:,5)),'vmax',max(Tab(:,4)),'v45_min',min(Tab(:,3)),'pass',sum(Tab(:,5)>3&Tab(:,5)<9&Tab(:,4)<33&Tab(:,3)>=27),'gap_max_low_mu',max(Tab(Tab(:,1)==.5,5)));
% ---- LKA, 150 pts: 10R 10L 20R 20L, 3.5 m lane, wheels must stay inside
subplot(1,2,2); hold on; grid on; L=[];
for sp=[15 20 25 30], w=lka(A,sp/3.6,WB,v,0.7); L(end+1,:)=[sp w.emax w.margin w.ay w.dmax w.rate]; plot(w.s,w.e*100,'DisplayName',sprintf('%d km/h',sp)); end %#ok<AGROW>
legend('Location','best'); xlabel('distance (m)'); ylabel('offset from lane centre (cm)'); title('Lane keeping, \mu = 0.7'); 
S.lka=array2table(L,'VariableNames',{'speed_kph','max_offset_m','wheel_margin_m','ay_ms2','steer_deg','steer_rate_dps'});
exportgraphics(fig,fullfile(here,'aeb_lka.png'),'Resolution',130);
fid=fopen(fullfile(here,'results.json'),'w'); fwrite(fid,jsonencode(S,'PrettyPrint',true)); fclose(fid); disp(S); disp(S.kerb); disp(S.driver75); disp(S.aeb); disp(S.lka);
end
function q=mprops(m,P,J)
q.m=sum(m); q.c=sum(m.*P)/q.m; d=P-q.c; q.I=[sum(J(:,1)+m.*(d(:,2).^2+d(:,3).^2)) sum(J(:,2)+m.*(d(:,1).^2+d(:,3).^2)) sum(J(:,3)+m.*(d(:,1).^2+d(:,2).^2))];
end
function o=aeb(M,mu,WB,Rl,GR,Tmax,Crr,Cf,Cr,hitch)
g=9.81; dt=0.005; car=95; x=0; v=0; p=0; Tm=0; I=0; k=0; braking=false; acmd=0; X=[];V=[]; buf=[]; est=NaN; aflt=0; vprev=0;
while k<8000
  k=k+1; gap=car-x;                 % x = front hitch position from the start line
  if mod(k,10)==0                            % 20 Hz perception, 100 ms latency, noise grows with range, sees 25 m
    buf(end+1)=gap+randn*(0.03+0.012*gap); if numel(buf)>2, meas=buf(end-2); else, meas=NaN; end %#ok<AGROW>
    if meas<25, if isnan(est), est=meas-0.1*v; else, est=0.75*est+0.25*(meas-0.1*v); end, end
  end
  if ~isnan(est), est=est-v*dt; end
  tgt=30/3.6; if ~isnan(est) && ~braking && est-6<= v^2/(2*3.0)+v*0.12, braking=true; end
  if braking, need=v^2/(2*max(est-6,0.15)); acmd=min(need,6.5); Tc=0; if v<0.3, acmd=3; end
  else, err=tgt-v; I=min(max(I+err*dt*25,0),25); Tc=min(max(40*err+I,0),Tmax); Tc=min(Tc,M.m*2.4*Rl/GR+M.m*g*Crr*Rl/GR); acmd=0; end
  Tm=Tm+(Tc-Tm)*dt/0.05; pc=max(0,(acmd-Crr*g))*M.m*Rl/(2*(Cf+Cr)); if ~braking, pc=0; end
  p=p+(pc-p)*dt/0.06;
  FzF=M.m*(M.c(1)*g+aflt*M.c(3))/WB; FzR=M.m*g-FzF; Fb=min(2*Cf*p/Rl,mu*FzF)+min(2*Cr*p/Rl,mu*FzR); Fx=min(Tm*GR/Rl,mu*FzR);
  a=(Fx-Fb-(v>0)*M.m*g*Crr-0.66*v^2)/M.m; aflt=aflt+(-a-aflt)*dt/0.05; v=max(0,v+a*dt); x=x+v*dt; X(end+1)=x; V(end+1)=v; %#ok<AGROW>
  if braking && v==0, break; end
end
i45=find(X>=45,1); o.v45=V(i45)*3.6; o.vmax=max(V)*3.6; o.gap=car-x; o.x=X; o.v=V; o.dec=0;
end
function w=lka(M,U,WB,veh,mu)
g=9.81; dt=0.005; lf=WB-M.c(1); lr=M.c(1); R=25; seg=[20 0;R*deg2rad(10) -1/R;R*deg2rad(10) 1/R;10 0;R*deg2rad(20) -1/R;R*deg2rad(20) 1/R;25 0]; sc=[0;cumsum(seg(:,1))]; kap=@(s) seg(min(find(s>=sc,1,'last'),7),2);
s=0; e=0.15; ps=0; vy=0; rr=0; d=0; dl=0; buf=repmat([e ps 0],22,1); E=[];Sx=[];AY=0;DM=0;RT=0; Ca=@(Fz) 9*Fz; % cornering stiffness 9 /rad x load, off-road tyre estimate
Ff=M.m*g*lr/WB; Fr_=M.m*g*lf/WB; k=0; dc=0; prev=[1.4 1.15];
while s<sc(end)-2
  k=k+1; La=max(3.5,0.75*U);
  buf=[[e ps kap(min(s+U*0.27,sc(end)-1))];buf(1:end-1,:)];
  if mod(k,7)==0, q=buf(21,:)+[0.03 0.005 0].*randn(1,3); dc=atan(WB*q(3))*1.0-atan(2*WB*(q(1)+La*sin(q(2)))/La^2); dc=max(min(dc,deg2rad(35)),-deg2rad(35)); end
  rt=max(min((dc-d)/0.08,deg2rad(40)),-deg2rad(40)); d=d+rt*dt; RT=max(RT,abs(rt));
  af=d-(vy+lf*rr)/U; ar=-(vy-lr*rr)/U; sat=@(a,Fz) mu*Fz*tanh(Ca(Fz)*a/(mu*Fz)); Yf=sat(af,Ff); Yr=sat(ar,Fr_);
  ay=(Yf*cos(d)+Yr)/M.m; vy=vy+(ay-U*rr)*dt; rr=rr+(lf*Yf*cos(d)-lr*Yr)/M.I(3)*dt;
  kk=kap(s); sd=(U*cos(ps)-vy*sin(ps))/(1-e*kk); s=s+sd*dt; e=e+(U*sin(ps)+vy*cos(ps))*dt; ps=ps+(rr-kk*sd)*dt;
  E(end+1)=e; Sx(end+1)=s; AY=max(AY,abs(ay)); DM=max(DM,abs(d)); if abs(e)>3||k>1e5, break; end %#ok<AGROW>
end
w.e=E; w.s=Sx; w.emax=max(abs(E)); w.margin=1.75-(veh.trackF/2000+0.09)-w.emax; w.ay=AY; w.dmax=rad2deg(DM); w.rate=rad2deg(RT);
end
