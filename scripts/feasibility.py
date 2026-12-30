"""Feasibility check: is bike availability predictable, and does recent history help? Run from the project root."""
import pandas as pd,numpy as np,glob,json,time
from sklearn.ensemble import HistGradientBoostingClassifier as H
from sklearn.metrics import roc_auc_score,brier_score_loss
t0=time.time()
d=pd.concat([pd.read_parquet(f,columns=['nuid','name','bikes','free','extra','timestamp']) for f in sorted(glob.glob('data/raw/*.parquet'))])
d['renting']=d.extra.str.contains('"renting":1').astype('int8')
print('extra sample',d.extra.iloc[-1]); print('renting share by month\n',d.groupby(d.timestamp.dt.strftime('%Y%m')).renting.mean().round(3).to_dict())
d=d.drop(columns='extra').sort_values(['nuid','timestamp'],kind='stable')
same=(d.bikes==d.groupby('nuid').bikes.shift())&(d.free==d.groupby('nuid').free.shift())
print('rows with no count change by month',same.groupby(d.timestamp.dt.strftime('%Y%m')).mean().round(2).to_dict())
loc=d.timestamp.dt.tz_localize('UTC').dt.tz_convert('America/Chicago')
print('changes by hour if UTC->Chicago',loc[~same].dt.hour.value_counts(normalize=True).sort_index().round(3).to_dict())
sec=d.timestamp.drop_duplicates().sort_values()
print('stations never seen after 2026-11-01',(d.groupby('nuid').timestamp.max()<'2026-11-01').sum())
# 15 min grid, forward filled
g=pd.date_range('2025-03-20','2026-11-30 23:45',freq='15min')
allt=pd.Series(np.sort(d.timestamp.unique())); 
idx=np.searchsorted(allt.values,g.values,side='right')-1
fresh=(g.values-allt.values[idx])<np.timedelta64(60,'m')
out=[]
for s,x in d.groupby('nuid'):
    x=x.drop_duplicates('timestamp',keep='last').set_index('timestamp')[['bikes','free','renting']].reindex(g,method='ffill')
    x['ok']=fresh&(x.renting==1).values
    for k in (1,2,4): x[f'l{k}']=x.bikes.shift(k)
    x['r4']=x.bikes.rolling(4).mean(); x['mn']=x.bikes.rolling(8).min(); x['mx']=x.bikes.rolling(8).max()
    x['d1']=x.bikes.shift(96); x['w1']=x.bikes.shift(672)
    for h in (2,4): x[f'y{h}']=(x.bikes.shift(-h)>=1).where(x.ok.shift(-h).eq(True))
    x['nuid']=s; out.append(x)
a=pd.concat(out); a=a[a.ok&a.bikes.notna()&a.l4.notna()]
l=a.index.tz_localize('UTC').tz_convert('America/Chicago')
a['hr']=l.hour+l.minute/60; a['dow']=l.dayofweek; a['doy']=l.dayofyear; a['st']=a.nuid.astype('category').cat.codes
print('grid rows',len(a),'share empty now',round((a.bikes==0).mean(),3),'t',round(time.time()-t0))
tr=a[a.index<'2026-08-31']; te=a[a.index>='2026-09-01']
base=['bikes','free','hr','dow','doy','st']; lag=['l1','l2','l4','r4','mn','mx','d1','w1']
for h in (2,4):
    y='y%d'%h; A=tr[tr[y].notna()].sample(500000,random_state=0); B=te[te[y].notna()].sample(300000,random_state=1); yt=B[y].astype(int)
    pers=(B.bikes>=1).astype(int); tab=A.groupby(A.bikes.clip(upper=8))[y].apply(lambda v:v.astype(float).mean()); pt=B.bikes.clip(upper=8).map(tab)
    res={'persistence':pers,'count table':pt}
    for n,c in (('GB no lags',base),('GB with lags',base+lag)):
        m=H(max_iter=150,learning_rate=.1,max_leaf_nodes=63,categorical_features=[c.index('st')],random_state=0).fit(A[c],A[y].astype(int)); res[n]=m.predict_proba(B[c])[:,1]
    low=(B.bikes<=2).values
    print(f'== {h*15} min; bike present {yt.mean():.3f}; low-stock rows {low.mean():.3f}; flips {(pers.values!=yt.values).mean():.3f}')
    for n,p in res.items():
        p=np.asarray(p,float); print(f'{n:14s} acc {((p>=.5)==yt).mean():.4f} brier {brier_score_loss(yt,p):.4f} auc {roc_auc_score(yt,p):.4f} | low: brier {brier_score_loss(yt[low],p[low]):.4f} auc {roc_auc_score(yt[low],p[low]):.4f}')
    print('table',tab.round(3).to_dict(),'t',round(time.time()-t0))
