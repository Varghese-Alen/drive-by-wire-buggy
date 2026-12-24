% Handling manoeuvres on a four-wheel model of the buggy: double lane change, slalom, step steer and slow ramp steer.
% Uses the measured CAD mass, the suspension curves and the steering table. Steering goes through the steer-by-wire speed limits.
% maneuvers          runs all four and writes maneuvers.csv, traces and maneuvers.png
% P = maneuvers('params') gives the numbers; [T,Y] = maneuvers('open',steerfun,speed,time) runs one open-loop case.
function varargout=maneuvers(mode,varargin)
h=fileparts(mfilename('fullpath')); S=jsondecode(fileread(fullfile(h,'results.json'))); H=jsondecode(fileread(fullfile(h,'..','02-suspension','data','hardpoints.json'))); RR=jsondecode(fileread(fullfile(h,'..','02-suspension','data','ride_roll.json'))); v=H.vehicle;
P.m=S.driver75.m; P.Iz=S.driver75.I(3); P.L=v.wheelbase/1000; P.a=P.L-S.driver75.c(1); P.b=S.driver75.c(1); P.h=S.driver75.c(3); P.tf=v.trackF/1000; P.tr=v.trackR/1000; P.mu=.7; P.Ca=9; P.lamf=RR.front_roll_stiffness_share_pct/100; P.roll=RR.roll_gradient_deg_per_g;
if nargin==0, mode='all'; end
if strcmp(mode,'params'), varargout={P}; return, end
if strcmp(mode,'open'), [T,Y]=run(P,varargin{2},varargin{3},varargin{1},[]); varargout={T,Y}; return, end
f=figure('Visible','off','Position',[0 0 1300 760],'Color','w'); tiledlayout(2,2,'Padding','compact'); O={};
% 1. double lane change, scaled from the usual 3.5 m lanes: gates 1.1 x width + 0.25 m
nexttile; hold on; grid on; W=1.48; w1=1.1*W+.25; w2=W+1; xs=[0 12 24 36 48 60 75]; pth=@(x) 2.6*(smooth((x-13)/11)-smooth((x-35)/12)); best=0;
for U=15:40, [T,Y]=run(P,U/3.6,75/(U/3.6)+1,[],pth); [ok,mg]=gates(Y,W,w1,w2); if ok, best=U; keep=Y; keepT=T; end, O(end+1,:)={'Double lane change',U,ok,max(abs(Y(:,8))),mg,max(abs(Y(:,9)))}; if ~ok, break, end, end %#ok<AGROW>
plot(keep(:,1),keep(:,2),'LineWidth',2); for s=[-1 1], plot([0 12],s*w1/2*[1 1],'k-',[24 35],2.6+s*w2/2*[1 1],'k-',[47 60],s*w1/2*[1 1],'k-'); end, title(sprintf('Double lane change, cleared at %d km/h',best)); xlabel('m'); ylabel('m'); axis equal
writetable(array2table([keepT keep],'VariableNames',{'t','x','y','yaw','vx','vy','yawrate','steer_rad','ay_g','roll_deg','fzfl','fzfr','fzrl','fzrr'}),fullfile(h,'double_lane_change.csv'));
% 2. slalom, cones every 9 m
nexttile; hold on; grid on; bs=0; for U=15:40, q=@(x) 1.25*sin(pi*(x-4.5)/9).*min(1,max(0,x/9)); [T,Y]=run(P,U/3.6,60/(U/3.6)+1,[],q); xc=9:9:54; yc=interp1(Y(:,1),Y(:,2),xc); mg=min(abs(yc))-W/2; z=Y(:,1)<56; ok=mg>0&&max(Y(:,1))>54&&max(abs(Y(z,2)))<2.5; if ok, bs=U; ks=Y; end, O(end+1,:)={'Slalom, 9 m',U,ok,max(abs(Y(:,8))),mg,max(abs(Y(:,9)))}; if ~ok, break, end, end %#ok<AGROW>
if bs, plot(ks(:,1),ks(:,2),'LineWidth',2); end, plot(9:9:54,0*(1:6),'k^','MarkerFaceColor','k'); title(sprintf('Slalom, 9 m cones, cleared at %d km/h',bs)); xlabel('m'); ylabel('m'); axis equal
% 3. step steer
nexttile; hold on; grid on; for U=[15 20 25 30], [T,Y]=run(P,U/3.6,2.5,@(t) deg2rad(5)*(t>.2),[]); r=rad2deg(Y(:,6)); rs=mean(r(end-100:end)); i=find(r>.9*rs,1); plot(T,r,'LineWidth',1.6,'DisplayName',sprintf('%d km/h',U)); O(end+1,:)={'Step steer, 5 deg',U,true,max(abs(Y(:,8))),T(i)-.2,max(abs(Y(:,9)))}; end %#ok<AGROW>
legend('Location','southeast'); title('Step steer, 5 deg at the wheels: yaw rate (deg/s)'); xlabel('s');
% 4. ramp steer at 30 km/h: grip limit and balance
nexttile; hold on; grid on; [T,Y]=run(P,30/3.6,14,@(t) deg2rad(1.6)*t,[]); ay=abs(Y(:,8)); under=rad2deg(Y(:,7))-rad2deg(P.L*Y(:,6)./Y(:,4)); plot(ay,rad2deg(Y(:,7)),'LineWidth',2); [am,ia]=max(ay); lift=find(min(Y(:,[10:13]),[],2)<=1,1); k=ay>.1&ay<.4&T<T(ia); kus=polyfit(ay(k),under(k),1); title(sprintf('Ramp steer at 30 km/h: limit %.2f g, understeer %.1f deg/g',am,kus(1))); xlabel('sideways acceleration (g)'); ylabel('road wheel angle (deg)');
R.limit_g=am; R.understeer_deg_per_g=kus(1); if isempty(lift), R.inner_wheel_lift_g=NaN; else, R.inner_wheel_lift_g=ay(lift); end, R.lane_change_kmh=best; R.slalom_kmh=bs; R.grip=P.mu; R.front_roll_share=P.lamf; R.roll_at_limit_deg=max(abs(Y(:,9)));
O=cell2table(O,'VariableNames',{'manoeuvre','speed_kmh','cleared','peak_g','margin_m_or_rise_s','peak_roll_deg'}); disp(O); disp(R); writetable(O,fullfile(h,'maneuvers.csv')); fid=fopen(fullfile(h,'maneuvers.json'),'w'); fwrite(fid,jsonencode(R,'PrettyPrint',true)); fclose(fid); exportgraphics(f,fullfile(h,'maneuvers.png'),'Resolution',130);
end
function y=smooth(s), s=min(max(s,0),1); y=s.^3.*(10-15*s+6*s.^2); end
function [ok,mg]=gates(Y,W,w1,w2), x=Y(:,1); y=Y(:,2); q=x>=0&x<=12|x>=47&x<=60; r=x>=24&x<=35; mg=min(min(w1/2-abs(y(q)))-W/2,min(w2/2-abs(y(r)-2.6))-W/2); ok=mg>0&&max(x)>60; end
function [T,Y]=run(P,U,tend,steer,pth)
% state: x y yaw vy r, steer. Speed is held. Road wheel steer limited to 40 deg/s and 35 deg, 27 ms delay in the command
g=9.81; dt=.002; n=round(tend/dt); x=0;y=0;ps=0;vy=0;r=0;d=0;ay=0;phi=0; T=(0:n-1)'*dt; Y=zeros(n,13); buf=zeros(14,1);
for i=1:n
  if isempty(pth), dc=steer(T(i)); else, La=max(2.2,.32*U+.8); xa=x+La*cos(ps); ya=pth(xa); al=atan2(ya-y,xa-x)-ps; dc=atan(2*P.L*sin(al)/La)+.012*(ay*g); end
  buf=[dc;buf(1:end-1)]; rt=max(min((buf(end)-d)/.05,deg2rad(40)),-deg2rad(40)); d=max(min(d+rt*dt,deg2rad(35)),-deg2rad(35));
  FL=P.m*g*P.b/P.L/2; RL=P.m*g*P.a/P.L/2; dF=P.m*ay*g*P.h*P.lamf/P.tf; dR=P.m*ay*g*P.h*(1-P.lamf)/P.tr;      % ay in g, positive to the left loads the right side
  Fz=[FL-dF FL+dF RL-dR RL+dR]; 
  if Fz(1)<0||Fz(2)<0, e=min(Fz(1:2)); if Fz(1)<0, Fz=[0 2*FL Fz(3)+e*P.tf/P.tr Fz(4)-e*P.tf/P.tr]; else, Fz=[2*FL 0 Fz(3)-e*P.tf/P.tr Fz(4)+e*P.tf/P.tr]; end, end
  if Fz(3)<0, Fz(1:2)=Fz(1:2)+[1 -1]*Fz(3)*P.tr/P.tf; Fz(3:4)=[0 2*RL]; elseif Fz(4)<0, Fz(1:2)=Fz(1:2)+[-1 1]*Fz(4)*P.tr/P.tf; Fz(3:4)=[2*RL 0]; end, Fz=max(Fz,0);
  xw=[P.a P.a -P.b -P.b]; yw=[P.tf -P.tf P.tr -P.tr]/2; vx=U; ang=[d d 0 0]; F=zeros(1,4);
  for w=1:4, a=ang(w)-atan2(vy+xw(w)*r,vx-yw(w)*r); mu=P.mu*(1-.12*(Fz(w)/700-1)); mu=min(max(mu,.4),P.mu*1.1); F(w)=mu*Fz(w)*tanh(P.Ca*a/mu); end
  Fy=F(1)*cos(d)+F(2)*cos(d)+F(3)+F(4); Mz=P.a*(F(1)+F(2))*cos(d)+(F(1)-F(2))*sin(d)*P.tf/2-P.b*(F(3)+F(4));
  vy=vy+(Fy/P.m-U*r)*dt; r=r+Mz/P.Iz*dt; ay=ay+(Fy/P.m/g-ay)*dt/.06; phi=phi+(P.roll*ay-phi)*dt/.12;
  ps=ps+r*dt; x=x+(U*cos(ps)-vy*sin(ps))*dt; y=y+(U*sin(ps)+vy*cos(ps))*dt; Y(i,:)=[x y ps U vy r d Fy/P.m/g phi Fz]; if abs(vy)>U*2||x>1e3, break, end
end, T=T(1:i); Y=Y(1:i,:);
end
