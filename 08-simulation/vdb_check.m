% Checks maneuvers.m against the MathWorks Vehicle Dynamics Blockset block "Vehicle Body 3DOF Dual Track" with the same mass, size and tyre stiffness.
function vdb_check
h=fileparts(mfilename('fullpath')); P=maneuvers('params'); g=9.81; md='buggy_vdb'; if bdIsLoaded(md), close_system(md,0); end, new_system(md); load_system('vehdynlibeom'); b=[md '/car']; add_block('vehdynlibeom/Vehicle Body 3DOF Dual Track',b);
set_param(b,'inputMode','External longitudinal velocity'); set_param(b,'frontSteerMode','on'); 
Fn=P.m*g/4; Cf=P.Ca*Fn; Cr=Cf;   % the block scales stiffness with load over Fznom, as our tyre does
q={'m',P.m,'a',P.a,'b',P.b,'h',P.h,'Cy_f',Cf,'Cy_r',Cr,'NF',2,'NR',2,'Fznom',Fn}; for i=1:2:numel(q), try, set_param(b,q{i},num2str(q{i+1},10)); catch e, disp(e.message), end, end
D=get_param(b,'DialogParameters'); fn=fieldnames(D); t=intersect({'w','Izz','mu','sigma_f','sigma_r','Af','Cd'},fn); disp(cellfun(@(x)[x '=' get_param(b,x)],t','UniformOutput',false));
set_param(b,'w',mat2str([P.tf P.tr])); set_param(b,'Izz',num2str(P.Iz,10)); try, set_param(b,'Af','0.001'); catch, end
ph=get_param(b,'PortHandles'); n=numel(ph.Inport); names=get_param(find_system(b,'LookUnderMasks','all','FollowLinks','on','SearchDepth',1,'BlockType','Inport'),'Name'); disp(names');
C={}; for u=[10 20 30], for dg=[1 2 3]
  for i=1:n, k=[md '/in' num2str(i)]; if getSimulinkBlockHandle(k)<0, add_block('simulink/Sources/Step',k); add_line(md,['in' num2str(i) '/1'],['car/' num2str(i)]); end
    set_param(k,'Time','0.2','Before','0','After','0','SampleTime','0'); 
    if contains(names{i},'WhlAngF'), set_param(k,'After',sprintf('[%g %g]',deg2rad(dg),deg2rad(dg)),'Before','[0 0]'); elseif contains(names{i},'xdot'), set_param(k,'Before',num2str(u/3.6,10),'After',num2str(u/3.6,10)); end, end
  if getSimulinkBlockHandle([md '/info'])<0, add_block('simulink/Sinks/To Workspace',[md '/info'],'VariableName','info'); add_line(md,'car/1','info/1'); end
  o=sim(md,'StopTime','3','MaxStep','0.005'); I=o.info; r=I.InertFrm.Cg.Ang; f=fieldnames(r); rr=I.BdyFrm.Cg.AngVel.r.Data; rv=rr(end); tv=I.BdyFrm.Cg.AngVel.r.Time; %#ok<NASGU>
  PL=P; [T,Y]=maneuvers('open',@(t)deg2rad(dg)*(t>.2),u/3.6,3); rm=Y(end,6); C(end+1,:)={u,dg,rad2deg(rm),rad2deg(rv),100*(rm/rv-1),Y(end,8)}; end, end %#ok<AGROW>
C=cell2table(C,'VariableNames',{'speed_kmh','wheel_angle_deg','yaw_rate_buggy_model','yaw_rate_mathworks_block','difference_pct','sideways_g'}); disp(C); writetable(C,fullfile(h,'vdb_check.csv')); close_system(md,0);
end
