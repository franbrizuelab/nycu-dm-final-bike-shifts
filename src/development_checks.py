"""Post-review development checks. This module never opens the DC test outcomes."""
from experiment import (OUT, ROOT, FULL, CUT, SEED, METRICS, LEAVES, folds, load, features,
                        train, scores, HistGradientBoostingRegressor)
from audit import blocks, interval
from hashlib import sha256
import pandas as pd
import numpy as np

SHA = '0e3518d5a38133b0835311b7d6ae9b68bef03bab6e73698f5323517d5ec80b1b'


def weather(d):
    path = ROOT/'data/kdca_p06.csv'
    assert sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==SHA
    f = pd.read_csv(path,parse_dates=["runtime","ftime"])
    assert len(f)==2076 and f.runtime.dt.hour.eq(12).all()
    assert f.p06.between(0,100).all()
    fc = f.set_index(["runtime","ftime"]).p06
    zone = "America/New_York"
    # Runtime and end times in the archive are UTC. Map local service hours through DST.
    date, start = d.date, d.start
    runtime = date - pd.Timedelta(hours=12)  # noon UTC on the previous calendar day
    def utc(ts):
        return ts.dt.tz_localize(zone).dt.tz_convert("UTC").dt.tz_localize(None)
    cutoff = utc(date - pd.Timedelta(hours=2))  # 22:00 Eastern
    buffer = (cutoff-runtime).dt.total_seconds()/3600
    assert buffer.isin([14,15]).all()
    ledger = d[["date","start"]].assign(runtime_utc=runtime,cutoff_utc=cutoff)
    for t in [0,1]:
        begin = utc(date+pd.to_timedelta(start+t,unit="h"))
        end = begin.dt.floor("6h")+pd.Timedelta(hours=6)
        assert (end>begin).all() and (end-pd.Timedelta(hours=6)<=begin).all()
        assert (begin>cutoff).all()
        ledger[f"end{t}_utc"]=end
        ledger[f"p{t}"]=fc.reindex(pd.MultiIndex.from_arrays([runtime,end])).to_numpy()
    assert not ledger.isna().any().any()
    ledger["p06"]=(ledger.p0+ledger.p1)/2
    ledger.to_csv(OUT/"forecast_join.csv",index=False)
    return d.assign(p06=ledger.p06)


def predict(fit,val,cols,leaves,**params):
    defaults = dict(max_leaf_nodes=leaves, max_iter=100, loss="squared_error",learning_rate=.06,
        min_samples_leaf=20,l2_regularization=1.,early_stopping=False,random_state=SEED)
    m=HistGradientBoostingRegressor(**(defaults|params)).fit(fit[cols],fit.y)
    return scores(val,m.predict(val[cols]))


def run():
    raw = load()
    d = weather(features(raw))
    assert d.date.max() < pd.Timestamp(CUT)
    cv = pd.read_csv(OUT/"cv.csv")
    rows, daily, tuning = [], [], []
    for k,(fit,val) in enumerate(folds(d,"outer"),1):
        ref=cv[(cv.method=="C") & (cv.fold==k)].iloc[0]
        assert ref.valid_from==str(val.date.min().date()) and ref.valid_to==str(val.date.max().date())
        leaves=int(ref.leaves)
        base=predict(fit,val,FULL,leaves)
        np.testing.assert_allclose(base[METRICS].mean(),ref[METRICS].astype(float),atol=1e-8)
        rows.append(dict(fold=k,setting="C",leaves=leaves,**base[METRICS].mean()))
        daily.append(base.assign(fold=k,method="C"))
        for param, values in {"learning_rate":[.03,.12],"max_iter":[50,200],
                              "min_samples_leaf":[10,40],"l2_regularization":[0.,2.]}.items():
            for value in values:
                probe=predict(fit,val,FULL,leaves,**{param:value})
                rows.append(dict(fold=k,setting=f"{param}={value}",leaves=leaves,**probe[METRICS].mean()))
        # Same three inner splits, same menu, same number of trials as C.
        cols=FULL+["p06"]
        losses={}
        for n in LEAVES:
            validation=[]
            for j,(left,right) in enumerate(folds(fit,'inner'),1):
                result=predict(left,right,cols,n)
                validation.append(result.regret.mean())
                tuning.append(dict(fold=k,inner=j,leaves=n,fit_end=left.date.max(),
                                   val_start=right.date.min(),val_end=right.date.max(),**result[METRICS].mean()))
            losses[n]=float(np.mean(validation))
        use=min(LEAVES,key=lambda n:(losses[n],n))
        probe=predict(fit,val,cols,use)
        rows.append(dict(fold=k,setting="C+P06",leaves=use,**probe[METRICS].mean()))
        daily.append(probe.assign(fold=k,method="C+P06"))
        print("Development fold",k,"finished",flush=True)
    pd.DataFrame(tuning).to_csv(OUT/"weather_tuning.csv",index=False)
    runs=pd.DataFrame(rows)
    runs.to_csv(OUT/"sensitivity_folds.csv",index=False)
    print(runs.groupby('setting')[METRICS].agg(['mean','std']).round(3).to_string())
    # Realized weather appears only after the paired predictions have been collected.
    wet=raw[raw.hr.between(6,21)].groupby("dteday").weathersit.max().ge(3)
    block=pd.concat(daily,ignore_index=True).join(wet.rename("wet"),on="date")
    block.to_csv(OUT/"weather_daily.csv",index=False)
    assert len(block)==700 and not block.wet.isna().any()
    print(block.groupby(["method","wet"])[METRICS].agg(["size","mean"]).round(4).to_string())
    ix=blocks(350,7,5000,np.random.default_rng(SEED))
    diagnostics=[]
    for metric in METRICS:
        v=block.pivot(index="date",columns="method",values=metric)
        # Positive = improvement after adding P06.
        gain=(v.C - v["C+P06"]).to_numpy() * (-1 if metric=="hit" else 1)
        for label,mask in [("all",np.ones(350,bool)),("wet",wet.loc[v.index].to_numpy()),
                           ("dry",~wet.loc[v.index].to_numpy())]:
            ci=np.nanquantile(np.nanmean(np.where(mask,gain,np.nan)[ix],axis=1),[.025,.975])
            diagnostics.append(dict(outcome=metric,group=label,n=int(mask.sum()),gain=gain[mask].mean(),
                low=ci[0],high=ci[1],overall_contribution=(gain*mask).mean()))
    s=pd.DataFrame(diagnostics)
    s.to_csv(OUT/"weather_effects.csv",index=False)
    print(s.round(3).to_string(index=False))


if __name__=="__main__":
    run()
