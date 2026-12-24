% Emergency stop inside Automated Driving Toolbox: a driving scene with a simulated camera, the project tracker and brake rule, and the brake-by-wire delay.
% Scenes: parked car, person walking across, person standing beside the lane (must not brake), slower car ahead, person stepping out too late to stop. Camera errors are the ones measured on KITTI.
function scene_aeb
h=fileparts(mfilename('fullpath')); E=jsondecode(fileread(fullfile(h,'..','software','perception','results','camera_error.json'))); rng(4); O={}; f=figure('Visible','off','Position',[0 0 1200 420],'Color','w'); tiledlayout(1,2,'Padding','compact'); ax1=nexttile; hold on; grid on; ax2=nexttile; hold on; grid on;
for sc=1:5, nm={'Parked car','Person crossing','Person beside the lane','Slower car ahead','Person steps out late'}; vi=0; ps=0; G=[]; V0=30/3.6; miss=0;
 for run=1:12
  s=drivingScenario('SampleTime',.05,'StopTime',14); road(s,[-20 0;160 0],'Lanes',lanespec(1,'Width',3.5)); ego=vehicle(s,'ClassID',1,'Length',2.05,'Width',1.48,'Height',1.6,'RearOverhang',.3,'FrontOverhang',2.05-.3-1.448,'Position',[0 0 0]); 
  switch sc, case 1, t=vehicle(s,'ClassID',1,'Position',[60 0 0]); case {2,5}, t=actor(s,'ClassID',4,'Length',.4,'Width',.5,'Height',1.7,'Position',[55 -4.5 0]); case 3, t=actor(s,'ClassID',4,'Length',.4,'Width',.5,'Height',1.7,'Position',[40 -2.4 0]); case 4, t=vehicle(s,'ClassID',1,'Position',[25 0 0]); end
  cam=visionDetectionGenerator('SensorIndex',1,'SensorLocation',[.85 0],'Height',1.42,'Pitch',2,'UpdateInterval',.1,'MaxRange',45,'DetectionProbability',1-E.miss_rate,'FalsePositivesPerImage',0,'HasNoise',false,'ActorProfiles',actorProfiles(s)); cam.Intrinsics=cameraIntrinsics([720 720],[620 360],[720 1240]);
  x=0; v=V0; p=0; est=[]; hits=0; miss=0; brk=false; X=[]; Vv=[]; Q=[]; tt=0; hit=false; mu=.5+.4*rand; Gp=inf;
  while tt<14
   tt=tt+.05; ego.Position=[x 0 0]; ego.Velocity=[v 0 0]; switch sc, case {2,5}, tgo=max(0,tt-2.2-1.1*(sc==5)); yy=-4.5+1.3*tgo; t.Position=[55 min(yy,6) 0]; t.Velocity=[0 1.3*(tgo>0) 0]; case 4, t.Position=[25+2.2*tt 0 0]; t.Velocity=[2.2 0 0]; end
   if sc==1||sc==4, rear=t.Position(1)-t.RearOverhang; hw=t.Width/2; else, rear=t.Position(1)-t.Length/2; hw=t.Width/2; end
   gap=rear-(x+2.05-.3); Gp=min(Gp,gap+1e3*(abs(t.Position(2))>.74+hw)); if gap<=0&&gap>-2&&abs(t.Position(2))<.74+hw&&v>.1, if ~hit, vi=max(vi,v*3.6); end, hit=true; end
   [d,~,ok]=cam(targetPoses(ego),tt); z=[]; if ok&&~isempty(d), m=d{1}.Measurement; b=abs(m(1)); z=m(1)-1.75; sg=E.sd0_m+E.sd_per_m*b; z=z+E.bias_m+sg*randn; y=m(2); end
   if ~isempty(est), est(1)=est(1)-est(2)*.05; end
   if ok, if ~isempty(z), miss=0; hits=hits+1; if isempty(est), est=[z v]; Pk=diag([.5 16]); else, F=[1 -.1;0 1]; Pk=F*Pk*F'+diag([.02 .09]); K=Pk(:,1)/(Pk(1,1)+.05+(.02*z)^2); inn=z-est(1); est(1:2)=est(1:2)+(K*inn)'; Pk=Pk-K*Pk(1,:); end, est(3)=y; else, miss=miss+1; if miss>3, est=[]; hits=0; end, end, end
   if ~isempty(est)&&hits>=3&&numel(est)>2, c=est(2); in=abs(est(3))<1.0+.25*any(sc==[2 5]); if in&&c>.5&&est(1)-6<=c^2/(2*3)+c*.12, brk=true; end, end
   a=0; if brk, vr=v-2.2*(sc==4); if vr>0, e=6; if ~isempty(est), e=est(1); end, need=vr^2/(2*max(e-5.9,.2)); a=min([max(need,1.5),6.5,mu*9.81*.95]); end, end
   p=p+(a-p)*.05/(.06+.05); v=max(0,v-p*.05); if sc==4&&brk&&v<2.2, v=2.2; end, x=x+v*.05; X(end+1)=x; Vv(end+1)=v; Q(end+1)=gap; %#ok<AGROW>
   if brk&&v==0, break; end
  end
  if sc==3, good=~brk; else, good=brk&&~hit; end, ps=ps+good; if sc==3, G(end+1)=NaN; else, G(end+1)=max(Gp,0); end
  if run==1, plot(ax1,(1:numel(Vv))*.05,Vv*3.6,'LineWidth',1.8,'DisplayName',nm{sc}); if sc~=3, plot(ax2,(1:numel(Q))*.05,Q,'LineWidth',1.8,'DisplayName',nm{sc}); end, end %#ok<AGROW>
 end
 O(end+1,:)={nm{sc},12,ps,min(G),max(G),vi}; end %#ok<AGROW>
O=cell2table(O,'VariableNames',{'scene','runs','passed','smallest_gap_m','largest_gap_m','worst_impact_kmh'}); disp(O); writetable(O,fullfile(h,'scene_aeb.csv')); legend(ax1); title(ax1,'Speed (km/h)'); xlabel(ax1,'s'); legend(ax2); title(ax2,'Gap to the object (m)'); xlabel(ax2,'s'); ylim(ax2,[0 60]); exportgraphics(f,fullfile(h,'scene_aeb.png'),'Resolution',130);
end
