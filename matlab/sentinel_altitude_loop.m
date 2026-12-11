% Optional Simulink practical: create a new, in-memory altitude control model.
% Requires MATLAB and Simulink; generated model is not saved automatically.
mdl = 'sentinelcam_altitude_demo';
assert(~bdIsLoaded(mdl),'Close the existing model of this name before running.');
new_system(mdl);
add_block('simulink/Sources/Step',[mdl '/Reference'],'Time','1','After','20','Position',[40 85 70 115]);
add_block('simulink/Math Operations/Sum',[mdl '/Error'],'Inputs','+-','Position',[120 86 145 114]);
add_block('simulink/Continuous/PID Controller',[mdl '/Controller'],'P','1.2','I','0.14','D','0.85','N','15','Position',[190 75 272 125]);
add_block('simulink/Continuous/Transfer Fcn',[mdl '/Vertical plant'],'Numerator','1','Denominator','[1 0.8 0]','Position',[320 75 410 125]);
add_block('simulink/Sinks/To Workspace',[mdl '/Record'],'VariableName','height_signal','SaveFormat','Timeseries','Position',[468 80 545 120]);
add_line(mdl,'Reference/1','Error/1'); add_line(mdl,'Error/1','Controller/1');
add_line(mdl,'Controller/1','Vertical plant/1'); add_line(mdl,'Vertical plant/1','Record/1');
add_line(mdl,'Vertical plant/1','Error/2','autorouting','on');
set_param(mdl,'StopTime','40','ReturnWorkspaceOutputs','on');
out = sim(mdl); h = out.get('height_signal');
figure('Color','w'); plot(h.Time,h.Data,'LineWidth',2); hold on; yline(20,'--');
grid on; xlabel('Time (s)'); ylabel('Altitude (m)'); title('Synthetic linear altitude loop');
fprintf('Peak altitude %.3f m; final altitude %.3f m\n',max(h.Data),h.Data(end));
