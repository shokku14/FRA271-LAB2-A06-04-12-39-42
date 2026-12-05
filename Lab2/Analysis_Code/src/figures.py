from common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib import font_manager as fm
from scipy import signal
from PIL import Image
B,E,O=paths(); read=lambda name:pd.read_csv(O/'tables'/f'{name}.csv')
try:
    fm.findfont('TH Sarabun New',fallback_to_default=False)
    family='TH Sarabun New'
except ValueError:
    family='DejaVu Sans'
plt.rcParams.update({'font.family':family,'font.size':15 if family=='TH Sarabun New' else 10,
 'axes.labelcolor':'#202e3b','text.color':'#202e3b','axes.edgecolor':'#56616d','axes.grid':True,
 'grid.color':'#e1e6e9','grid.linewidth':.65,'axes.axisbelow':True,'axes.spines.top':False,'axes.spines.right':False,
 'legend.frameon':False,'legend.fontsize':'small','axes.titlesize':'medium','lines.linewidth':1.7,'axes.titleweight':'bold'})
C=['#176784','#ce6724','#287a65','#80538d','#a33c50','#8c7526'];marks=['o','s','^','D','v','P']
def fig(name,rows=1,cols=1,size=(7.1,3.05),**kw):
    f,axs=plt.subplots(rows,cols,figsize=size,layout='constrained',**kw)
    return f,axs
def savefig(f,name):
    f.savefig(O/'figures'/f'{name}.png',dpi=230,facecolor='white');plt.close(f)
def titles(ax,t,x,y):
    ax.set(title=t,xlabel=x,ylabel=y)
def bandpoints(ax,df,x,y,col,label,mark='o',line='-'):
    a=df.groupby(x)[y].agg(['mean','std']);ax.errorbar(a.index,a['mean'],yerr=a['std'],color=col,fmt=mark+line,ms=4,capsize=2.7,lw=1.6,label=label)
tq=read('torque');fits=read('torque_fits')
f,(a,b)=fig('torque',1,2,size=(7.1,2.9),gridspec_kw={'width_ratios':[1.2,1]})
for j,(hz,g) in enumerate(tq.groupby('f')):
    row=fits.query('trial==0 and f==@hz').iloc[0];x=np.array([g.A.min(),g.A.max()])
    a.scatter(g.A,g.tau,s=8,c=C[j],alpha=.52);a.plot(x,row.K*x+row.intercept,c=C[j],label=f'{hz:,} Hz')
    ks=fits.query('trial>0 and f==@hz').K;b.scatter(np.full(len(ks),j),ks,c=C[j],s=19);b.errorbar(j+.11,ks.mean(),yerr=ks.std(),fmt='_',capsize=3,color='#25384a')
titles(a,'Torque measured at the arm','Winding current (A)','Torque (N m)');a.legend(ncol=2,fontsize=11)
titles(b,'Repeatability of the fitted slope','PWM frequency (Hz)','Torque slope (N m/A)');b.set_xticks(range(5),['10','100','2k','10k','20k']);savefig(f,'dc_torque')
sw=read('sweep');ind=read('independent_duty')
f,axes=fig('map',1,2,size=(7.1,3.48))
for ax,key,unit,ttl in zip(axes,['RPM','A'],['RPM','A'],['No-load speed','Winding current']):
    mat=sw.groupby(['f','duty'])[key].mean().unstack().sort_index();im=ax.imshow(mat,aspect='auto',origin='lower',cmap='viridis' if key=='RPM' else 'cividis');ax.grid(False)
    ax.set_xticks(range(0,11,2),[str(i) for i in range(0,101,20)]);ax.set_yticks(range(len(mat)),[str(i) for i in mat.index])
    titles(ax,ttl,'Duty (%)','PWM frequency (Hz)');f.colorbar(im,ax=ax,shrink=.89,pad=.025,label=unit)
savefig(f,'dc_map')
f,axes=fig('duty',1,2)
for ax,key,y in zip(axes,['RPM','A'],['Reported speed (RPM)','Winding current (A)']):
    bandpoints(ax,sw[sw.f==2000],'duty',key,C[0],'Automatic sweep');bandpoints(ax,ind,'duty',key,C[1],'Independent runs','s','--');titles(ax,'2 kHz','Duty (%)',y);ax.legend(fontsize=11)
savefig(f,'dc_duty')
curve=read('characteristic');q=curve.query('f==2000 and duty==100')
f,axes=fig('char',2,2,size=(7.1,4.4))
for ax,key,y in zip(axes.flat,['rpm','A','power_W','eta_pct'],['Speed (RPM)','Current (A)','Shaft power (W)','Efficiency (%)']):
    ax.plot(q.tau,q[key],c=C[0]);ax.set(xlabel='Load torque (N m)',ylabel=y)
    if key in ['power_W','eta_pct']:
        r=q.loc[q[key].idxmax()];ax.scatter(r.tau,r[key],s=25,c=C[1],zorder=4);ax.annotate(f'{r[key]:.1f}',(r.tau,r[key]),xytext=(9,-12),textcoords='offset points')
    else:ax.scatter(q.tau.iloc[[0,-1]],q[key].iloc[[0,-1]],c=C[0],s=18)
savefig(f,'dc_characteristic')
f,(a,b)=fig('eff',1,2,size=(7.1,3.0));m=read('efficiency_model')
for j,d in enumerate([20,40,60,80,100]):
    q=curve.query('f==2000 and duty==@d');a.plot(q.tau,q.rpm,c=C[j],label=f'{12*d/100:g} V')
a.legend(ncol=2,fontsize=11);titles(a,'Model at 2 kHz','Load torque (N m)','Speed (RPM)')
for j,(hz,q) in enumerate(m.groupby('f')):
    b.plot(q.duty,q.model_eta,c=C[j],marker=marks[j],ms=3,label=f'{hz:,} Hz')
b.legend(ncol=2,fontsize=10);titles(b,'Peak of each modeled load curve','Duty (%)','Modeled efficiency (%)');savefig(f,'dc_voltage_eta')
br=read('bridge');f,axs=fig('bridge',2,2,size=(7.1,4.3))
for row,(key,unit) in enumerate([('RPM','Reported speed (RPM)'),('A','Winding current (A)')]):
    for col,(keyx,xl) in enumerate([('duty','Same duty (%)'),('V','Same ideal average voltage (V)')]):
        ax=axs[row,col]
        for j,(mode,df) in enumerate([('SM',br[br['mode']=='SM']),('LAP',br[br['mode']=='LAP'])]):
            if col:df=df[df.V>=0]
            bandpoints(ax,df,keyx,key,C[j],['SM measured reference','LAP simulation'][j],marks[j],['-','--'][j])
        ax.set(xlabel=xl,ylabel=unit)
axs[0,0].legend(fontsize=11);savefig(f,'dc_bridge')
spec=read('fft_spectra');pk=read('fft_peaks');f,(a,b)=fig('fft',1,2,size=(7.1,3.65),gridspec_kw={'width_ratios':[1.55,1]})
mat=spec.pivot(index='f',columns='Hz',values='mean').sort_index(); zz=np.log10(np.maximum(mat.values[:,1:],.01)); im=a.imshow(zz,origin='lower',extent=(.125,500.125,-.5,10.5),aspect='auto',vmin=-1.5,vmax=2,cmap='viridis');a.grid(False);a.set_yticks(range(11),[str(v) for v in mat.index]);a.set(xlabel='Baseband frequency (Hz)',ylabel='PWM frequency (Hz)',title='Mean amplitude, three FFTs');cb=f.colorbar(im,ax=a,pad=.02,ticks=[-1,0,1,2]);cb.ax.set_yticklabels(['0.1','1','10','100']);cb.set_label('RPM')
for j,(hz,g) in enumerate(pk.groupby('f')):
    b.scatter(np.full(len(g),j)+np.linspace(-.13,.13,len(g)),g.peak_Hz,s=15,c=C[0])
b.set_yscale('log');b.set_xticks(range(11),['10','50','100','200','500','1k','2k','5k','10k','15k','20k'],rotation=60);titles(b,'Dominant in-band component','PWM frequency (Hz)','FFT peak (Hz)');savefig(f,'dc_fft')
ff=read('filter_example');f,ax=fig('filter',1,3,size=(7.1,2.75),gridspec_kw={'width_ratios':[1.38,1,1]})
q=ff.query('76 <= t_s < 76.4');ax[0].plot(q.t_s,q.raw_RPM,c='#a1aebb',lw=.7,label='Raw');ax[0].plot(q.t_s,q.filtered_RPM,c=C[0],label='Filtered');ax[0].legend(fontsize=10);titles(ax[0],'Recorded speed','Time (s)','Speed (RPM)')
b,a=signal.butter(2,10,fs=1000);hz=np.geomspace(.4,450,800);_,h=signal.freqz(b,a,worN=hz,fs=1000)
for axis,y,unit in [(ax[1],20*np.log10(abs(h)),'Gain (dB)'),(ax[2],np.unwrap(np.angle(h))*180/np.pi,'Phase (deg)')]:
    axis.semilogx(hz,y,c=C[0]);axis.axvline(10,ls='--',c=C[1]);axis.set(xlabel='Frequency (Hz)',ylabel=unit)
savefig(f,'dc_filter')
sa=read('step_A');f,(a,b)=fig('stepa',1,2,size=(7.1,3.0))
for j,(mu,g) in enumerate(sa.groupby('mu')):
    q=g.groupby('target').mean(numeric_only=True)
    a.plot(q.Hz,q.rpm,c=C[j],marker=marks[j],ms=4,label='Full' if mu==1 else f'1/{mu}')
    b.errorbar(q.index+j*.24-.6,q.err,yerr=g.groupby('target').err.std(),color=C[j],marker=marks[j],lw=.8,capsize=2,ms=4)
a.set_xscale('log');titles(a,'Six drive modes','STEP frequency (Hz)','Mean speed (RPM)');a.legend(ncol=3,fontsize=11)
b.axhline(0,color='#666666',ls='--',lw=1);titles(b,'Signed error, mean ± SD','Command (RPM)','Measured − command (RPM)');savefig(f,'step_tracking')
f,(a,b)=fig('rip',1,2,size=(7.1,3.05))
for j,(mu,g) in enumerate(sa.groupby('mu')):
    bandpoints(a,g,'target','ripple',C[j],'Full' if mu==1 else f'1/{mu}',marks[j])
a.legend(ncol=3,fontsize=10);titles(a,'Within-window variation','Command (RPM)','Within-run SD (RPM)')
at=read('step_A_traces')
for j,mu in enumerate([1,16]):
    q=at[(at.mu==mu)&(at.t_s<.12)];b.step(q.t_s,q.rpm,where='post',c=C[[0,4][j]],lw=.85,label=['Full','1/16'][j])
b.axhline(60,c='#777',ls='--',lw=.7);titles(b,'60 RPM, trial 1','Time from excerpt start (s)','Raw speed (RPM)');b.legend(fontsize=11);savefig(f,'step_ripple')
tr=read('step_B_traces');ev=read('step_B');order=['Slow','Medium','Fast'];mus=[1,4,16]
for prof in order:
    f,axes=fig(prof,3,1,size=(7.1,4.35),sharex=True)
    for mu,ax in zip(mus,axes):
        g=tr[(tr.profile==prof)&(tr.mu==mu)]
        for j,(fn,ss) in enumerate(g.groupby('file')):
            ax.plot(ss.time,ss.actual,lw=.85,c=C[j],alpha=.8,label=f'T{j+1}'); rr=ev[ev.file==fn].iloc[0]
            if rr.stage!='No event':ax.scatter(rr.time,rr.actual,s=15,c='#9d2944',zorder=5)
        ax.plot(ss.time,ss.cmd,c='#25384a',ls='--',lw=1.05,label='Command')
        ax.set_ylabel(('Full' if mu==1 else f'1/{mu}')+'\nRPM')
    axes[0].legend(ncol=6,fontsize=10,loc='upper left');axes[-1].set_xlabel('Time (s)');savefig(f,'step_'+prof.lower())
f,(a,b)=fig('event',1,2,size=(7.1,3.1),gridspec_kw={'width_ratios':[1.55,1]})
for j,mu in enumerate(mus):
    for k,prof in enumerate(order):
        g=ev[(ev.mu==mu)&(ev.profile==prof)];ra=g[g.stage=='Ramp'];ho=g[g.stage=='Hold'];x=k+(j-1)*.22
        a.scatter(x+np.linspace(-.055,.055,len(ra)),ra.cmd,c=C[j],marker=marks[j],s=16,label=('Full' if mu==1 else f'1/{mu}') if k==0 else None)
        a.errorbar(x,ra.cmd.mean(),yerr=ra.cmd.std(),fmt='_',c=C[j],capsize=4,lw=1.4)
        if len(ho):a.scatter(x+np.linspace(-.04,.04,len(ho)),ho.cmd,facecolors='white',edgecolors=C[j],s=27,marker='D')
    g=ev[(ev.mu==mu)&(ev.stage=='Hold')];b.scatter(g.hold_time,np.full(len(g),j),s=33,color=C[j],marker=marks[j])
a.set_xticks([0,1,2],order);titles(a,'Ramp events and hold events (open)','Acceleration profile','Command at detection (RPM)');a.legend(ncol=3,fontsize=11)
b.set_yticks([1,2],['1/4','1/16']);b.set_ylim(.7,2.3);b.set_xlim(0,1.6);titles(b,'Four hold events at 2,400 RPM','Time after ramp (s)','Drive mode');savefig(f,'step_events')
bs=read('bldc_speed');ph=read('bldc_phase');cur=read('scope_cursors')
f,(a,b)=fig('speed',1,2,size=(7.1,3.05))
a.plot(bs.target,bs.target*7/60,'--',c='#69757e',label='Target × 7/60')
for typ,c,mark in [('cursor',C[0],'o'),('image',C[1],'s')]:
    g=bs[bs.kind==typ];a.scatter(g.target,g.electrical_Hz,c=c,marker=mark,label=typ.capitalize(),s=38)
    b.scatter(g.target,g.rpm_target_err_pct,c=c,marker=mark,label='Waveform · '+typ,s=28)
b.scatter(bs.target,bs.mech_target_err_pct,marker='^',c=C[2],label='Pilot mechanical',s=38);b.axhline(0,ls='--',c='#64717a',lw=1)
titles(a,'Electrical cycle','Target (RPM)','Electrical frequency (Hz)');a.legend(fontsize=11);titles(b,'Deviation from target','Target (RPM)','Signed error (%)');b.legend(fontsize=10);savefig(f,'bl_speed')
f,(a,b)=fig('phase',1,2,size=(7.1,2.95))
for j,(pair,g) in enumerate(ph.groupby('pair')):
    a.plot(g.target,g.err_120,c=C[j],marker=marks[j],label='CH '+str(pair)[0]+'–'+str(pair)[1])
for j,(ch,g) in enumerate(cur[cur.kind=='DELy'].groupby('channel')):
    b.plot(g.target,g.delta,c=C[j],marker=marks[j],label=f'CH{ch}',ms=5 if j<2 else 3,ls=['-','--',':'][j])
a.axhline(0,ls='--',c='#666',lw=1);titles(a,'Shortest separation','Target (RPM)','Deviation from 120° (deg)');titles(b,'Cursor amplitude','Target (RPM)','Terminal voltage span (V)');a.legend(ncol=1,fontsize=10);b.legend(ncol=3,fontsize=10);savefig(f,'bl_phase')
q=cur[cur.kind.isin(['RISE','FALL'])];f,a=fig('edges',size=(7.1,2.4))
for j,((target,kind),g) in enumerate(q.groupby(['target','kind'])):
    a.plot(g.channel,g.delta,marker=marks[j],c=C[j],label=f'{target} RPM · {kind.lower()}',ls=['-','--','-','--'][j])
a.set_xticks([1,2,3],['CH1','CH2','CH3']);titles(a,'Cursor widths of the voltage envelope','Oscilloscope channel','Interval (ms)');a.legend(ncol=2,fontsize=11);savefig(f,'bl_edges')
# Annotate the group's unmodified time-domain pixels. The originals remain in the input archive.
f,axes=fig('real',2,1,size=(7.1,4.25),gridspec_kw={'height_ratios':[1,1.65]})
p=B/'BLDC/Pilot_2500RPM/RISE2500_1.png';im=Image.open(p).convert('RGB')
ax=axes[0];ax.imshow(im);ax.set_xlim(280,515);ax.set_ylim(139,47);ax.axis('off')
for x,txt in [(355,'1  Rise'),(397,'2  High'),(445,'3  Fall')]:
    ax.annotate(txt,(x,95 if x!=397 else 84),(x,57),ha='center',color='white',fontsize=12,arrowprops=dict(arrowstyle='-|>',lw=.8,color='white'))
ax.set_title('A   CH1 envelope, 2,500 RPM (1 ms/div)')
p=B/'BLDC/Pilot_3500RPM/PH3500_12.png';ax=axes[1];ax.imshow(Image.open(p));ax.set_xlim(110,420);ax.set_ylim(458,60);ax.set_aspect('auto');ax.axis('off')
for x,y,txt in [(136,110,'CH1'),(178,274,'CH2'),(218,438,'CH3')]:
    ax.annotate(txt,(x,y),(x+38,y-24),color='white',fontsize=13,arrowprops=dict(arrowstyle='->',color='white',lw=1.0))
ax.set_title('B   Repeated rising edges, 3,500 RPM (1 ms/div)');savefig(f,'bl_wave')
f,a=fig('zc',size=(7.1,2.1));theta=np.array([0,60,120,180,240,300,360]);e=np.array([0,1,1,1,0,-1,-1])
# Ideal single-phase BEMF with transitions over 60 degrees; choose the sector origin at a transition boundary.
theta=np.array([0,60,180,240,360]);e=np.array([-1,1,1,-1,-1]);a.plot(theta,e,c=C[0],lw=2)
for start in [0,180]:a.axvspan(start,start+60,color='#dbece8');a.axvline(start+30,c=C[1],ls='--',lw=1);a.scatter(start+30,0,c=C[1],s=25)
for x,txt in [(30,'Floating'),(120,'Positive drive'),(210,'Floating'),(300,'Negative drive')]:a.text(x,1.35,txt,ha='center',fontsize=12)
a.set(xlim=(0,360),ylim=(-1.2,1.7),xticks=range(0,361,60),yticks=[-1,0,1],xlabel='Electrical angle (deg)',ylabel='Ideal phase EMF (p.u.)');savefig(f,'bl_zc')
# Flow of a theoretical field-oriented controller; the separate six-step configuration was actually run.
from matplotlib.patches import FancyBboxPatch
f,a=fig('foc',size=(7.1,2.08));a.set_xlim(0,10);a.set_ylim(0,3);a.axis('off')
def box(x,y,w,h,s,color):
    a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.045',fc=color,ec='#557584',lw=.9));a.text(x+w/2,y+h/2,s,ha='center',va='center',fontsize=12)
def arrow(x1,y1,x2,y2):
    a.annotate('',(x2,y2),(x1,y1),arrowprops=dict(arrowstyle='->',color='#365466',lw=1.1))
box(.1,1.9,2,.64,'Speed PI (iq*)','#e4edef');box(2.65,1.9,1.85,.64,'id / iq control','#e4edef');box(5.05,1.9,2.1,.64,'Inverse Park + PWM','#e4edef');box(7.75,1.9,2.05,.64,'Inverter + motor','#e4edef')
for x1,x2 in [(2.12,2.63),(4.52,5.03),(7.18,7.73)]:arrow(x1,2.22,x2,2.22)
box(5.1,.28,2,.6,'Clarke + Park','#f1ece7');box(7.75,.28,2.05,.6,'Phase currents','#f1ece7');arrow(8.77,1.87,8.77,.94);arrow(7.7,.60,7.15,.60);a.plot([5.1,3.59],[.6,.6],color='#365466',lw=1);arrow(3.59,.6,3.59,1.86)
a.text(.23,.63,'Rotor angle sets the d–q axes',ha='left',va='center',fontsize=12);savefig(f,'bl_foc')
f,axes=fig('pulse',2,1,size=(7.1,3.45),sharex=True);g=tr[(tr['file']=='Fast_14step_trial4.mat')]
rr=ev[ev.file=='Fast_14step_trial4.mat'].iloc[0]
axes[0].plot(g.time,g.cmd,'--',color='#545f69',label='Command');axes[0].plot(g.time,g.actual,color=C[0],label='Encoder, 100 ms mean');axes[0].legend(fontsize=11);axes[0].set_ylabel('Speed (RPM)')
axes[1].step(g.time,g.step_Hz/1000,where='post',color=C[2]);axes[1].set(xlabel='Time (s)',ylabel='STEP echo (kHz)',xlim=(4.6,9.2))
for ax in axes:ax.axvline(7,c='#888',ls=':');ax.axvline(rr.time,c=C[1],ls='--')
savefig(f,'step_pulses')
p=B/'BLDC/Pilot_2500RPM/RISE2500_1.png'
f,a=fig('floating',size=(7.1,2.12));a.imshow(Image.open(p));a.set_xlim(292,477);a.set_ylim(143,42);a.set_aspect('auto');a.axis('off')
a.axvspan(341,371,facecolor='none',edgecolor='#70ebc8',hatch='///',alpha=.45)
a.annotate('Candidate floating sector',(355,93),(315,59),color='white',fontsize=13,arrowprops=dict(arrowstyle='->',color='white'))
a.annotate('Driven plateau',(397,84),(405,56),color='white',fontsize=13,arrowprops=dict(arrowstyle='->',color='white'))
savefig(f,'bl_float_crop')
# Original Motor Pilot screenshots. Each crop preserves the Mechanical Speed and Speed Reference fields.
f,axes=fig('pilot',3,3,size=(7.1,4.85),gridspec_kw={'width_ratios':[.7,1.55,1.5]})
for line,(prefix,target) in enumerate([('c338',3500),('f3fb',4500),('e734',5500)]):
    p=next(E.glob(prefix+'*.webp'));im=Image.open(p);w,h=im.size
    regions=[(.008,.154,.081,.191),(.108,.391,.245,.495),(.35,.363,.463,.390)]
    for j,box in enumerate(regions):
        x1,y1,x2,y2=box
        ax=axes[line,j];ax.imshow(im.crop((int(w*x1),int(h*y1),int(w*x2),int(h*y2))));ax.axis('off')
        if j==0:ax.set_title(f'{target:,} RPM',fontsize=14)
savefig(f,'bl_pilot')
