"""Separate July-December 2014 comparison. See FOLLOWUP_2014.md before running."""
from experiment import (OUT, ROOT, FULL, SEED, LEAVES, CUT, HOURS, METRICS, load,
                        folds, train, scores, features, rule, digest)
from additional_validation import xgb_score
from audit import blocks, interval
from xgboost import XGBRegressor
import numpy as np
import pandas as pd

DATA=ROOT/"data"
DATES=pd.date_range("2014-07-01","2014-12-31",name="date")
HOLIDAYS=["0704","0901","1013","1111","1127","1225"]
CLOSURE=pd.Timestamp("2014-12-26")


def training():
    raw=load()
    eve=pd.read_csv(DATA/"dca_evenings.csv",parse_dates=["local"]).set_index("local")
    eve=eve.reindex(pd.date_range("2011-01-01 21:00","2012-06-30 21:00",freq="D")).ffill()
    eve.index=eve.index.normalize()
    for col,src in zip(["temp","hum","windspeed","weathersit"],["tmpf","relh","sknt","reported"]):
        raw[col]=raw.dteday.map(eve[src])
    fit=features(raw)
    assert fit.date.nunique()==516 and fit.date.max()<pd.Timestamp(CUT)
    return fit


def models():
    fit=training()
    rows=[]
    for j,(a,b) in enumerate(folds(fit,"inner"),1):
        for leaf in LEAVES:
            level=xgb_score(a,b,leaf)[METRICS].mean()
            rows.append(dict(fold=j,train_end=a.date.max(),valid_start=b.date.min(),
                             valid_end=b.date.max(),leaves=leaf,**level))
    search=pd.DataFrame(rows)
    means=search.groupby("leaves").regret.mean()
    leaf=int(means.idxmin())
    search["chosen"]=search.leaves.eq(leaf)
    search.to_csv(OUT/"dc14_tuning.csv",index=False)
    model=XGBRegressor(n_estimators=100,learning_rate=.06,tree_method="hist",
                       grow_policy="lossguide",max_depth=0,max_leaves=leaf,
                       min_child_weight=20,reg_lambda=1.,max_bin=255,
                       objective="reg:squarederror",random_state=SEED,n_jobs=1)
    model.fit(fit[FULL],fit.y)
    c=train(fit,FULL,4)
    print("2014 check, cap selected before loading outcomes",leaf,means.to_dict())
    return fit,model,c


def inputs():
    hours=[]
    for name in ("dc13_h2_hourly","dc14_hourly"):
        t=pd.read_csv(DATA/(name+".csv"),parse_dates=["local"])
        hours.append(t.assign(day=t.local.dt.normalize(),hr=t.local.dt.hour).pivot(
                          index="day",columns="hr",values="cnt"))
    h=pd.concat(hours).sort_index().reindex(columns=range(6,22))
    assert h.index.is_unique
    eve=pd.read_csv(DATA/"dc14_evenings.csv",parse_dates=["local"]).set_index("local")
    return h,eve


def windows(h, eve):
    # The previous 28 days contain every date needed for the short matched histories.
    days=pd.date_range(DATES[0]-pd.Timedelta(days=28),DATES[-1])
    h=h.reindex(h.index.union(days).sort_values())
    complete=h.notna().all(axis=1)
    h.loc[~complete,:]=np.nan
    starts=(h+h.shift(-1,axis=1))[HOURS]
    total=h.sum(axis=1,min_count=16)
    holiday=pd.Series(h.index.strftime("%m%d").isin(HOLIDAYS),index=h.index)
    work=(h.index.dayofweek<5)&~holiday
    rows=[]
    for dt in DATES:
        if not complete.loc[dt]:
            continue
        hist=h.index[(h.index<dt)&(h.index>=dt-pd.Timedelta(days=28))&
                     complete&work.eq(work.loc[dt])]
        recent=hist[hist>=dt-pd.Timedelta(days=14)]
        assert len(recent) and hist.max()<dt
        share=starts.loc[hist].div(total.loc[hist],axis=0).mean()
        scale=total.loc[recent].mean()
        profile=share*scale
        wk=starts.loc[dt-pd.Timedelta(days=7)].fillna(profile)
        annual=starts.loc[dt-pd.Timedelta(days=364)].fillna(profile)
        wx=eve.loc[dt-pd.Timedelta(hours=3)]
        md=dt.month*100+dt.day
        for hour in HOURS:
            rows.append(dict(date=dt,start=hour,weekday=(dt.weekday()+1)%7,
                         workingday=int(work[dt]),holiday=int(holiday[dt]),mnth=dt.month,
                         season=3 if md<923 else (4 if md<1221 else 1),yr=3,
                         temp21=wx.tmpf,hum21=wx.relh,wind21=wx.sknt,sky21=wx.reported,
                         week=wk[hour],share=share[hour],scale=scale,profile=profile[hour],
                         seasonal=annual[hour],y=starts.loc[dt,hour]))
    d=pd.DataFrame(rows)
    assert not d.isna().any().any()
    return d


def run():
    assert digest(ROOT/"FOLLOWUP_2014.md")=="9e47bced6defa97c4bc0dd65b778e2f741bad00c86870e80d437d84c2c7b705a"
    fit,model,c=models()
    h,eve=inputs()
    val=windows(h,eve)
    assert fit.date.max()<val.date.min()
    preds={"Day type":rule(fit,val,"Day type"),"52 weeks":val.seasonal.to_numpy(),
           "C":c.predict(val[FULL]),"XGB":model.predict(val[FULL])}
    panel=pd.concat([scores(val,p).assign(method=k) for k,p in preds.items()],ignore_index=True)
    val.assign(**preds).to_csv(OUT/"dc14_windows.csv",index=False)
    panel.to_csv(OUT/"dc14_daily.csv",index=False)
    print(panel.groupby("method").agg(days=("hit","size"),hits=("hit","sum"),
                                       mae=("mae","mean"),regret=("regret","mean")).round(3))
    r=panel.pivot(index="date",columns="method",values="regret")
    ix=blocks(len(r),7,5000,np.random.default_rng(SEED))
    result=interval(r["Day type"]-r.XGB,ix)
    pd.DataFrame([dict(days=len(r),block=7,draws=5000,**result)]).to_csv(OUT/"dc14_gain.csv",index=False)
    print("Planned contrast",result)
    event=val[val.date==CLOSURE].copy()
    assert event.workingday.eq(1).all() and len(event)==15
    cases=[]
    for label,work in [("ordinary",1),("closure",0)]:
        menu=event.assign(workingday=work)
        cases.append(scores(menu,rule(fit,menu,"Day type")).assign(calendar=label))
    pair=pd.concat(cases,ignore_index=True)
    pair.to_csv(OUT/"dc14_closure.csv",index=False)
    print(pair.to_string(index=False))


if __name__=="__main__":
    run()
