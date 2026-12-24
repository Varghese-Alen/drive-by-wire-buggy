% Independent check of the ANSYS compliance results: rigid arms on spring joints, small displacements, solved directly.
% Compare with the 'stiffarms' rows of compliance.csv (nylon bushes, arms 10x stiffer in ANSYS, so small differences are expected).
function compliance_check
here=fullfile(fileparts(mfilename('fullpath')),'..','data'); H=jsondecode(fileread(fullfile(here,'hardpoints.json'))); F=structfun(@(x)x(:)',H.front,'UniformOutput',false); R=structfun(@(x)x(:)',H.rear,'UniformOutput',false);
kb=[8000 15000 15000]; kj=[1 1 1]*25000; ks=1e5; hw=43;
% bodies: 1 lower arm, 2 upper arm, 3 knuckle. joint = {body a (0 = chassis), body b, point, stiffness}
Jf={0,1,F.LF,kb;0,1,F.LR,kb;0,2,F.UF,kb;0,2,F.UR,kb;1,3,F.LBJ,kj;2,3,F.UBJ,kj}; Kf=asm(Jf);
Kf=Kf+link(3,F.TRI,F.TRO,1/(2/25000+norm(F.TRI-F.TRO)/(2.05e6*pi/4*(16^2-11^2)))); Kf=Kf+link(2,F.SU,F.SL,ks);
Jr={0,1,R.LIF,kb;0,1,R.LIR,kb;1,3,[hw R.LOF(2:3)],kj;1,3,[-hw R.LOR(2:3)],kj;0,2,R.UI,kb;2,3,R.UO,kj}; Kr=asm(Jr)+link(1,R.SU,R.SL,ks);
Kf=Kf+eye(18)*1; Kr=Kr+eye(18)*1;   % a trace of stiffness stops links spinning freely
A=readtable(fullfile(here,'compliance.csv'),'TextType','string'); out={};
for ax=["front","rear"]
  if ax=="front", K=Kf; W=F.WC; else, K=Kr; W=R.WC; end, C=[W(1:2) 0];
  for c=["lateral","braking","wheel_centre_fore_aft","aligning"]
    switch c, case "lateral", f=wr(C,[0 -1000 0]); case "braking", f=wr(C,[-1000 0 0]); case "wheel_centre_fore_aft", f=wr(W,[1000 0 0]); otherwise, f=[0;0;0;0;0;1e5]; end
    u=K\[zeros(12,1);f]; q=u(13:18); th=q(4:6); toe=-rad2deg(th(3)); cam=-rad2deg(th(1)); w=q(1:3)'+cross(th',W);
    r=A(A.axle==ax & A.joint_choice=="stiffarms" & A.unit_load_1kN_or_100Nm==c,:); out(end+1,:)={ax,c,toe,r.toe_deg,cam,r.camber_deg,w(1),r.wheel_centre_x_mm}; %#ok<AGROW>
  end
end
T=cell2table(out,'VariableNames',{'axle','load','toe_matlab','toe_ansys','camber_matlab','camber_ansys','x_matlab_mm','x_ansys_mm'}); disp(T); writetable(T,fullfile(here,'compliance_check_ansys_vs_matlab.csv'));
end
function f=wr(p,F), f=[F(:);cross(p,F)']; end
function G=pt(p), G=[eye(3) -[0 -p(3) p(2);p(3) 0 -p(1);-p(2) p(1) 0]]; end
function K=asm(J), K=zeros(18); for i=1:size(J,1), B=zeros(3,18); G=pt(J{i,3}); if J{i,1}>0, B(:,(J{i,1}-1)*6+(1:6))=-G; end, B(:,(J{i,2}-1)*6+(1:6))=G; K=K+B'*diag(J{i,4})*B; end, end
function K=link(b,p,q,k), e=(q-p)/norm(q-p); B=zeros(1,18); B((b-1)*6+(1:6))=e*pt(q); K=k*(B'*B); end
