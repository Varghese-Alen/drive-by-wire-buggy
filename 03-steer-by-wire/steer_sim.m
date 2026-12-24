% Steer-by-wire response: 60 mm 400 W servo, 10:1 planetary, 3:1 belt, clutch, column, rack. Includes parked load, moving load and faults.
function steer_sim
h=fileparts(mfilename('fullpath')); S=jsondecode(fileread(fullfile(h,'..','08-simulation','results.json'))); K=readtable(fullfile(h,'..','02-suspension','data','curves_steer.csv')); N=30; eff=.95*.92; Tpk=3.81; Trat=1.27; J=0.6e-4+0.1e-4+0.02/N^2; Tl=S.column_Nm;
r.column_torque_parked_Nm=Tl; r.servo_torque_parked_Nm=Tl/(N*eff); r.column_torque_at_rated_Nm=Trat*N*eff; r.column_torque_at_peak_Nm=Tpk*N*eff; r.margin_on_rated=r.column_torque_at_rated_Nm/Tl;
road=@(q) interp1(rad2deg(K.rack_mm/20),(K.left_steer_deg+K.right_steer_deg)/2,q,'linear','extrap'); lock=rad2deg(54/20)*0.95; dt=1e-4;
cs={'Centre to full lock, parked',0,lock,1;'Lock to lock, parked',-lock,lock,1;'20 deg column step, 30 km/h',0,20,.35;'5 deg column step, 30 km/h',0,5,.35}; f=figure('Visible','off','Position',[0 0 1200 400]); tiledlayout(1,3,'Padding','compact'); O={};
for k=1:4, q=deg2rad(cs{k,2}); tg=deg2rad(cs{k,3}); w=0; Tq=0; I=0; n=round(1.2/dt); Q=zeros(1,n); U=Q; tm=(0:n-1)*dt; 
  for i=1:n, if tm(i)>.012, e=tg-q; amax=.45*(Tpk*N*eff-Tl*cs{k,4})/(J*N^2); wr=sign(e)*min(sqrt(2*amax*abs(e)),(3000-2100*(cs{k,4}<1))/N*2*pi/60); wr=sign(e)*min(abs(wr),45*abs(e)); ew=wr-w; I=max(min(I+ew*dt*150,Trat*N),-Trat*N); lim=Tpk; if cs{k,4}<1, lim=0.8; end, Tc=max(min(12*ew+I,lim*N),-lim*N); else, Tc=0; end
    Tq=Tq+(Tc-Tq)*dt/.0015; Tf=Tl*cs{k,4}*tanh(w/.05); w=w+(Tq*eff-Tf)/(J*N^2)*dt; q=q+w*dt; Q(i)=rad2deg(q); U(i)=Tq/N; end
  if k==2, z=1:10:n; writetable(table(tm(z)',Q(z)',U(z)','VariableNames',{'time_s','column_deg','servo_torque_Nm'}),fullfile(h,'sbw_trace.csv')); end
  d=cs{k,3}-cs{k,2}; i90=find(Q-cs{k,2}>=.9*d,1); i10=find(Q-cs{k,2}>=.1*d,1); O(end+1,:)={cs{k,1},1000*tm(i90),100*(max(Q)-cs{k,3})/d,abs(cs{k,3}-Q(end)),abs(road(Q(i90))-road(Q(i10)))/(tm(i90)-tm(i10)),max(abs(U))}; nexttile(min(k,3)-(k==2)); hold on; plot(1000*tm,Q,'DisplayName',cs{k,1}); end %#ok<AGROW>
O=cell2table(O,'VariableNames',{'case','time_to_90pct_ms','overshoot_pct','final_error_deg_column','road_wheel_rate_deg_s','peak_servo_torque_Nm'}); disp(O); writetable(O,fullfile(h,'sbw_response.csv'));
nexttile(1); title('Column angle, parked (deg)'); xlabel('ms'); grid on; legend('Location','southeast'); nexttile(2); 
% fault: servo runs away at full torque while driving; the monitor opens the clutch when command and column disagree
FC={'no torque limit, trip at 10 deg',Tpk,10,.03,4000;'0.8 Nm limit, trip at 5 deg',.8,5,.03,4000;'0.8 Nm and 900 rpm limit, trip at 3 deg, 15 ms clutch',.8,3,.015,900}; FT={};
for c=1:3, q=0; w=0; open=NaN; V=zeros(1,6000); Tq=0; for i=1:6000, t=i*dt; Tc=0; if t>.05, Tc=FC{c,2}*N; end, if isnan(open)&&rad2deg(abs(q))>FC{c,3}, open=t+.005+FC{c,4}; end, if ~isnan(open)&&t>open, Tc=0; Tq=0; w=w*exp(-dt/.01); end
  Tq=Tq+(Tc-Tq)*dt/.0015; w=w+(Tq*eff-.35*Tl*tanh(w/.05))/(J*N^2)*dt; w=min(w,FC{c,5}/N*2*pi/60); q=q+w*dt; V(i)=rad2deg(q); end
  hold on; plot((1:6000)*.1,V,'DisplayName',FC{c,1}); FT(end+1,:)={FC{c,1},max(V),abs(road(max(V)))}; end %#ok<AGROW>
FT=cell2table(FT,'VariableNames',{'protection','column_deg','road_wheel_deg'}); disp(FT); writetable(FT,fullfile(h,'sbw_runaway.csv'));
title('Runaway servo, clutch opens (deg)'); xlabel('ms'); grid on; legend('Location','southeast'); nexttile(3); title('Small steps at 30 km/h (deg)'); xlabel('ms'); grid on; legend('Location','southeast'); xlim([0 400]); exportgraphics(f,fullfile(h,'steer_response.png'),'Resolution',130);
r.manual_wheel_force_N=Tl/0.135; fid=fopen(fullfile(h,'steer_results.json'),'w'); fwrite(fid,jsonencode(r,'PrettyPrint',true)); fclose(fid); disp(r);
end
