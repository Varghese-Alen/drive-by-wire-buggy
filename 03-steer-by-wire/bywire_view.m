% Opens the by-wire units in MATLAB: loads the cut CAD meshes, moves every part with the simulated motion and writes a film and a picture.
% bywire_view('steer') or bywire_view('brake'). Needs cad/bywire_cutaway (export_cutaway.py) and the traces from steer_sim / brake_sim.
function bywire_view(unit)
h=fileparts(mfilename('fullpath')); D=fullfile(h,'..','cad','bywire_cutaway'); J=jsondecode(strrep(fileread(fullfile(D,'parts.json')),'"_view"','"view_"')); W=J.view_; J=rmfield(J,'view_'); N=fieldnames(J);
bg=[249 244 234]/255; ink=[16 18 17]/255; plum=[143 51 80]/255; blue=[37 125 224]/255; st=strcmp(unit,'steer');
if st, T=readtable(fullfile(h,'sbw_trace.csv')); q=T.column_deg; u=T.servo_torque_Nm; tl={'Column angle (deg)','Servo torque (Nm)'}; out=fullfile(h,'steer_unit_matlab'); tend=.62; head='Steer-by-wire: lock to lock, car parked';
else, T=readtable(fullfile(h,'..','04-brakes','bbw_trace.csv')); q=T.rod_mm; u=T.rod_force_N; tl={'Push rod travel (mm)','Push rod force (N)'}; out=fullfile(h,'..','04-brakes','brake_unit_matlab'); tend=.16; head='Brake-by-wire: full brake'; end
f=figure('Visible','off','Color',bg,'Position',[0 0 1280 720],'Renderer','opengl'); a=axes(f,'Position',[.01 .02 .64 .86]); hold(a,'on'); G=struct('n',{},'g',{},'p',{});
for i=1:numel(N), p=J.(N{i}); if ~strcmp(p.unit,unit), continue, end
  if st && any(strcmp(N{i},{'RackHousing','Rack','Pinion_20T','LowerColumn'})), continue, end
  fl=p.files; if ischar(fl), fl={fl}; end, rot=~any(strcmp(p.kind,{'fix','nut'})); w=find(contains(fl,'__whole')); if ~(rot&&~isempty(w)&&~contains(N{i},{'Clutch_','Pulley_60T','Sleeve'})), w=numel(fl); w=find(contains(fl,'__cut')); if isempty(w), w=1; end, end
  m=stlread(fullfile(D,fl{w(1)})); g=hgtransform(a); patch('Faces',m.ConnectivityList,'Vertices',m.Points,'Parent',g,'FaceColor',p.colour(:)','EdgeColor','none','FaceLighting','flat','AmbientStrength',.45,'DiffuseStrength',.7,'SpecularStrength',.25); G(end+1)=struct('n',N{i},'g',g,'p',p); end %#ok<AGROW>
axis(a,'equal','off','vis3d'); 
if st, o=W.steer_open(:); s=W.steer_servo(:); x=W.steer_axis(:); K=J.SBW_Clutch_Rotor.at(:); c=K+s*42-x*62; d=o+.12*s+.15*x; up=-s; va=9.6; else, c=[1318;-10;468]; d=[.05;-.62;.9]; up=[0;0;1]; va=12.5; end
d=d/norm(d); a.Projection='perspective'; campos(a,(c+d*1700)'); camtarget(a,c'); camup(a,up'); camva(a,va); camlight(a,'headlight'); light(a,'Position',(c+800*(cross(d,up)+up))','Color',[.6 .57 .5]);
annotation(f,'textbox',[.02 .90 .7 .08],'String',head,'EdgeColor','none','FontSize',20,'FontName','Georgia','Color',ink); note=annotation(f,'textbox',[.67 .02 .32 .06],'String','','EdgeColor','none','FontSize',11,'Color',ink);
Y={q,u}; for k=1:2, b=axes(f,'Position',[.72 .57-.45*(k-1) .25 .30],'Color',bg,'XColor',ink,'YColor',ink); hold(b,'on'); grid(b,'on'); cl=plum; if k==2, cl=blue; end, plot(b,1000*T.time_s,Y{k},'Color',[.8 .75 .65],'LineWidth',1.5); L(k)=plot(b,0,0,'Color',cl,'LineWidth',2); P(k)=plot(b,0,0,'o','MarkerFaceColor',cl,'MarkerEdgeColor',bg,'MarkerSize',9); xlim(b,[0 1000*tend]); title(b,tl{k},'Color',ink,'FontWeight','normal'); xlabel(b,'time (ms)'); end %#ok<AGROW>
nf=96; tv=linspace(0,tend,nf); v=VideoWriter([out '.mp4'],'MPEG-4'); v.FrameRate=16; v.Quality=88; open(v);
for i=1:nf, z=interp1(T.time_s,q,tv(i)); if st, turn(G,deg2rad(z),J); else, slide(G,z); end
  for k=1:2, e=T.time_s<=tv(i); set(L(k),'XData',1000*T.time_s(e),'YData',Y{k}(e)); set(P(k),'XData',1000*tv(i),'YData',interp1(T.time_s,Y{k},tv(i))); end
  note.String=sprintf('%.0f ms, shown %.0f times slower',1000*tv(i),(nf/16)/tend); drawnow; F=getframe(f); writeVideo(v,F); if i==round(nf*.45), imwrite(F.cdata,[out '.png']); end, end
close(v); fprintf('%s frames %d size %dx%d parts %d\n',unit,nf,size(F.cdata,2),size(F.cdata,1),numel(G));
end
function turn(G,q,J)   % q is the column angle; the belt gives 3, the planetary 10 more
C=J.SBW_Pulley_20T.at(:)';
for g=G, x=g.p.axis(:)'; o=g.p.at(:)'; switch g.p.kind
  case {'col','pul'}, M=rot(o,x,q); case {'small','carrier'}, M=rot(C,x,3*q); case 'mot', M=rot(C,x,30*q);
  case 'planet', M=rot(C,x,3*q)*rot(o,x,3*q*(1-108/48)-3*q); otherwise, M=eye(4); end, set(g.g,'Matrix',M); end
end
function slide(G,s)    % s is the rod travel in mm; the pedal pivots at z 350, the rod pushes at 500, the cylinder sits at 395
r=45/150; for g=G, x=g.p.axis(:)'; o=g.p.at(:)'; M=eye(4); switch g.p.kind
  case 'nut', M=makehgtform('translate',s*x); case {'scr','mot'}, M=rot(o,x,-2*pi*s/10); case 'p1', M=makehgtform('translate',r*s*x); case 'p2', M=makehgtform('translate',.55*r*s*x);
  case 's1', M=sq(x,1443,23,r*s,.55*r*s); case 's2', M=sq(x,1479,27,.55*r*s,0); otherwise
    if strcmp(g.n,'BrakePedal_Al'), M=rot([1400 -55 350],[0 1 0],atan(s/150)); elseif strcmp(g.n,'BBW_LostMotionLink'), M=makehgtform('translate',[s 0 0]); end, end, set(g.g,'Matrix',M); end
end
function M=sq(~,x0,l,a,b), k=(l+b-a)/l; M=eye(4); M(1,1)=k; M(1,4)=x0+a-k*x0; end   % spring between two moving ends
function M=rot(o,x,q), M=makehgtform('translate',o)*makehgtform('axisrotate',x,q)*makehgtform('translate',-o); end
