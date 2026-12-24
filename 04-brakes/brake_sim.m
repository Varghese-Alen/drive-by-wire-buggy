% Brake sizing and brake-by-wire response. Reads the vehicle results; writes brake_results.json, CSV tables and brake_response.png
function brake_sim
h=fileparts(mfilename('fullpath')); S=jsondecode(fileread(fullfile(h,'..','08-simulation','results.json'))); g=9.81; WB=1.4478; R=.285; Cf=4.0; Cr=2.3; Amc=pi/4*20.6^2;
% --- balance: which axle locks first, for each grip level (113 kg driver)
M=S.driver113; T=[]; for mu=0.3:0.1:0.9, NfI=M.m*(M.c(1)*g+mu*g*M.c(3))/WB; NrI=M.m*g-NfI; pf=mu*NfI*R/(2*Cf); pr=mu*NrI*R/(2*Cr); 
  p1=min(pf,pr); % first axle lock pressure solved with the real deceleration
  for i=1:50, ax=2*p1*(Cf+Cr)/R/M.m; Nf=M.m*(M.c(1)*g+ax*M.c(3))/WB; p1=min(mu*Nf*R/(2*Cf),mu*(M.m*g-Nf)*R/(2*Cr)); end, ax=2*p1*(Cf+Cr)/R/M.m; Nf=M.m*(M.c(1)*g+ax*M.c(3))/WB; fr=mu*Nf*R/(2*Cf)<=mu*(M.m*g-Nf)*R/(2*Cr);
  T(end+1,:)=[mu max(pf,pr) p1 ax/g 100*ax/(mu*g) fr (30/3.6)^2/(2*ax) max(pf,pr)*.1*Amc/(217/45)]; end %#ok<AGROW>
B=array2table(T,'VariableNames',{'grip','four_wheel_lock_bar','first_lock_bar','decel_at_first_lock_g','efficiency_pct','front_locks_first','stop_from_30_m','pedal_force_all_lock_N'}); disp(B); writetable(B,fullfile(h,'brake_balance.csv'));
% --- rear pressure cut that keeps the front axle locking first up to 0.9 grip
mu=.9; NfI=M.m*(M.c(1)*g+mu*g*M.c(3))/WB; NrI=M.m*g-NfI; r.rear_pressure_factor_needed=0.95*(NrI/Cr)/(NfI/Cf); q=r.rear_pressure_factor_needed; V=[];
for mu=.3:.1:.9, p1=30; for i=1:80, ax=2*p1*(Cf+q*Cr)/R/M.m; Nf=M.m*(M.c(1)*g+ax*M.c(3))/WB; p1=min(mu*Nf*R/(2*Cf),mu*(M.m*g-Nf)*R/(2*q*Cr)); end, ax=2*p1*(Cf+q*Cr)/R/M.m; Nf=M.m*(M.c(1)*g+ax*M.c(3))/WB; V(end+1,:)=[mu p1 ax/g 100*ax/mu/g Nf/Cf<=(M.m*g-Nf)/(q*Cr) (30/3.6)^2/2/ax]; end %#ok<AGROW>
V=array2table(V,'VariableNames',{'grip','first_lock_bar','decel_at_first_lock_g','efficiency_pct','front_locks_first','stop_from_30_m'}); disp(V); writetable(V,fullfile(h,'brake_balance_with_valve.csv'));
% --- heat: one stop from top speed 57.6 km/h, and ten stops from 30 km/h without cooling
E=.5*M.m*(57.6/3.6)^2; E30=.5*M.m*(30/3.6)^2; fs=2*Cf/(2*(Cf+Cr)); md=[.432 .71]; share=[fs/2 1-fs]; c=480; r.disc_rise_one_stop_C=E*share./(md*c); r.disc_rise_ten_30kph_stops_C=10*E30*share./(md*c);
% --- brake-by-wire: 60 mm integrated servo, 1:1 belt, SFU1610 ball screw (10 mm lead), lost-motion link to pedal, hydraulic load
lead=.01; eff=.9; Tpk=3.81; Trat=1.27; J=0.6e-4+0.35e-4+0.5e-4; Fmax=S.bbw_force_N; Fspec=S.bbw_spec_N; stroke=S.bbw_stroke_mm/1000; dt=5e-5; r.motor_torque_needed_Nm=Fmax*lead/(2*pi*eff); r.force_at_rated_torque_N=Trat*2*pi*eff/lead; r.force_at_peak_torque_N=Tpk*2*pi*eff/lead;
load=@(x) Fmax*(max(x-0.3*stroke,0)/(0.7*stroke)).^1.6; f=figure('Visible','off','Position',[0 0 1200 400]); tiledlayout(1,3,'Padding','compact'); O={};
cs={'Full brake, 48 V supply',1,3500,Tpk;'Half brake, 48 V supply',.5^(1/1.6)*.7+.3,3500,Tpk;'Full brake, weak supply (24 V)',1,1700,Tpk;'Full brake, 7 mm/s catalogue actuator',1,42,Tpk};
for k=1:4, tgt=cs{k,2}*stroke; x=0; w=0; I=0; X=zeros(1,round(.5/dt)); Fq=X; tm=(0:numel(X)-1)*dt; Tq=0; wmax=cs{k,3}*2*pi/60;
  for i=1:numel(X), if tm(i)>.010, e=tgt-x; wr=min(sqrt(2*0.35*Tpk/J*max(e,0)*2*pi/lead),wmax); if e<0, wr=-20; end, ew=wr-w; I=max(min(I+ew*dt*2,Trat),-Trat); Tc=max(min(.06*ew+I+load(x)*lead/(2*pi*eff),Tpk),-Tpk); else, Tc=0; end
    Tq=Tq+(Tc-Tq)*dt/.001; w=w+(Tq-load(x)*lead/(2*pi*eff)-.02*sign(w))/J*dt; if x<=0&&w<0, w=0; end, x=x+w*lead/(2*pi)*dt; X(i)=x; Fq(i)=load(x); end
  if k==1, z=1:20:numel(X); writetable(table(tm(z)',1000*X(z)',Fq(z)','VariableNames',{'time_s','rod_mm','rod_force_N'}),fullfile(h,'bbw_trace.csv')); end
  F90=.9*load(tgt); t90=tm(find(Fq>=F90,1)); if isempty(t90), t90=NaN; end, O(end+1,:)={cs{k,1},1000*t90,1000*max(X),100*(max(Fq)/load(tgt)-1),1000*max(diff(X))/dt}; %#ok<AGROW>
  nexttile(1); hold on; plot(1000*tm,1000*X,'DisplayName',cs{k,1}); nexttile(2); hold on; plot(1000*tm,Fq); end
O=cell2table(O,'VariableNames',{'case','time_to_90pct_force_ms','stroke_mm','overshoot_pct','peak_speed_mm_s'}); disp(O); writetable(O,fullfile(h,'bbw_response.csv'));
nexttile(1); xlabel('ms'); title('Push rod travel (mm)'); grid on; xlim([0 200]); legend('Location','southeast'); nexttile(2); xlabel('ms'); title('Push rod force (N)'); grid on; xlim([0 200]); nexttile(3); plot(B.grip,B.decel_at_first_lock_g,'o-',B.grip,B.grip,'k--'); hold on; plot(V.grip,V.decel_at_first_lock_g,'s-'); xlabel('tyre grip \mu'); title('Braking reached before first lock (g)'); grid on; legend('no valve','ideal','rear valve fitted','Location','northwest'); exportgraphics(f,fullfile(h,'brake_response.png'),'Resolution',130);
r.bbw_peak_power_W=Fmax*max(O.peak_speed_mm_s(1))/1000; fid=fopen(fullfile(h,'brake_results.json'),'w'); fwrite(fid,jsonencode(r,'PrettyPrint',true)); fclose(fid); disp(r);
end
