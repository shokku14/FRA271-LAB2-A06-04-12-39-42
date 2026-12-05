from common import *
from scipy import signal
from scipy.stats import linregress
import json
from zipfile import ZipFile
from xml.etree import ElementTree as ET

B,E,O = paths()
inventory = [dict(path=str(p.relative_to(B)), bytes=p.stat().st_size, sha256=sha(p)) for p in sorted(B.rglob('*')) if p.is_file()]
save(inventory,O,'file_inventory')
offset=[]
for p in sorted((B/'zero_offset').glob('zero_offset_trial*.mat')):
    s,t=read_mat(p); x=s['Current (PA1)']
    offset.append(dict(trial=num(p.name,r'trial(\d+)'), counts=x.mean(), SD_counts=x.std(ddof=1), V=x.mean()*3.3/4095, samples=len(x)))
zero=[]
for p in sorted((B/'current_zero_check').glob('current_zero_check*.mat')):
    with h5py.File(p) as h:
        candidates=[d[()].ravel() for d in h['#refs#'].values() if isinstance(d,h5py.Dataset) and d.shape==(1,10001)]
        assert len(candidates)==1
        x=candidates[0]
    zero.append(dict(trial=num(p.name,r'check(\d+)'),A=x.mean(), SD_A=x.std(ddof=1),samples=len(x)))
save(offset,O,'offset');save(zero,O,'zero')
ins=[]
for p in sorted((B/'Motor_Current_Measurement').glob('Duty*/*.mat')):
    s,t,w,i,d=motor(p);level=num(p.name,r'Duty(\d+)');m=(t>=5)&(t<=10)
    assert np.all(d[m]==level)
    ins.append(dict(file=p.name,trial=num(p.name,r'Trial(\d+)'),duty=level,A=i[m].mean(),RPM=w[m].mean()))
save(ins,O,'independent_duty')
sweep=[]; fft=[]; spectral=[]; filters=[]; qc=[]; example=[]
for p in sorted((B/'PWM_Frequency_Sweep').glob('*Hz/*.mat')):
    s,t,w,i,d=motor(p);f=num(p.name,r'F(\d+)');trial=num(p.name,r'trial(\d+)')
    assert len(t)==120001 and np.allclose(np.diff(t),.001)
    qc.append(dict(file=p.name, samples=len(t),dt_s=np.median(np.diff(t)),initial_A=i[0],min_A=i.min(),return_duty=d[-1]))
    for lev in range(0,101,10):
        r=plateau(d,lev,initial=lev==0)
        sel=r[-min(len(r)//2,3000):]
        sweep.append(dict(f=f,trial=trial,duty=lev,from_s=t[sel[0]],to_s=t[sel[-1]],RPM=w[sel].mean(),A=i[sel].mean(),rpm_SD=w[sel].std(ddof=1)))
    ix=plateau(d,70)[-4000:]; raw=w[ix];win=np.hanning(len(ix));hz=np.fft.rfftfreq(len(ix),.001)
    amp=2*np.abs(np.fft.rfft((raw-raw.mean())*win))/win.sum()
    amp[[0,-1]]/=2; peak=1+np.argmax(amp[1:])
    fft.append(dict(f=f,trial=trial,peak_Hz=hz[peak],amplitude_RPM=amp[peak],raw_SD=raw.std(ddof=1)))
    for fx,val in zip(hz,amp):
        spectral.append((f,trial,fx,val))
    for fc in (5,10,20):
        b,a=signal.butter(2,fc,fs=1000);yf=signal.lfilter(b,a,w)
        ids=ix; sd=yf[ids].std(ddof=1); fr,h=signal.freqz(b,a,worN=np.array([2.,fc,50.]),fs=1000)
        filters.append(dict(f=f,trial=trial,cutoff_Hz=fc,raw_SD=raw.std(ddof=1),filtered_SD=sd,reduction_pct=100*(1-sd/raw.std(ddof=1)),gain_2Hz_dB=20*np.log10(abs(h[0])),phase_2Hz_deg=np.angle(h[0],deg=True),gain_fc_dB=20*np.log10(abs(h[1])),gain_50Hz_dB=20*np.log10(abs(h[2]))))
        if f==2000 and trial==1 and fc==10:
            mask=(t>=75)&(t<79); trace=pd.DataFrame(dict(t_s=t[mask],raw_RPM=w[mask],filtered_RPM=yf[mask]))
            save(trace,O,'filter_example')
save(qc,O,'sweep_QC');sweep=save(sweep,O,'sweep');save(fft,O,'fft_peaks');save(filters,O,'filter_cutoffs')
sp=pd.DataFrame(spectral,columns=['f','trial','Hz','RPM']).groupby(['f','Hz']).RPM.agg(['mean','std']).reset_index();save(sp,O,'fft_spectra')
r0=pd.read_csv(B/'PWM_Frequency_Sweep/Phase3_AllTrials_Summary.csv')
comp=sweep.merge(r0,left_on=['f','trial','duty'],right_on=['Frequency_Hz','Trial','Duty_pct']);comp['rpm_delta']=comp.RPM-comp.Speed_rpm;comp['A_delta']=comp.A-comp.Current_A
save(comp[['f','trial','duty','rpm_delta','A_delta']],O,'sweep_vs_previous')
torq=[]
for p in sorted((B/'Torque Calibration').glob('*Hz/*.mat')):
    s,t,w,i,d=motor(p);_,clocks=read_mat(p);ts=clocks['Scale_g:1'];g=s['Scale_g:1']
    f=num(p.name,r'F(\d+)'); trial=num(p.name,r'trial(\d+)')
    for level in range(0,101,10):
        ix=plateau(d,level,initial=level==0);k=np.searchsorted(ts,t[ix[-1]],side='right')-1
        assert k>=0
        m=g[k]
        if level==0: base=m
        sel=ix[-min(len(ix)//2,3000):]
        torq.append(dict(f=f,trial=trial,duty=level,file=p.name,start_s=t[ix[0]],end_s=t[ix[-1]],scale_t=ts[k],entry_in_plateau=ts[k]>=t[ix[0]],g=m,tare_g=base,tau=(m-base)*9.80665*.12/1000,A=i[sel].mean(),RPM=w[sel].mean()))
tq=save(torq,O,'torque');fits=[]
for f,g in tq.groupby('f'):
    for tr,group in [(0,g),*list(g.groupby('trial'))]:
        z=linregress(group.A,group.tau)
        fits.append(dict(f=f,trial=tr,n=len(group),K=z.slope,intercept=z.intercept,R2=z.rvalue**2))
save(fits,O,'torque_fits')
ends=tq.groupby(['f','duty']).agg(tau_st=('tau','mean'),sd_tau=('tau','std'),i_st=('A','mean'),stall_rpm=('RPM','mean')).join(sweep.groupby(['f','duty']).agg(rpm_nl=('RPM','mean'),i_nl=('A','mean'))).reset_index()
save(ends,O,'endpoints')
models=[];curves=[]
for row in ends.itertuples():
    if row.duty==0 or min(row.tau_st,row.i_nl,row.i_st)<=0:continue
    q=np.linspace(0,1,1001); volts=12*row.duty/100; torque=q*row.tau_st;rpm=(1-q)*row.rpm_nl
    current=(1-q)*row.i_nl+q*row.i_st;power=torque*rpm*np.pi/30;eta=100*power/(volts*current)
    u=np.sqrt(row.i_nl)/(np.sqrt(row.i_nl)+np.sqrt(row.i_st))
    load=u*row.tau_st; actualrpm=(1-u)*row.rpm_nl;iopt=(1-u)*row.i_nl+u*row.i_st
    optp=load*actualrpm*np.pi/30
    models.append(dict(f=row.f,duty=row.duty,volts=volts,model_eta=100*optp/(volts*iopt),load=load,rpm=actualrpm,current=iopt,power=optp,pmax=power.max()))
    for a,b,c,d,e in zip(torque[::10],rpm[::10],current[::10],power[::10],eta[::10]):
        curves.append(dict(f=row.f,duty=row.duty,tau=a,rpm=b,A=c,power_W=d,eta_pct=e))
save(models,O,'efficiency_model');save(curves,O,'characteristic')
# Leave one interior calibration frequency out, with known duty and no-load measurements.
# Tests interpolation of endpoints only. It cannot validate shaft scale, electrical input or true efficiency.
hold=[]
for r in ends.query('duty>0').itertuples():
    grp=ends[(ends.duty==r.duty)&(ends.f!=r.f)].sort_values('f')
    if r.f<=grp.f.min() or r.f>=grp.f.max():continue
    y=np.interp(np.log10(r.f),np.log10(grp.f),grp.tau_st);ip=np.interp(np.log10(r.f),np.log10(grp.f),grp.i_st)
    hold.append(dict(f=r.f,duty=r.duty,tau_actual=r.tau_st,tau_pred=y,tau_abs_error=abs(y-r.tau_st),i_actual=r.i_st,i_pred=ip,i_abs_error=abs(ip-r.i_st)))
save(hold,O,'endpoint_holdout')
br=[]; prov=[]
for p in sorted((B/'SM_LAP').glob('*.mat')):
    mode=p.name.split('_')[0];trial=num(p.name,r'Trial(\d+)');source=B/f'PWM_Frequency_Sweep/2000Hz/F2000_Trial{trial}.mat'
    with h5py.File(p) as h:note=string(h['simulation_notes']) if 'simulation_notes' in h else ''
    prov.append(dict(file=p.name,source=source.name,identical=sha(p)==sha(source),note=note))
    s,t,w,i,d=motor(p)
    for lev in range(0,101,10):
        sel=plateau(d,lev,initial=lev==0)[-3000:]
        br.append(dict(mode=mode,source='simulation' if mode=='LAP' else 'measured reference',trial=trial,duty=lev,V=12*(lev/100 if mode=='SM' else 2*lev/100-1),RPM=w[sel].mean(),A=i[sel].mean()))
save(br,O,'bridge');save(prov,O,'bridge_provenance')
