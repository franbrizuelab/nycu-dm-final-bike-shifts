"""Staffing on 2022-2025 Capital Bikeshare data with archived day-ahead weather forecasts.

Every season is forecast by models tuned and fitted only on earlier days. The test year
(December 2025 to November 2026) is not read here unless --period test is given.
"""
from experiment import ROOT, OUT, FULL, RAW, HOURS, SEED      # pins one thread per process
from audit import blocks, interval
from staffing import FLOOR, agents
import argparse
from itertools import product
from joblib import Parallel, delayed
import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import make_column_transformer

DEST = OUT/"staffing"/"recent"
SEASONS = {"dev":pd.date_range("2023-12-01","2025-12-01",freq="3MS"),
           "test":pd.date_range("2025-12-01","2026-12-01",freq="3MS")}
WX = ["tmp","dpt","wsp","gst","sky","p06","q06"]
SHIFT_WX = ["f_"+c for c in WX]
DAY_WX = ["day_tmax","day_p06","day_q06"]
ANOM = ["d_"+c for c in WX]                 # tomorrow's forecast minus its mean on the Profile days
RECENT = ["casual","electric","last1","last3"]
SETS = {"C":FULL, "C-ratio":FULL, "+rain":FULL+["f_p06"], "+forecast":FULL+SHIFT_WX+DAY_WX,
        "+anomaly":FULL+SHIFT_WX+DAY_WX+ANOM, "+recent":FULL+SHIFT_WX+DAY_WX+ANOM+RECENT}
RULES = ["Day type","Last week","Profile"]
ORDER = RULES+["Linear"]+list(SETS)
GRID = list(product([8,16,32],[.05,.1]))
TREES = [100,200,400]
COSTS = [1,3,5]                             # cost of one agent short, in units of one agent idle
LOAD = 200


def holidays(days):
    fed = USFederalHolidayCalendar().holidays(days.min(),days.max()+pd.Timedelta(days=7))
    # DC Emancipation Day, moved off weekends. The original UCI calendar also marks it.
    dc = [d+pd.Timedelta(days={5:-1,6:1}.get(d.dayofweek,0)) for d in
          (pd.Timestamp(y,4,16) for y in days.year.unique())]
    return days.isin(fed)|days.isin(dc)


def shift_forecasts(fc, days):
    """Mean of the two service hours. Point fields are interpolated, 6h totals cover their block."""
    zone = "America/New_York"
    out = {}
    fc = fc.assign(gst=fc.gst.fillna(fc.wsp))
    f = fc.set_index(["date","ftime"])
    assert f.index.is_unique
    utc = {h:pd.Series((days+pd.Timedelta(hours=int(h))).tz_localize(zone).tz_convert("UTC").tz_localize(None),
                       index=days) for h in range(6,22)}
    for c in WX:
        hourly = pd.DataFrame(index=days,columns=range(6,22),dtype=float)
        wide = f[c].dropna()
        if c in ["p06","q06"]:
            for h,t in utc.items():
                key = pd.MultiIndex.from_arrays([days,t.dt.floor("6h")+pd.Timedelta(hours=6)])
                hourly[h] = wide.reindex(key).to_numpy()
        else:
            for d,g in wide.groupby(level=0):
                x = g.index.get_level_values(1)
                if d not in hourly.index:
                    continue
                at = pd.DatetimeIndex([utc[h][d]+pd.Timedelta(minutes=30) for h in hourly.columns])
                v = np.interp(at.asi8,x.as_unit(at.unit).asi8,g.to_numpy(float))
                hourly.loc[d] = np.where((at>=x.min()-pd.Timedelta(hours=1))&(at<=x.max()+pd.Timedelta(hours=1)),v,np.nan)
        out[c] = hourly
    return out


def frame(periods):
    def read(kind, **k):
        return pd.concat([pd.read_csv(ROOT/f"data/recent_{p}_{kind}.csv",**k) for p in periods])
    raw = read("hourly",parse_dates=["local"])
    raw = raw.assign(date=raw.local.dt.normalize(),hr=raw.local.dt.hour)
    raw = raw[raw.hr.between(6,21)]
    days = pd.date_range(raw.date.min(),raw.date.max(),name="date")
    grid = {c:raw.pivot(index="date",columns="hr",values=c).reindex(index=days,columns=range(6,22))
            for c in ["starts","casual","electric"]}
    counts = grid["starts"]
    ok = counts.notna().all(axis=1)
    counts.loc[~ok,:] = np.nan
    total = counts.sum(axis=1,min_count=16)
    slot = lambda x: (x+x.shift(-1,axis=1))[HOURS]
    y = slot(counts)
    mix = {c:slot(grid[c])/y for c in ["casual","electric"]}
    share = y.div(total,axis=0)
    hourly = shift_forecasts(read("forecasts",parse_dates=["date","ftime"]),days)
    fx = {c:slot(v)/2 for c,v in hourly.items()}
    cal = pd.DataFrame(dict(weekday=(days.dayofweek+1)%7,holiday=holidays(days).astype(int)),index=days)
    cal["workingday"] = ((days.dayofweek<5)&cal.holiday.eq(0)).astype(int)
    md = days.month*100+days.day
    cal["mnth"], cal["yr"] = days.month, days.year-2022
    cal["season"] = np.select([(md>=321)&(md<621),(md>=621)&(md<923),(md>=923)&(md<1221)],[2,3,4],1)
    wx = read("weather",parse_dates=["local"]).set_index("local")
    eve = wx[wx.index.hour==21].copy()
    eve.index = eve.index.normalize()
    eve = eve.reindex(days)
    eve["sky21"] = eve.precip.gt(0).astype(int)
    eve = eve.drop(columns="precip").rename(columns=dict(tmpf="temp21",relh="hum21",sknt="wind21")).ffill().shift(1)
    past = lambda x, k, n: x.where(cal.workingday.eq(k),axis=0).shift(1).rolling(n,min_periods=1).mean()
    # Each day's volume relative to what its own history predicted, known by 22:00 that night.
    expect = total*np.nan
    for k in (0,1):
        expect = expect.where(cal.workingday.ne(k),past(total,k,14))
    surprise = total/expect
    pieces = []
    for k in (0,1):
        shape, scale = past(share,k,28), past(total,k,14)
        normal = {c:past(fx[c],k,14) for c in WX}
        blend = {c:past(mix[c],k,28) for c in mix}
        for s in HOURS:
            a = cal.join(eve)
            a["start"], a["share"], a["scale"] = int(s), shape[s], scale
            a["profile"] = shape[s]*scale
            a["week"] = y[s].shift(7).fillna(a.profile)
            for c in WX:
                a["f_"+c], a["d_"+c] = fx[c][s], fx[c][s]-normal[c][s]
            a["day_tmax"], a["day_p06"], a["day_q06"] = (hourly["tmp"].max(axis=1),hourly["p06"].mean(axis=1),
                                                          hourly["q06"].mean(axis=1))
            for c in mix:
                a[c] = blend[c][s]
            a["last1"] = surprise.shift(1)
            a["last3"] = surprise.shift(1).rolling(3,min_periods=1).mean()
            a["y"] = y[s]
            pieces.append(a[cal.workingday.eq(k)&ok&(days>=days.min()+pd.Timedelta(days=31))])
    d = pd.concat(pieces).rename_axis("date").reset_index().sort_values(["date","start"]).reset_index(drop=True)
    lost = d.loc[d[SHIFT_WX].isna().any(axis=1),"date"].unique()
    d = d[~d.date.isin(lost)].reset_index(drop=True)
    # HistGradientBoosting accepts the few gaps left in last1/last3 after incomplete days.
    assert not d[[c for c in SETS["+recent"] if c not in ["last1","last3"]]+["y"]].isna().any(axis=None)
    rain = wx.precip.groupby(wx.index.normalize()).agg(["max","count"])
    wet = (rain["max"]>0).astype(float).where((rain["max"]>0)|(rain["count"]==16))
    skipped = dict(incomplete=list(days[~ok].strftime("%F")),no_forecast=[str(x)[:10] for x in lost])
    return d, wet, skipped


def staged(fit, val, method, leaves, rate, trees, q=None):
    """q=None: squared loss in rentals. Otherwise pinball loss in rentals for quantile q."""
    cols = SETS[method]
    m = HistGradientBoostingRegressor(
        loss="squared_error" if q is None else "quantile", quantile=q, max_leaf_nodes=leaves,
        max_iter=max(trees), learning_rate=rate, min_samples_leaf=20, l2_regularization=1.,
        early_stopping=False, random_state=SEED)
    if method == "C":
        m.fit(fit[cols],fit.y)
        scale = 1.
    else:
        base = fit.profile.clip(lower=FLOOR)
        w = base**2 if q is None else base
        m.fit(fit[cols],fit.y/base,sample_weight=w/w.mean())
        scale = val.profile.clip(lower=FLOOR).to_numpy()
    return {t:p*scale for t,p in enumerate(m.staged_predict(val[cols]),1) if t in trees}


def linear(fit, val):
    """A plain ridge on y/profile with the same forecast fields: is boosting needed at all?"""
    def prep(x):
        z = x[ANOM+["f_p06","f_tmp"]].copy()
        z["hot"] = (x.f_tmp-80).clip(lower=0)
        z["cell"] = x.start*2+x.workingday
        return z
    base = fit.profile.clip(lower=FLOOR)
    num = ANOM+["f_p06","f_tmp","hot"]
    m = make_pipeline(make_column_transformer((StandardScaler(),num),(OneHotEncoder(handle_unknown="ignore"),["cell"])),
                      Ridge(alpha=10.))
    m.fit(prep(fit),fit.y/base,ridge__sample_weight=base**2/(base**2).mean())
    return m.predict(prep(val))*val.profile.clip(lower=FLOOR).to_numpy()


def rule(fit, val, method):
    if method == "Day type":
        t = fit.groupby(["workingday","start"]).y.mean()
        return t.reindex(pd.MultiIndex.from_frame(val[["workingday","start"]])).to_numpy()
    return val[{"Last week":"week","Profile":"profile"}[method]].to_numpy()


def outer(d, period):
    edges = SEASONS[period]
    for a,b in zip(edges[:-1],edges[1:]):
        yield a.strftime("%Y-%m"), d[d.date<a], d[(d.date>=a)&(d.date<b)]


def inner(fit):
    """Three consecutive 56-day blocks at the end of the training dates."""
    dates = fit.date.unique()
    for j in (3,2,1):
        cut, stop = dates[len(dates)-56*j], dates[len(dates)-56*(j-1)-1]
        yield fit[fit.date<cut], fit[(fit.date>=cut)&(fit.date<=stop)]


def tune(stages, methods, workers):
    jobs = [(k,j,a,b,m,s) for k,fit in stages.items() for j,(a,b) in enumerate(inner(fit),1)
            for m in methods for s in GRID]
    def one(k,j,a,b,m,s):
        return [dict(stage=k,inner=j,method=m,leaves=s[0],rate=s[1],trees=t,mae=np.abs(p-b.y.to_numpy()).mean(),
                     fit_end=a.date.max(),val_start=b.date.min(),val_end=b.date.max())
                for t,p in staged(a,b,m,*s,TREES).items()]
    search = pd.DataFrame([r for x in Parallel(workers)(delayed(one)(*t) for t in jobs) for r in x])
    means = search.groupby(["stage","method","leaves","rate","trees"]).mae.mean()
    return {k:(int(g.idxmin()[2]),float(g.idxmin()[3]),int(g.idxmin()[4]))
            for k,g in means.groupby(level=[0,1])}, search


def daily_scores(v, p):
    y, p = v.y.to_numpy(float), np.asarray(p,float)
    assert np.isfinite(p).all()
    gap = agents(p,LOAD)-agents(y,LOAD)
    t = pd.DataFrame(dict(date=v.date.to_numpy(),mae=np.abs(p-y),bias=p-y,actual=y,within20=np.abs(p-y)<=.2*y,
                          within1=np.abs(gap)<=1,short=np.maximum(-gap,0),idle=np.maximum(gap,0)))
    return t.groupby("date").mean().reset_index()


def rosters(fit, val, best, setting):
    """Agents to book when being short costs k times as much as being idle. Buffered for every method."""
    need = agents(val.y,LOAD)
    rows = []
    for k in COSTS:
        q = k/(k+1)
        ratio = fit.y/fit.profile.clip(lower=FLOOR)
        plans = {"Profile":val.profile.to_numpy(),
                 "Profile + buffer":val.profile.to_numpy()*np.quantile(ratio,q),
                 "Model + quantile":staged(fit,val,best,*setting[:2],[setting[2]],q)[setting[2]]}
        for name,p in plans.items():
            gap = agents(p,LOAD)-need
            c = pd.DataFrame(dict(date=val.date.to_numpy(),cost=np.where(gap<0,-k*gap,gap),
                                  short=np.maximum(-gap,0),idle=np.maximum(gap,0)))
            rows.append(c.groupby("date").mean().reset_index().assign(ratio=k,plan=name))
    return pd.concat(rows)


def run(period="dev", methods=None, workers=6):
    out = DEST/period
    out.mkdir(parents=True,exist_ok=True)
    d, wet, skipped = frame(["dev"] if period=="dev" else ["dev","test"])
    print("days",d.date.nunique(),"mean rentals per shift",round(d.y.mean()),"skipped",skipped)
    parts = {k:(a,b) for k,a,b in outer(d,period)}
    methods = methods or list(SETS)
    settings, search = tune({k:a for k,(a,_) in parts.items()},methods,workers)
    def one(k, m):
        a,b = parts[k]
        p = rule(a,b,m) if m in RULES else linear(a,b) if m=="Linear" else \
            staged(a,b,m,*settings[k,m][:2],[settings[k,m][2]])[settings[k,m][2]]
        return k,m,p
    names = [m for m in ORDER if m not in SETS or m in methods]
    preds = Parallel(workers)(delayed(one)(k,m) for k in parts for m in names)
    daily = pd.concat([daily_scores(parts[k][1],p).assign(season=k,method=m) for k,m,p in preds])
    panel = pd.concat([parts[k][1].assign(season=k,**{m:p for kk,m,p in preds if kk==k}) for k in parts])
    info = d.groupby("date").workingday.first().to_frame().join(wet.rename("wet"))
    daily = daily.join(info,on="date")
    season = daily.groupby(["method","season"])[["mae","bias","actual","within20","within1","short","idle"]].mean()
    table = season.groupby("method").agg(["mean","std"]).loc[names]
    table.columns = ["_".join(c) for c in table.columns]
    best = table.mae_mean[[m for m in methods if m!="C"]].idxmin()
    plan = pd.concat(Parallel(workers)(delayed(lambda k:rosters(*parts[k],best,settings[k,best]).assign(season=k))(k)
                                       for k in parts))
    wide = daily.pivot(index="date",columns="method",values="mae")
    ix = blocks(len(wide),7,5000,np.random.default_rng(SEED))
    pairs = [("Profile",m) for m in names if m not in RULES]
    ladder = [m for m in SETS if m in methods]
    pairs += list(zip(ladder[:-1],ladder[1:]))+[("Linear",best)]
    gaps = []
    for a,b in pairs:
        g = wide[a]-wide[b]
        s = g.groupby(daily.groupby("date").season.first()).mean()
        gaps.append(dict(reference=a,method=b,**interval(g,ix),percent=100*g.mean()/wide[a].mean(),
                         seasons_better=int((s>0).sum()),seasons=len(s)))
    gaps = pd.DataFrame(gaps)
    money = []
    for k,g in plan.groupby("ratio"):
        c = g.pivot(index="date",columns="plan",values="cost")
        x = g.groupby("plan")[["cost","short","idle"]].mean()
        for ref in ["Profile","Profile + buffer"]:
            money.append(dict(ratio=k,reference=ref,reference_cost=x.cost[ref],model_cost=x.cost["Model + quantile"],
                              model_short=x.short["Model + quantile"],reference_short=x.short[ref],
                              **interval(c[ref]-c["Model + quantile"],ix)))
    money = pd.DataFrame(money).assign(percent=lambda t:100*t["mean"]/t.reference_cost)
    slices = pd.concat([daily.dropna(subset=[c]).groupby(["method",c]).mae.agg(["size","mean"]).reset_index()
                        .rename(columns={c:"value"}).assign(slice=c) for c in ["workingday","wet"]])
    keep = ["date","start","season","y","profile",*[m for m in names if m!="Profile"]]
    for n,t in dict(search=search,daily=daily,seasons=season.reset_index(),summary=table.reset_index(),paired=gaps,
                    rosters=plan,costs=money,slices=slices,predictions=panel[keep]).items():
        t.to_csv(out/(n+".csv"),index=False,float_format="%.6g",lineterminator="\n")
    pd.set_option("display.width",220,"display.max_columns",40)
    print(table.round(3).to_string())
    print(season.mae.unstack().loc[names].round(0).to_string())
    print(gaps.round(2).to_string(index=False))
    print(money.round(3).to_string(index=False))
    print(slices.pivot(index="method",columns=["slice","value"],values="mean").loc[names].round(1).to_string())
    print({k:v for k,v in settings.items() if k[1]==best})
    print("Best boosted:",best)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--period",choices=list(SEASONS),default="dev")
    p.add_argument("--workers",type=int,default=6)
    a = p.parse_args()
    run(a.period,workers=a.workers)
