% Colours each solved beam element by its combined stress (axial + bending + torsion), from the ANSYS element tables
function plot_fea(src)
here=fileparts(mfilename('fullpath')); c={'front','rear','side','roll','bump3g','bump3g_rear'};
t={'Front impact 21.8 kN','Rear impact 21.8 kN','Side impact 10.9 kN','Rollover 10.9 kN','Front wheel 3g bump','Rear wheel 3g bump'};
sec=[31.75 1.65;25.4 1.25;25.4 2.11;31.75 2.41;25.4 3.05]; f=figure('Visible','off','Position',[0 0 1500 900]); tl=tiledlayout(2,3,'TileSpacing','compact','Padding','compact');
for k=1:6
  L=readlines(fullfile(src,[c{k} '.csv'])); L=L(startsWith(strtrim(L),'E')); M=str2double(split(L,',')); M=M(:,2:end);
  s=sec(round(M(:,12)),:); I=pi/64*(s(:,1).^4-(s(:,1)-2*s(:,2)).^4);
  a=abs(M(:,1))+hypot(M(:,2),M(:,3)); b=abs(M(:,4))+hypot(M(:,5),M(:,6)); ta=abs(M(:,7)).*s(:,1)./(4*I); tb=abs(M(:,8)).*s(:,1)./(4*I);
  e=max(sqrt(a.^2+3*ta.^2),sqrt(b.^2+3*tb.^2)); ax=nexttile; scatter3(M(:,9),M(:,10),M(:,11),9,e,'filled'); axis equal off; view(125,22); clim([0 435]); colormap(ax,turbo); title(sprintf('%s: max %.0f MPa',t{k},max(e)));
end
cb=colorbar; cb.Layout.Tile='east'; cb.Label.String='Combined stress (MPa), scale tops out at 435 MPa yield'; exportgraphics(f,fullfile(here,'cage_stress.png'),'Resolution',120);
end
