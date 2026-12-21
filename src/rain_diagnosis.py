"""Primary test arithmetic, then separate weather checks on development dates only."""
from experiment import OUT, FULL, CUT, SEED, METRICS, train, scores, features, folds, load
from audit import blocks
from sklearn.linear_model import LogisticRegression
import numpy as np
import pandas as pd


def primary():
    r=pd.read_csv(OUT/"daily.csv").pivot(index="date",columns="method",values="regret")
    gap=(r["Day type"]-r.C).to_numpy()
    assert len(gap)==182 and gap.sum()==256
    ix=blocks(len(gap),7,5000,np.random.default_rng(SEED))
    totals=gap[ix].sum(axis=1)
    lo,hi=np.quantile(totals/len(gap),[.025,.975])
    # Compare centered totals as integers so ties in the two-sided tails are exact.
    tail=np.count_nonzero(np.abs(totals-gap.sum())>=abs(gap.sum()))
    p=(1+tail)/(1+len(ix))
    original=pd.read_csv(OUT/"paired_checks.csv").iloc[0]
    assert (original["first"],original["second"],original.metric)==("Day type","C","regret")
    np.testing.assert_allclose([gap.mean(),lo,hi],original[["mean","low","high"]].astype(float))
    out=pd.DataFrame([dict(days=len(gap),total=gap.sum(),mean=gap.mean(),low=lo,high=hi,
                         block=7,draws=len(ix),tail=tail,p_centered=p)])
    out.to_csv(OUT/"primary_test.csv",index=False)
    print(out.to_string(index=False))


def event_frame():
    raw=load()
    d=features(raw)
    forecast=pd.read_csv(OUT/"forecast_join.csv",parse_dates=["date","runtime_utc","cutoff_utc"])
    assert (forecast.runtime_utc+pd.Timedelta(hours=4)<forecast.cutoff_utc).all()
    d=d.merge(forecast[["date","start","p06"]],on=["date","start"],how="left",validate="1:1")
    assert d.p06.between(0,100).all() and d.date.max()<pd.Timestamp(CUT)
    wx=raw.set_index(["dteday","hr"]).weathersit
    flag=[]
    for h in (0,1):
        obs=wx.reindex(pd.MultiIndex.from_arrays([d.date,d.start+h]))
        assert obs.notna().all()
        flag.append(obs.to_numpy()>=3)
    return d.assign(observed=flag[0]|flag[1])


def logits(x):
    return np.log((x+.5)/(100.5-x)).to_numpy()[:,None]


def calibrate(fit, future_p06, baseline):
    # No future observations are supplied. Fit a two-hour probability map on prior dates.
    link=LogisticRegression(C=1.,solver="lbfgs",random_state=SEED,max_iter=500)
    link.fit(logits(fit.p06),fit.observed.astype(int))
    prob=link.predict_proba(logits(future_p06))[:,1]
    rel=fit.y/fit.profile
    assert np.isfinite(rel).all()
    wet=rel[fit.observed].mean()
    dry=rel[~fit.observed].mean()
    factor=(wet*prob+dry*(1-prob))/rel.mean()
    return prob,baseline*factor,dict(intercept=link.intercept_[0],slope=link.coef_[0,0],
                                  wet_ratio=wet,dry_ratio=dry,pooled=rel.mean())


def run():
    primary()
    d=event_frame()
    archive=pd.read_csv(OUT/"weather_daily.csv",parse_dates=["date"])
    cv=pd.read_csv(OUT/"cv.csv").query("method=='C'").set_index("fold")
    records, detail, params=[],[],[]
    for k,(a,b) in enumerate(folds(d,"outer"),1):
        m=train(a,FULL,int(cv.loc[k,"leaves"]))
        pred=m.predict(b[FULL])
        prob,new,settings=calibrate(a,b.p06,pred)
        old=archive[(archive.fold==k)&(archive.method=="C")].sort_values("date")
        np.testing.assert_allclose(scores(b,pred)[METRICS],old[METRICS],atol=1.e-8)
        wet=b.groupby("date")["observed"].any()
        np.testing.assert_array_equal(wet,old.wet)
        records.append(scores(b,new).assign(fold=k,method="Calibrated",wet=wet.to_numpy()))
        detail.append(b[["date","start","y","p06","observed"]].assign(
                  fold=k,calibrated_prob=prob,baseline=pred,calibrated=new))
        params.append(dict(fold=k,train_to=a.date.max(),valid_from=b.date.min(),valid_to=b.date.max(),
                          brier_raw=np.mean((b.p06.to_numpy()/100-b.observed.to_numpy())**2),
                          brier_calibrated=np.mean((prob-b.observed.to_numpy())**2),**settings))
    df=pd.concat([archive,*records],ignore_index=True).sort_values(["method","date"])
    df.to_csv(OUT/"rain_daily.csv",index=False)
    pd.concat(detail,ignore_index=True).to_csv(OUT/"rain_windows.csv",index=False)
    coefficients=pd.DataFrame(params)
    coefficients.to_csv(OUT/"rain_fits.csv",index=False)
    print("Two-hour Brier scores",coefficients[["brier_raw","brier_calibrated"]].mean())
    rows=[]
    for method,group in df.groupby("method",sort=False):
        for label,keep in [("All",group),("Wet",group[group.wet]),("Dry",group[~group.wet])]:
            rows.append(dict(method=method,scope=label,n=len(keep),hits=int(keep.hit.sum()),
                             regret=keep.regret.mean(),mae=keep.mae.mean()))
    out=pd.DataFrame(rows)
    out.to_csv(OUT/"rain_levels.csv",index=False)
    print(out.round(3).to_string(index=False))
    base=out.pivot(index="method",columns="scope",values="regret")
    gap=base.Wet-base.Dry
    print("Wet-dry regret gap",gap.to_dict(),"reduction", (gap.C-gap).to_dict())
    print("Fold-level regret, wet dates only")
    print(df[df.wet].groupby(["method","fold"]).regret.mean().unstack().round(3))


if __name__=="__main__":
    run()
