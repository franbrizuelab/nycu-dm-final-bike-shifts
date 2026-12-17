"""Frozen settings on additional samples. See FOLLOWUP.md for timing and scope."""
from zipfile import ZipFile
from hashlib import sha256
import json
from experiment import (ROOT, OUT, FULL, CUT, SEED, PLAN, METRICS, load, features,
                        train, rule, scores)
from features import HOURS
from audit import blocks, interval
from seoul import SHA, CUT_SEOUL
import numpy as np
import pandas as pd

DATA = ROOT/"data"
DC = "2013-01-01"
ZONE = "America/New_York"


def draws(n):
    return blocks(n, PLAN["block_days"], PLAN["draws"], np.random.default_rng(SEED))


def seoul_frame():
    path = DATA/"seoul.zip"
    assert sha256(path.read_bytes()).hexdigest()==SHA
    with ZipFile(path) as z:
        r = pd.read_csv(z.open("SeoulBikeData.csv"),encoding="latin1")
    r["date"] = pd.to_datetime(r.Date,format="%d/%m/%Y")
    r["holiday"] = r.Holiday.eq("Holiday").astype(int)
    r["workingday"] = ((r.date.dt.weekday<5) & r.holiday.eq(0)).astype(int)
    r["sky21"] = ((r["Rainfall(mm)"]>0)|(r["Snowfall (cm)"]>0)).astype(int)
    r["season"] = r.Seasons.map({"Spring":1,"Summer":2,"Autumn":3,"Winter":4})
    r["starts"] = r["Rented Bike Count"].where(r["Functioning Day"].eq("Yes"))
    hours = r.pivot(index="date", columns="Hour", values="starts").loc[:,6:21]
    meta = r.groupby("date")[["holiday","workingday","season"]].first()
    previous = r.loc[r.Hour.eq(21)].set_index("date")[
        ["Temperature(°C)","Humidity(%)","Wind speed (m/s)","sky21"]].shift(1)
    previous.columns = FULL[7:11]
    valid = hours.notna().all(axis=1)
    assert len(hours)==365 and (~valid).sum()==13
    rows=[]
    for day in hours.index[28:]:
        if not valid.loc[day]:
            continue
        info = meta.loc[day].to_dict() | previous.loc[day].to_dict()
        info.update(date=day,weekday=(day.weekday()+1)%7,mnth=day.month,yr=day.year-2017)
        past = hours.loc[valid & (hours.index<day) & meta.workingday.eq(info["workingday"])]
        shape = past.loc[day-pd.Timedelta(days=28):]
        scale = past.loc[day-pd.Timedelta(days=14):].sum(axis=1).mean()
        prior = day-pd.Timedelta(days=7)
        for h in HOURS:
            share = ((shape[h]+shape[h+1])/shape.sum(axis=1)).mean()
            profile = share*scale
            week = hours.loc[prior,h]+hours.loc[prior,h+1] if valid.loc[prior] else profile
            rows.append(dict(**info, start=h,share=share,scale=scale,profile=profile,week=week,
                             y=hours.loc[day,h]+hours.loc[day,h+1]))
    frame = pd.DataFrame(rows)
    assert not frame.isna().any().any()
    return frame


def add_forecasts(d):
    fc = pd.concat([pd.read_csv(DATA/f,parse_dates=["runtime","ftime"])
                    for f in ["kdca_p06.csv","kdca_p06_2013.csv"]])
    f = fc.set_index(["runtime","ftime"]).p06
    assert f.index.is_unique
    run = d.date-pd.Timedelta(hours=12)
    def utc(local):
        return local.dt.tz_localize(ZONE).dt.tz_convert("UTC").dt.tz_localize(None)
    cutoff = utc(d.date-pd.Timedelta(hours=2))
    assert ((cutoff-run).dt.total_seconds()/3600).isin([14,15]).all()
    p=[]
    for h in (0,1):
        ts = utc(d.date+pd.to_timedelta(d.start+h,unit="h"))
        end = ts.dt.floor("6h")+pd.Timedelta(hours=6)
        assert (ts>cutoff).all()
        p.append(f.reindex(pd.MultiIndex.from_arrays([run,end])).to_numpy())
    out = d.assign(p06=(p[0]+p[1])/2)
    assert out.p06.between(0,100).all()
    ref = pd.read_csv(OUT/"forecast_join.csv",parse_dates=["date"])
    pd.testing.assert_frame_equal(out.loc[out.date<CUT,["date","start","p06"]].reset_index(drop=True),
                                  ref[["date","start","p06"]],check_dtype=False)
    return out


def dc_frame():
    old = load(final=True)
    new = pd.read_csv(DATA/"dc2013_hourly.csv",parse_dates=["local"])
    t = new.local
    new["dteday"] = t.dt.normalize()
    new["hr"] = t.dt.hour
    new["weekday"] = (t.dt.weekday+1)%7
    new["holiday"] = t.dt.strftime("%m%d").isin(["0101","0121","0218","0527"]).astype(int)
    new["workingday"] = ((t.dt.weekday<5)&new.holiday.eq(0)).astype(int)
    new["yr"], new["mnth"] = 2,t.dt.month
    md = t.dt.month*100+t.dt.day
    new["season"] = 1+(md>=321).astype(int)+(md>=621).astype(int)
    # Preserve the original weather-independent targets and rolling features.
    raw = pd.concat([old,new],ignore_index=True)
    eve = pd.read_csv(DATA/"dca_evenings.csv",parse_dates=["local"]).set_index("local")
    prev = eve.reindex(pd.date_range("2011-01-01 21:00","2013-06-30 21:00",freq="D")).ffill()
    prev.index = prev.index.normalize()
    for col,src in zip(["temp","hum","windspeed","weathersit"],["tmpf","relh","sknt","reported"]):
        raw[col] = raw.dteday.map(prev[src])
    menus = features(raw)
    use = menus.loc[(menus.date<CUT)|(menus.date>=DC)].copy()
    # Dates between development and replay can enter history but never the fit.
    return add_forecasts(use)


def evaluate(fit, val, city):
    leaves = json.loads((OUT/"design.json").read_text())["settings"]["C"]
    assert leaves == 4 and fit.date.max()<val.date.min()
    assert fit.date.nunique()==(244 if city=="seoul" else 516)
    assert val.date.nunique()==(80 if city=="seoul" else 181)
    pred = {k:rule(fit,val,k) for k in ["Day type","Profile"]}
    pred["C"] = train(fit,FULL,leaves).predict(val[FULL])
    pairs=[("Day type","Profile"),("Day type","C"),("Profile","C")]
    if city=="dc13":
        cols=FULL+["p06"]
        pred["C+P06"]=train(fit,cols,leaves).predict(val[cols])
        pairs.append(("C","C+P06"))
    daily = pd.concat([scores(val,p).assign(method=k) for k,p in pred.items()],ignore_index=True)
    if city=="seoul":
        old = pd.read_csv(OUT/"seoul_daily.csv",parse_dates=["date"])
        pd.testing.assert_frame_equal(daily.iloc[:len(old)],old[daily.columns],check_dtype=False)
    panel = val.drop(columns="fallback", errors="ignore").assign(**pred)
    panel.to_csv(OUT/f"{city}_windows.csv",index=False)
    daily.to_csv(OUT/f"{city}_extended.csv",index=False)
    ix=draws(val.date.nunique())
    stats=[]
    for a,b in pairs:
        for col in METRICS:
            wide=daily.pivot(index="date",columns="method",values=col)
            sign = -1 if col=="hit" else 1
            stats.append(dict(reference=a,alternative=b,metric=col,**interval(sign*(wide[a]-wide[b]),ix)))
    stats=pd.DataFrame(stats)
    stats.to_csv(OUT/f"{city}_gains.csv",index=False)
    print(city,daily.groupby("method").agg(hits=("hit","sum"),mae=("mae","mean"),
                                          regret=("regret","mean")).round(3).to_string())
    print(stats.round(3).to_string(index=False))
    return panel


def diagnostic(panel):
    """Compare overprediction by recorded precipitation after all choices are fixed."""
    obs = pd.read_csv(DATA/"dca_after_scoring.csv",parse_dates=["local"]).set_index("local").p01i
    event = pd.to_numeric(obs.replace("T","0.001"),errors="coerce").gt(0).astype(float)
    event[obs.eq("M")]=np.nan
    a = panel[["date","start","workingday"]].copy()
    a["error"] = panel.C-panel.y
    time=a.date+pd.to_timedelta(a.start,unit="h")
    a["flag"] = np.maximum(event.reindex(time).to_numpy(),
                           event.reindex(time+pd.Timedelta(hours=1)).to_numpy())
    a.to_csv(OUT/"dc13_postscore.csv",index=False)
    n=a.date.nunique()
    # For each start and day type weight the contrast by recorded event windows.
    # Rows are calendar days and columns are the 30 strata.
    def totals(condition, values):
        tmp=a.assign(x=np.where(condition,values,0.))
        return tmp.pivot(index="date",columns=["start","workingday"],values="x").fillna(0).to_numpy()
    nums=[totals(a.flag.eq(k),v) for k in [1,0] for v in (1.,a.error)]
    def estimates(weights):
        n1,s1,n0,s0=(weights @ x for x in nums)
        assert ((n0>0)|(n1==0)).all()
        actual=s1.sum(axis=1)/n1.sum(axis=1)
        control=(s0*n1/np.maximum(n0,1)).sum(axis=1)/n1.sum(axis=1)
        return actual,control,actual-control
    case,control,gap=estimates(np.ones((1,n)))
    boot=np.asarray([np.bincount(idx,minlength=n) for idx in draws(n)])
    lo,hi=np.quantile(estimates(boot)[-1],[.025,.975])
    result=pd.DataFrame([dict(recorded=int(a.flag.eq(1).sum()),zero=int(a.flag.eq(0).sum()),
                         missing=int(a.flag.isna().sum()),event_bias=case[0],reference_bias=control[0],
                         difference=gap[0],low=lo,high=hi)])
    result.to_csv(OUT/"dc13_bias.csv",index=False)
    print(result.round(3).to_string(index=False))


def main():
    s=seoul_frame()
    evaluate(s[s.date<CUT_SEOUL],s[s.date>=CUT_SEOUL],"seoul")
    d=dc_frame()
    p=evaluate(d[d.date<CUT],d[d.date>=DC],"dc13")
    diagnostic(p)


if __name__=="__main__":
    main()
