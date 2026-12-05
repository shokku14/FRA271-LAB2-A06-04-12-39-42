"""Read group scope cursor transcription and independently digitize visible cycles."""
from common import *
from PIL import Image
B,E,O=paths()
# Ordered 1,2,3 for channels; or 12,13,23 for PH. X in ms, Y in V.
values={
1500:{'DELy':[(0,14.8),(0,15.2),(0,13.2)],'FALL':[(-2.88,-2),(-.88,0),(1.08,1.96)],'PH':[(-7.52,-5.52),(-7.52,-3.68),(-5.60,-3.64)],'RISE':[(-3.40,-2.28),(-4.04,-2.92),(-2.04,-.88)],'T':[(-3.88,2.16),(-1.88,4.16),(.08,6.16)]},
2500:{'DELy':[(0,14.8),(0,14.8),(0,13.6)],'FALL':[(.94,1.48),(2.12,2.64),(3.26,3.80)],'PH':[(-7.04,-5.84),(-7.04,-4.72),(-5.92,-4.72)],'RISE':[(-.84,-.24),(.30,.92),(1.46,2.12)],'T':[(-3.12,.36),(-1.94,1.54),(-.80,2.68)]},
3500:{'DELy':[(0,13.6),(0,14.8),(14.8,0)],'PH':[(-4.14,-3.28),(-4.14,-2.50),(-3.30,-2.50)]},
4500:{'DELy':[(13.6,0),(14.8,0),(14.8,0)],'PH':[(-3.22,-2.58),(-3.24,-1.92),(-2.60,-1.92)]},
5500:{'DELy':[(13.6,0),(14.8,0),(14.8,0)],'PH':[(-.510,-1.050),(.010,-1.050),(.010,-.510)]}}
cursor=[];pixels=[];summ=[];phase=[];pilot={1500:(None,None,1499),2500:(None,None,2497),3500:(3498,3498,None),4500:(4500,4428,None),5500:(5496,5580,None)}
for target,d in values.items():
    folder=B/f'BLDC/Pilot_{target}RPM';lookup={p.stem.replace('_',''):p for p in folder.glob('*.png')}
    for what,pairs in d.items():
        for j,(a,b) in enumerate(pairs):
            ch=['12','13','23'][j] if what=='PH' else str(j+1)
            p=lookup[f'{what}{target}{ch}']
            cursor.append(dict(target=target,file=p.name,kind=what,channel=ch,X1_or_Y1=a,X2_or_Y2=b,delta=abs(b-a),unit='V' if what=='DELy' else 'ms',ms_per_div=2 if target==1500 or (target==2500 and what in ['DELy','PH']) else (.5 if target==5500 else 1),sha256=sha(p)))
    # Fixed window avoids channel labels and the cursor readout. A green/blue threshold finds CH2.
    p=lookup[f'DELy{target}1'];img=np.array(Image.open(p).convert('RGB'),dtype=int)
    mask=(img[:,:,1]>80)&(img[:,:,2]>80)&(img[:,:,0]<50)
    crop=mask[220:293,45:730]
    top=np.where(crop.any(axis=0),crop.argmax(axis=0)+220,292)
    level=ndimage.median_filter(top,5)<np.percentile(top,[5,85]).mean()
    edges=np.flatnonzero(np.diff(level.astype(int))==1)+46
    divms={1500:2,2500:2,3500:1,4500:1,5500:.5}[target];ms_per_pixel=divms/50
    cycles=len(edges)-1; period_img=(edges[-1]-edges[0])*ms_per_pixel/cycles
    bound=2*ms_per_pixel/cycles
    for j,x in enumerate(edges):pixels.append(dict(target=target,file=p.name,edge=j,x_pixel=x,ms_per_div=divms,px_per_div=50))
    period=np.mean([abs(b-a) for a,b in d['T']]) if 'T' in d else period_img
    direct='T' in d
    ref,mech,note=pilot[target];n=60000/(7*period)
    summ.append(dict(target=target,reference=ref,mechanical=mech,handwritten_field_unknown=note,period_ms=period,kind='cursor' if direct else 'image',image_period_ms=period_img,image_cycles=cycles,image_bound_ms=bound,electrical_Hz=1000/period,rpm=n,rpm_target_err_pct=100*(n/target-1),rpm_mech_err_pct=100*(n/mech-1) if mech else None,mech_target_err_pct=100*(mech/target-1) if mech else None))
    for ch,(a,b) in zip(['12','13','23'],d['PH']):
        directed=360*abs(b-a)/period;short=min(directed,360-directed)
        phase.append(dict(target=target,pair=ch,delta_ms=abs(b-a),cursor_signed_ms=b-a,directed_deg=directed,closest_deg=short,err_120=short-120))
assert len(cursor)==48
save(cursor,O,'scope_cursors');save(pixels,O,'scope_image_edges');save(summ,O,'bldc_speed');save(phase,O,'bldc_phase')
