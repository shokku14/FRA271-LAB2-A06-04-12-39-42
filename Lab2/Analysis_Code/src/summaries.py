from common import *
B,E,O=paths()
r=lambda name:pd.read_csv(O/'tables'/f'{name}.csv')
s=r('sweep')
save(s.groupby(['f','duty']).agg(n=('RPM','size'),rpm_mean=('RPM','mean'),rpm_between_SD=('RPM','std'),A_mean=('A','mean'),A_between_SD=('A','std')).reset_index(),O,'sweep_summary')
a=r('step_A')
save(a.groupby(['mu','target']).agg(n=('rpm','size'),Hz=('Hz','mean'),rpm_mean=('rpm','mean'),between_SD=('rpm','std'),signed_error=('err','mean'),mean_absolute_error=('abs_err','mean'),within_SD_mean=('ripple','mean'),within_SD_between_SD=('ripple','std')).reset_index(),O,'step_A_summary')
b=r('step_B')
g=b.groupby(['profile','mu','stage']).agg(n=('file','size'),command_RPM=('cmd','mean'),command_SD=('cmd','std'),step_Hz=('step_Hz','mean'),step_SD=('step_Hz','std'),time_s=('time','mean'),peak_RPM=('peak','mean'),last_stable_RPM=('last_stable','mean'),at_detection_RPM=('actual','mean'),hold_elapsed_s=('hold_time','mean')).reset_index()
g['command_CV_pct']=100*g.command_SD/g.command_RPM;save(g,O,'step_B_summary')
k=r('torque_fits');g=k.query('trial>0').groupby('f').K.agg(['mean','std']).reset_index();g['CV_pct']=100*g['std']/g['mean'];save(g,O,'torque_repeatability')
# Match exact protocol windows in the independent 2 kHz acquisition against the group MATLAB summary.
ind=r('independent_duty').merge(pd.read_csv(B/'Motor_Current_Measurement/DutySweep_AllTrials.csv'),left_on=['duty','trial'],right_on=['Duty','Trial'])
ind['rpm_delta']=ind.RPM-ind.MeanSpeed_RPM;ind['A_delta']=ind.A-ind.MeanCurrent_A
save(ind[['duty','trial','rpm_delta','A_delta']],O,'independent_vs_matlab')
