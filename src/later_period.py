"""Apply the extension plan to the previously unused Q3 and Q4 2013 DC starts."""
from transfer import DATA, OUT, FULL, CUT, ZONE, train, rule, scores, features, load, draws, dc_frame
from audit import interval
from experiment import METRICS
import numpy as np
import pandas as pd

BOUNDARY="2013-07-01"
HOLIDAYS=["0101","0121","0218","0527","0704","0902","1014","1111","1128","1225"]


def combine(old,extra):
    combined=pd.concat([pd.read_csv(DATA/name,parse_dates=["local"]) for name in (old,extra)],
                     ignore_index=True).set_index("local").sort_index()
    assert combined.index.is_unique
    return combined


def windows():
    d=dc_frame()
    fit=d[d.date<CUT].copy()
    assert fit.date.nunique()==516
    x=combine("dc2013_hourly.csv","dc13_h2_hourly.csv").reset_index()
    t=x.local
    x["hr"],x["dteday"]=t.dt.hour,t.dt.normalize()
    x["weekday"]=(t.dt.weekday+1)%7
    x["holiday"]=t.dt.strftime("%m%d").isin(HOLIDAYS).astype(int)
    x["workingday"]=((t.dt.weekday<5)&x.holiday.eq(0)).astype(int)
    x["yr"],x["mnth"]=2,t.dt.month
    md=t.dt.month*100+t.dt.day
    x["season"]=np.select([md<321,md<621,md<923,md<1221],[1,2,3,4],default=1)
    raw=pd.concat([load(final=True),x],ignore_index=True)
    eve=combine("dca_evenings.csv","dc13_h2_evenings.csv")
    eve=eve.reindex(pd.date_range("2011-01-01 21:00","2013-12-31 21:00",freq="D")).ffill()
    eve.index=eve.index.normalize()
    for col,src in zip(["temp","hum","windspeed","weathersit"],["tmpf","relh","sknt","reported"]):
        raw[col]=raw.dteday.map(eve[src])
    menus=features(raw)
    prior=menus[(menus.date<CUT)|((menus.date>="2013-01-01")&(menus.date<BOUNDARY))]
    pd.testing.assert_frame_equal(prior[d.drop(columns="p06").columns].reset_index(drop=True),
                                  d.drop(columns="p06").reset_index(drop=True),check_dtype=False)
    val=menus[menus.date>=BOUNDARY].copy()
    assert val.date.nunique()==184 and len(val)==184*15
    forecasts=pd.read_csv(DATA/"dc13_h2_forecasts.csv",parse_dates=["runtime","ftime"])
    f=forecasts.set_index(["runtime","ftime"]).p06
    assert f.index.is_unique
    runtime=val.date-pd.Timedelta(hours=12)
    cutoff=(val.date-pd.Timedelta(hours=2)).dt.tz_localize(ZONE).dt.tz_convert(None)
    assert ((cutoff-runtime).dt.total_seconds()/3600).isin([14,15]).all()
    p=[]
    for i in range(2):
        start=(val.date+pd.to_timedelta(val.start+i,unit="h")).dt.tz_localize(ZONE).dt.tz_convert(None)
        end=start.dt.floor("6h")+pd.Timedelta(hours=6)
        p.append(f.reindex(pd.MultiIndex.from_arrays([runtime,end])).to_numpy())
    val["p06"]=(p[0]+p[1])/2
    assert val.p06.between(0,100).all()
    afternoon=pd.read_csv(DATA/"dca_afternoon.csv",parse_dates=["local"]).set_index("local").reported
    for part in [fit,val]:
        # The previous local 14:00 hour is eight hours before the decision time.
        when=part.date-pd.Timedelta(hours=10)
        part["prior14"]=when.map(afternoon).fillna(0)
    return fit,val


def run():
    fit,val=windows()
    preds={m:rule(fit,val,m) for m in ["Day type","Profile"]}
    for m,extras in [("C",[]),("C+P06",["p06"]),("C+P06+14",["p06","prior14"])]:
        cols=FULL+extras
        preds[m]=train(fit,cols,4).predict(val[cols])
    decisions=pd.concat([scores(val,y).assign(method=m) for m,y in preds.items()],ignore_index=True)
    val.drop(columns="fallback").assign(**preds).to_csv(OUT/"dc13_h2_windows.csv",index=False)
    decisions.to_csv(OUT/"dc13_h2_daily.csv",index=False)
    summary=decisions.groupby("method").agg(days=("hit","size"),hits=("hit","sum"),regret=("regret","mean"),
                                           mae=("mae","mean"),coverage=("actual","mean"))
    print(summary.round(3).to_string())
    summary.to_csv(OUT/"dc13_h2_summary.csv")
    ix=draws(val.date.nunique())
    out=[]
    for a,b in [("Day type","C"),("Day type","Profile"),("Profile","C"),
                ("C","C+P06"),("C+P06","C+P06+14")]:
        for metric in METRICS:
            x=decisions.pivot(index="date",columns="method",values=metric)
            delta=(x[a]-x[b])*(-1 if metric=="hit" else 1)
            out.append(dict(reference=a,alternative=b,metric=metric,**interval(delta,ix)))
    results=pd.DataFrame(out)
    results.to_csv(OUT/"dc13_h2_gains.csv",index=False)
    print(results.round(3).to_string(index=False))


if __name__=="__main__":
    run()
