"""Reanalyse saved choices, then check feature budgets entirely within development."""
from experiment import OUT, ROOT, FULL, SEED, METRICS, load, features, scores, train, folds
from audit import blocks, interval
import numpy as np
import pandas as pd


def topk():
    dev=features(load())
    cv=pd.read_csv(OUT/"cv.csv").query("method=='B'").set_index("fold")
    entries=[]
    for fold,(fit,val) in enumerate(folds(dev,"outer"),1):
        r=fit[FULL+["y"]].corr(method="spearman").y.drop("y").abs()
        leaves=int(cv.loc[fold,"leaves"])
        for k in [2,4,8]:
            fields=r.sort_values(ascending=False,kind="stable").index[:k].tolist()
            pred=train(fit,fields,leaves).predict(val[fields])
            result=scores(val,pred)[METRICS].mean()
            if k==4:
                np.testing.assert_allclose(result,cv.loc[fold,METRICS].astype(float))
            entries.append(dict(fold=fold,k=k,fields=" ".join(fields),leaves=leaves,**result))
    table=pd.DataFrame(entries)
    table.to_csv(OUT/"feature_budget.csv",index=False)
    print(table.groupby("k")[METRICS].agg(["mean","std"]).round(2))


def dc():
    raw=load(final=True)
    d=pd.read_csv(OUT/"daily.csv",parse_dates=["date"])
    x=d.pivot(index="date",columns="method",values="regret")
    ix=blocks(len(x),7,5000,np.random.default_rng(SEED))
    rows=[]
    for method in x:
        gaps=x["Day type"]-x[method]
        rows.append(dict(method=method,hits=int(d.loc[d.method.eq(method),"hit"].sum()),
                         **interval(gaps,ix)))
    out=pd.DataFrame(rows)
    out.to_csv(OUT/"gains_vs_day.csv",index=False)
    print(out.round(3).to_string(index=False))
    gap=x["Day type"]-x.C
    monthly=gap.groupby(gap.index.month).agg(["size","mean","std"])
    monthly.to_csv(OUT/"monthly_gain.csv")
    print(monthly.round(3),"monthly SD",monthly["mean"].std(),"daily SD",gap.std())
    # Each shared hour has exactly the same value under both schedules.
    choices=d.pivot(index="date",columns="method",values="choice")
    totals=raw.pivot(index="dteday",columns="hr",values="cnt").loc[choices.index,6:21]
    flags={k:((np.arange(6,22)-choices[k].to_numpy()[:,None]>=0) &
                         (np.arange(6,22)-choices[k].to_numpy()[:,None]<2)) for k in ["C","Day type"]}
    a,b=flags["C"],flags["Day type"]
    part=pd.DataFrame({"C_only":totals.where(a&~b,0).sum(axis=1),
                       "rule_only":totals.where(b&~a,0).sum(axis=1),
                       "both":totals.where(a&b,0).sum(axis=1)})
    part.to_csv(OUT/"competing_hours.csv")
    assert np.array_equal(part.C_only-part.rule_only,gap)
    c,r,shared=part.sum()
    print("only C, only rule, both:",c,r,shared,"rate discount",1-r/c,
          "cost premium",(c+shared)/(r+shared)-1)
    days=pd.date_range("2011-01-29","2012-12-31")
    missing=days.difference(raw.loc[raw.hr.eq(21),"dteday"]+pd.Timedelta(days=1))
    assert len(missing)==2 and set(missing).isdisjoint(features(raw).date)
    print("Unscored weather gaps:",missing)
    ny=pd.read_csv(ROOT/"data/citibike_2017.csv")
    rates=1000*ny.calls/ny.trips
    print("NYC monthly rho",ny.calls.corr(ny.trips,method="spearman"),rates.min(),rates.max())
    print("NYC alternate leave-one-month-out range")
    print([round(ny.calls.drop(i).corr(ny.trips.drop(i),method="spearman"),3) for i in ny.index])


if __name__=="__main__":
    dc()
    topk()
