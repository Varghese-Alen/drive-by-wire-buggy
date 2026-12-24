% Ride, roll and pitch behaviour from the kinematic curves, plus a half-car model over a bump.
function ride_roll
h=fileparts(mfilename('fullpath')); D=fullfile(h,'..','data'); S=jsondecode(fileread(fullfile(h,'..','..','08-simulation','results.json'))); H=jsondecode(fileread(fullfile(D,'hardpoints.json'))); g=9.81;
A=readtable(fullfile(D,'curves_front.csv')); B=readtable(fullfile(D,'curves_rear.csv')); v=H.vehicle; M=S.driver75; tf=v.trackF/1000; tr=v.trackR/1000; WB=v.wheelbase/1000;
kf=S.wheel_rate_Npm(1); kr=S.wheel_rate_Npm(2); hrc=interp1([0 WB],[H.results.rcR H.results.rcF],M.c(1))/1000; Kf=kf*tf^2/2; Kr=kr*tr^2/2; ms=M.m-S.unsprung_kg; arm=M.c(3)-hrc;
r.roll_axis_height_at_cg_mm=1000*hrc; r.roll_stiffness_Nm_per_deg=[Kf Kr]*pi/180; r.roll_gradient_deg_per_g=rad2deg(ms*g*arm/(Kf+Kr-ms*g*arm)); r.front_roll_stiffness_share_pct=100*Kf/(Kf+Kr);
r.pitch_deg_at_0p6g_braking=rad2deg(M.m*0.6*g*M.c(3)/WB*(1/(2*kf)+1/(2*kr))/WB); r.anti_dive_pct=0; r.anti_squat_pct=0;
P=[]; for ph=0:0.5:6, dz=1000*tan(deg2rad(ph))*[tf tr]/2; o=[interp1(A.travel_mm,A.camber_deg,dz(1),'linear','extrap')+ph, interp1(B.travel_mm,B.camber_deg,dz(2),'linear','extrap')+ph]; P(end+1,:)=[ph o dz interp1(A.travel_mm,A.toe_in_deg,dz(1))]; end %#ok<AGROW>
writetable(array2table(P,'VariableNames',{'roll_deg','outer_front_camber_to_ground_deg','outer_rear_camber_to_ground_deg','front_bump_mm','rear_bump_mm','outer_front_roll_steer_deg'}),fullfile(D,'roll_sweep.csv'));
% half-car: 100 mm high, 500 mm long smooth bump. ASSUMED tyre rate 60 N/mm. Progressive bump stops from 80 mm bump and 65 mm droop.
kt=6e4; mu=[1 1]*S.unsprung_kg/4; mb=ms/2; a=WB-M.c(1); b=M.c(1); Iy=M.I(2)/2; k=[kf kr]; c0=S.damper_wheel_Nspm(:)'; y0=zeros(8,1); T={}; road=@(x) 0.1*(x>0&x<0.5).*(1-cos(2*pi*x/0.5))/2;
f=figure('Visible','off','Position',[0 0 1200 420]); tiledlayout(1,3,'Padding','compact');
for sp=[10 20 30], U=sp/3.6; [t,y]=ode45(@(t,y) hc(t,y,U),0:0.001:2.5,y0,odeset('MaxStep',0.002,'RelTol',1e-5)); n=numel(t); tq=zeros(n,2); ac=zeros(n,1); tyre=zeros(n,2);
  for i=1:n, [dy,o]=hc(t(i),y(i,:)',U); tq(i,:)=o(1:2); tyre(i,:)=o(3:4); ac(i)=dy(5); end
  T(end+1,:)={sp,1000*max(tq(:,1)),1000*max(tq(:,2)),1000*min(tq(:,1)),1000*min(tq(:,2)),max(ac)/g,max(tyre(:,1)),max(tyre(:,2)),rad2deg(max(abs(y(:,2))))}; %#ok<AGROW>
  nexttile(1); hold on; plot(t,1000*tq(:,1),'DisplayName',sprintf('%d km/h',sp)); nexttile(2); hold on; plot(t,1000*tq(:,2)); nexttile(3); hold on; plot(t,ac/g);
end
w={'Front wheel travel (mm)','Rear wheel travel (mm)','Body acceleration (g)'}; for i=1:3, nexttile(i); title(w{i}); xlabel('time (s)'); grid on; end, nexttile(1); legend; exportgraphics(f,fullfile(D,'bump_ride.png'),'Resolution',130);
T=cell2table(T,'VariableNames',{'speed_kph','front_bump_mm','rear_bump_mm','front_droop_mm','rear_droop_mm','peak_body_g','peak_front_tyre_N','peak_rear_tyre_N','peak_pitch_deg'}); writetable(T,fullfile(D,'bump_ride.csv')); disp(T);
C=readtable(fullfile(D,'compliance.csv'),'TextType','string'); q=C(C.joint_choice=="nylon"&C.unit_load_1kN_or_100Nm=="lateral",:); r.compliance_steer_deg_per_kN=q.toe_deg'; r.compliance_camber_deg_per_kN=q.camber_deg';
fid=fopen(fullfile(D,'ride_roll.json'),'w'); fwrite(fid,jsonencode(r,'PrettyPrint',true)); fclose(fid); disp(r); disp(P([1 7 13],:));
  function [dy,o]=hc(t,y,U)
    zb=y(1); th=y(2); zu=y(3:4); vb=y(5); om=y(6); vu=y(7:8); x=U*(t-0.2); zr=[road(x);road(x-WB)]; zc=[zb+a*th;zb-b*th]; vc=[vb+a*om;vb-b*om]; tv=zu-zc; tvd=vu-vc;
    st=@(q) 4e5*max(q-0.08,0)+4e6*max(q-0.08,0).^2-4e5*max(-q-0.065,0); cc=c0(:).*(0.7+0.6*(tvd<0)); Fs=k(:).*tv+cc.*tvd+st(tv); W0=[ms*g*b/WB;ms*g*a/WB]/2+mu(:)*g; Ft=max(kt*(zr-zu)+W0,0);
    dy=[vb;om;vu;sum(Fs)/mb;(a*Fs(1)-b*Fs(2))/Iy;(Ft-W0-Fs)./mu(:)]; o=[tv;Ft];
  end
end
