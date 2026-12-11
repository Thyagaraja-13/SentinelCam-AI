% SentinelCam AI: replay the actual synthetic fixture used by Python.
% Base MATLAB. Start from any directory. Demonstration file paths are relative to this script.
clear; clc;
root = fileparts(fileparts(mfilename('fullpath')));
fixture = fullfile(root,'demonstrations','medical-delivery','fixture');
tel = readtable(fullfile(fixture,'telemetry.csv'));
truth = readtable(fullfile(fixture,'truth.csv'));
[matched,idx] = ismember(tel.time_s,truth.time_s);
assert(all(matched),'Telemetry and truth time bases do not match.');
ref = [truth.truth_e(idx),truth.truth_n(idx)];
gps = [tel.gps_e,tel.gps_n]; navic = [tel.navic_e,tel.navic_n];
validGPS = all(isfinite(gps),2); validNavIC = all(isfinite(navic),2);
fused = NaN(size(gps)); kf = fused;
x = []; P = []; tLast = NaN;
for k = 1:height(tel)
    zsum = zeros(2,1); w = 0;
    if validGPS(k), zsum = zsum + gps(k,:)'/3^2; w = w+1/3^2; end
    if validNavIC(k), zsum = zsum + navic(k,:)'/2.5^2; w = w+1/2.5^2; end
    if w>0, fused(k,:) = (zsum/w)'; end
    if isempty(x)
        if w==0, continue; end
        x = [fused(k,:)';0;0]; P = diag([1/w,1/w,100,100]);
    else
        dt = tel.time_s(k)-tLast; F = [eye(2),dt*eye(2);zeros(2),eye(2)];
        G = [eye(2)*dt^2/2;eye(2)*dt];
        x = F*x; P = F*P*F' + 2*(G*G');
        if w>0
            H = [eye(2),zeros(2)]; R = eye(2)/w; K = (P*H')/(H*P*H'+R);
            x = x+K*(fused(k,:)'-H*x); A = eye(4)-K*H; P = A*P*A'+K*R*K';
        end
    end
    kf(k,:) = x(1:2)'; tLast = tel.time_s(k);
end
names = {'GPS','NavIC','Fused','Kalman'}; series = {gps,navic,fused,kf};
figure('Color',[.95 .97 .98],'Name','SentinelCam | Synthetic medical delivery');
tiledlayout(2,1); nexttile; hold on; grid on; view(3)
plot3(truth.truth_e,truth.truth_n,truth.truth_u,'--','Color',[.36 .43 .48]);
p = animatedline('Color',[0 .45 .42],'LineWidth',2);
xlabel('East (m)'); ylabel('North (m)'); zlabel('Up (m)'); title('Synthetic medical delivery · ENU');
for k=1:height(tel)
    if all(isfinite(kf(k,:))), addpoints(p,kf(k,1),kf(k,2),tel.altitude_m(k)); end
    drawnow limitrate; pause(.02)
end
nexttile; hold on; grid on;
for j=1:numel(names)
    d = sqrt(sum((series{j}-ref).^2,2)); valid = isfinite(d);
    plot(tel.time_s,d,'DisplayName',names{j});
    fprintf('%-8s valid=%d  horizontal RMSE=%.4f m\n',names{j},sum(valid),sqrt(mean(d(valid).^2)));
end
xlabel('Replay time (s)'); ylabel('Horizontal position error (m)'); legend('Location','best');
title('At received telemetry times · gaps have no error measurement');
