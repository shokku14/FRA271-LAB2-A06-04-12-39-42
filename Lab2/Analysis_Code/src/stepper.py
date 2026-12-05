from common import *

B,E,O=paths()
bits_to_mu={'000':1,'100':2,'010':4,'110':8,'001':16,'101':32,'011':32,'111':32}
def mode_bits(s):
    return ''.join(str(int(s[f'M{i}:1'][0])) for i in range(3))
def speed_data(p):
    s,t,w,_,_=motor(p);bits=mode_bits(s);mu=bits_to_mu[bits]
    step=s['Stepper Frequency (echo)'];cmd=60*step/(200*mu);en=s['Data Type Conversion5:1']
    assert np.allclose(np.diff(t),.001)
    return t,w,step,cmd,en,bits,mu
a=[];at=[]
for p in sorted((B/'DriveMode_Frequency').glob('*/*.mat')):
    t,w,f,cmd,en,bits,mu=speed_data(p)
    for level in [30,60,90]:
        ix=plateau(cmd,level); ix=ix[-min(3000,len(ix)//2):];assert (en[ix]==0).all()
        actual=w[ix].mean()
        a.append(dict(file=p.name,mu=mu,bits=bits,target=level,Hz=f[ix].mean(),rpm=actual,err=actual-level,abs_err=abs(actual-level),ripple=w[ix].std(ddof=1),t0=t[ix[0]],t1=t[ix[-1]]))
        if 'Trial1' in p.name and level==60:
            for k in ix[-500:]:
                at.append((mu,t[k]-t[ix[-500]],w[k]))
save(a,O,'step_A');save(pd.DataFrame(at,columns=['mu','t_s','rpm']),O,'step_A_traces')

def event(t,w,step,cmd,en,ramp,threshold,win=100):
    smooth=ndimage.uniform_filter1d(w,size=win,mode='nearest')
    valid=(t>=5)&(t<5+ramp+3)&(en==0)
    ix=np.flatnonzero(valid);peak=ix[np.argmax(smooth[ix])]
    fall=valid & (smooth < threshold*smooth[peak]) & (np.arange(len(t))>peak) & (cmd>30)
    hit=next((z[0] for z in chunks(fall) if len(z)>=50),None)
    result=dict(stage='No event',time=np.nan,cmd=np.nan,step_Hz=np.nan,actual=np.nan,peak=smooth[peak],last_stable=np.nan,stable_at=np.nan,hold_time=np.nan)
    if hit is not None:
        result.update(stage='Ramp' if t[hit]<5+ramp else 'Hold',time=t[hit],cmd=cmd[hit],step_Hz=step[hit],actual=smooth[hit],hold_time=max(0,t[hit]-(5+ramp)))
        prior=valid&(np.arange(len(t))<hit)&(np.abs(smooth-cmd)<=.10*cmd)
        stable=[z for z in chunks(prior) if len(z)>=100]
        if stable:
            z=stable[-1][-100:];result.update(last_stable=smooth[z].mean(),stable_at=t[z[-1]])
    return result,smooth
br=[];sens=[];tr=[];extra=[]
seen=set()
for folder,prof,ramp in [('test_limit','Slow',60),('Acceleration_LossStep','Medium',20),('Acceleration_LossStep','Fast',2),('extra','Slow',60)]:
    files=sorted(E.glob('test*.mat') if folder=='extra' else (B/folder).glob('*/*.mat'))
    for p in files:
        if folder=='Acceleration_LossStep' and not p.name.lower().startswith('med' if prof=='Medium' else 'fast'): continue
        h=sha(p)
        if h in seen:continue
        seen.add(h)
        t,w,step,cmd,en,bits,mu=speed_data(p)
        target=3000 if prof=='Slow' else 2400
        assert abs(cmd.max()-target)<1
        row=dict(profile=prof,mu=mu,bits=bits,file=p.name,source=folder,trial=num(p.name,r'tr(?:ai|ia)l(\d+)'),ramp_s=ramp,target=target)
        e,smooth=event(t,w,step,cmd,en,ramp,.8)
        (extra if folder=='extra' else br).append(dict(**row,**e))
        if folder=='extra':continue
        for thr in [.7,.8,.9]:
            for window in [50,100,150]:
                z,_=event(t,w,step,cmd,en,ramp,thr,window)
                sens.append(dict(**row,fraction=thr,window_ms=window,stage=z['stage'],cmd=z['cmd'],time=z['time']))
        for j in range(0,len(t),20):
            tr.append((prof,mu,p.name,t[j],cmd[j],smooth[j],step[j]))
save(br,O,'step_B');save(extra,O,'step_B_additional');save(sens,O,'step_B_sensitivity')
save(pd.DataFrame(tr,columns=['profile','mu','file','time','cmd','actual','step_Hz']),O,'step_B_traces')
