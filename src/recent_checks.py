"""Exploratory checks added after reviewer feedback (rules: second addendum of STAFFING_PROTOCOL.md). They choose nothing."""
from recent import (DEST, SETS, FLOOR, LOAD, SEED, SHIFT_WX, Parallel, agents, blocks, daily_scores, delayed, frame, inner,
                    interval, make_column_transformer, make_pipeline, np, outer, pd, product, OneHotEncoder, StandardScaler,
                    staged, ROOT)
from scipy import stats
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import PoissonRegressor
import argparse

OUT = DEST/"checks"
ALL = SETS["+recent"]
BEST = "+recent"
FAMILY = {"Forest":list(product([5,20],[1/3,1.])),"Poisson":[(1e-4,),(1e-2,),(1.,)]}
LOADS, RATIOS = [100,150,200,300,400], [1,2,3,5,10]


def save(name, t):
    OUT.mkdir(parents=True,exist_ok=True)
    t.to_csv(OUT/(name+".csv"),index=False,float_format="%.6g",lineterminator="\n")
    print("\n==",name,"\n",t.round(3).to_string(index=False),flush=True)


def family(fit, val, kind, s):
    base, scale = (x.profile.clip(lower=FLOOR) for x in (fit,val))
    if kind == "Forest":
        m = RandomForestRegressor(300,min_samples_leaf=s[0],max_features=s[1],random_state=SEED,n_jobs=1)
        fill = fit[ALL].median()
        m.fit(fit[ALL].fillna(fill),fit.y/base,sample_weight=base**2/(base**2).mean())
        return m.predict(val[ALL].fillna(fill))*scale.to_numpy()
    fill = fit[ALL].median()
    def prep(x, b):
        return x[ALL].fillna(fill).assign(logp=np.log(b),cell=x.start*2+x.workingday)
    m = make_pipeline(make_column_transformer((StandardScaler(),ALL+["logp"]),
                                              (OneHotEncoder(handle_unknown="ignore"),["cell","weekday","mnth"])),
                      PoissonRegressor(alpha=s[0],max_iter=2000))
    mean = fit.y.mean()
    m.fit(prep(fit,base),fit.y/mean)
    return m.predict(prep(val,scale))*mean


def families(parts, period, workers):
    jobs = [(k,j,a,b,f,s) for k,(fit,_) in parts.items() for j,(a,b) in enumerate(inner(fit),1) for f in FAMILY for s in FAMILY[f]]
    one = lambda k,j,a,b,f,s: dict(season=k,inner=j,method=f,setting=str(s),mae=np.abs(family(a,b,f,s)-b.y.to_numpy()).mean())
    g = pd.DataFrame(Parallel(workers)(delayed(one)(*j) for j in jobs))
    pick = g.groupby(["season","method","setting"]).mae.mean()
    def score(k,f):
        s = pick[k,f].idxmin()
        a,b = parts[k]
        return daily_scores(b,family(a,b,f,next(x for x in FAMILY[f] if str(x)==s))).assign(season=k,method=f,setting=s)
    t = pd.concat(Parallel(workers)(delayed(score)(k,f) for k in parts for f in FAMILY))
    t.to_csv(OUT/f"family_daily_{period}.csv",index=False,float_format="%.6g",lineterminator="\n")
    save(f"family_{period}",t.groupby(["method","season","setting"])[["mae","within20","within1","short","idle"]].mean().reset_index())


def bigger_grid(parts, workers):
    trees = [200,400,800]
    grid = list(product([16,32,64],[.05,.1]))
    jobs = [(k,a,b,s) for k,(fit,_) in parts.items() for a,b in inner(fit) for s in grid]
    one = lambda k,a,b,s: [dict(season=k,leaves=s[0],rate=s[1],trees=t,mae=np.abs(p-b.y.to_numpy()).mean())
                           for t,p in staged(a,b,BEST,*s,trees).items()]
    g = pd.DataFrame([r for x in Parallel(workers)(delayed(one)(*j) for j in jobs) for r in x])
    pick = g.groupby(["season","leaves","rate","trees"]).mae.mean()
    def score(k):
        l,r,t = pick[k].idxmin()
        a,b = parts[k]
        return dict(season=k,leaves=l,rate=r,trees=t,mae=daily_scores(b,staged(a,b,BEST,int(l),r,[int(t)])[int(t)]).mae.mean())
    save("bigger_grid",pd.DataFrame(Parallel(workers)(delayed(score)(k) for k in parts)))


def chosen(period):
    s = pd.read_csv(DEST/period/"search.csv").groupby(["method","stage","leaves","rate","trees"]).mae.mean()
    return lambda m, k: (lambda x:(int(x[0]),float(x[1]),int(x[2])))(s[m,k].idxmin())


def assumed(parts, workers):
    pick = chosen("test")
    def plans(k, r):
        a,b = parts[k]
        q, (l,e,t) = r/(r+1), pick(BEST,k)
        ratio = a.y/a.profile.clip(lower=FLOOR)
        return pd.DataFrame(dict(date=b.date,y=b.y,ratio=r,buffer=b.profile*np.quantile(ratio,q),model=staged(a,b,BEST,l,e,[t],q)[t]))
    plan = pd.concat(Parallel(workers)(delayed(plans)(k,r) for k in parts for r in RATIOS))
    point = pd.read_csv(DEST/"test/predictions.csv",parse_dates=["date"])
    ix = blocks(point.date.nunique(),7,5000,np.random.default_rng(SEED))
    def off(y,p,load):
        return (agents(p,load)-agents(y,load)).astype(float)
    rows = []
    for n in LOADS:
        a,b = off(point.y,point.profile,n), off(point.y,point[BEST],n)
        day = lambda v: pd.Series(np.asarray(v,float)).groupby(point.date.to_numpy()).mean()
        g = interval(day(np.abs(a)-np.abs(b)),ix)
        r = dict(load=n,off_profile=np.abs(a).mean(),off_model=np.abs(b).mean(),saved=g["mean"],low=g["low"],high=g["high"],
                 within1_profile=(np.abs(a)<=1).mean(),within1_model=(np.abs(b)<=1).mean())
        rows.append(r)
    save("load_point",pd.DataFrame(rows))
    rows = []
    for n,r in product(LOADS,RATIOS):
        g = plan[plan.ratio==r]
        cost = {}
        for c in ["buffer","model"]:
            e = off(g.y,g[c],n)
            cost[c] = pd.Series(np.where(e<0,-r*e,e)).groupby(g.date.to_numpy()).mean()
        i = interval(cost["buffer"]-cost["model"],ix)
        rows.append(dict(load=n,ratio=r,buffer=cost["buffer"].mean(),model=cost["model"].mean(),**i,
                         percent=100*i["mean"]/cost["buffer"].mean()))
    save("load_cost",pd.DataFrame(rows))


def dm(g, lags=7):
    """Diebold-Mariano on daily loss differences, Newey-West variance, Harvey correction."""
    g = np.asarray(g,float); n = len(g); c = g-g.mean()
    v = c@c/n+2*sum((1-j/(lags+1))*(c[j:]@c[:-j])/n for j in range(1,lags+1))
    h = lags+1
    stat = g.mean()/np.sqrt(v/n)*np.sqrt((n+1-2*h+h*(h-1)/n)/n)
    return stat, 2*stats.t.sf(abs(stat),n-1)


def tests():
    rows, cuts, seasons = [], [], []
    for p in ["dev","test"]:
        main = pd.read_csv(DEST/p/"daily.csv",parse_dates=["date"]).pivot(index="date",columns="method",values="mae")
        ab = pd.read_csv(DEST/"ablation"/p/"daily.csv",parse_dates=["date"])
        info = ab.drop_duplicates("date").set_index("date")
        for (s,t),g in ab.groupby(["set","target"]):
            main[f"{s}/{t}"] = g.set_index("date").mae
        fam = pd.read_csv(OUT/f"family_daily_{p}.csv",parse_dates=["date"])
        for f,g in fam.groupby("method"):
            main[f] = g.set_index("date").mae
        assert not main.isna().any(axis=None)
        ix = blocks(len(main),7,5000,np.random.default_rng(SEED))
        season = info.season.reindex(main.index)
        pairs = [("Profile",BEST),("Linear",BEST),("A/direct",BEST),("Forest",BEST),("Poisson",BEST),("A/direct","C/direct"),
                 ("B/direct","C/direct"),("A/relative","C/relative"),("B/relative","C/relative")]
        got = []
        for a,b in pairs:
            g = main[a]-main[b]
            stat,pv = dm(g)
            by = g.groupby(season).mean()
            got.append(dict(period=p,reference=a,method=b,**interval(g,ix),dm=stat,p=pv,won=int((by>0).sum()),seasons=len(by)))
            seasons += [dict(period=p,season=k,reference=a,method=b,gain=v) for k,v in by.items()]
        got = pd.DataFrame(got)
        o = got.p[1:].sort_values()                       # Holm over the exploratory pairs
        got.loc[o.index,"holm"] = np.minimum(1,np.maximum.accumulate(o.to_numpy()*np.arange(len(o),0,-1)))
        rows.append(got)
        for n in (7,14,28):
            i = blocks(len(main),n,5000,np.random.default_rng(SEED))
            g = main.Profile-main[BEST]
            cuts.append(dict(period=p,kind="block length",value=n,pair="Profile-final",size=len(g),**interval(g,i)))
        g = main.Profile-main[BEST]
        for lag in (1,2,3,7,14):
            cuts.append(dict(period=p,kind="autocorrelation",value=lag,pair="Profile-final",size=len(g),mean=g.autocorr(lag)))
        for c,v in product(["workingday","wet"],[1,0]):
            keep = np.flatnonzero(info[c].reindex(main.index).eq(v))
            hit = [i[np.isin(i,keep)] for i in ix]        # resample whole weeks, then keep the slice
            for a,b in pairs:
                g = (main[a]-main[b]).to_numpy()
                m = np.array([g[h].mean() for h in hit])
                lo,hi = np.quantile(m,[.025,.975])
                cuts.append(dict(period=p,kind=c,value=v,pair=f"{a}-{b}",size=len(keep),mean=g[keep].mean(),low=lo,high=hi))
    save("tests",pd.concat(rows)); save("slices",pd.DataFrame(cuts)); save("season_gains",pd.DataFrame(seasons))


def one_shift():
    """The first study's decision, replayed on the new data: cover the busiest shift only."""
    rows = []
    for p in ["dev","test"]:
        g = pd.read_csv(DEST/p/"predictions.csv")
        y = g.pivot(index="date",columns="start",values="y")
        got = {m:pd.Series(y.to_numpy()[np.arange(len(y)),g.pivot(index="date",columns="start",values=c).to_numpy().argmax(axis=1)],y.index)
               for m,c in {"Fixed rule":"Day type","Profile":"profile","Linear":"Linear","Final":BEST}.items()}
        best = y.max(axis=1)
        ix = blocks(len(y),7,5000,np.random.default_rng(SEED))
        for m,v in got.items():
            rows.append(dict(period=p,method=m,covered=v.mean(),share=100*v.sum()/best.sum(),same_as_rule=(v==got["Fixed rule"]).mean(),
                             **{"gain_"+k:x for k,x in interval(v-got["Fixed rule"],ix).items()}))
    save("one_shift",pd.DataFrame(rows))


def r2():
    rows = []
    for p in ["dev","test"]:
        g = pd.read_csv(DEST/p/"predictions.csv")
        for m in ["profile","Linear",BEST]:
            rows.append(dict(period=p,method=m,r2=1-((g.y-g[m])**2).sum()/((g.y-g.y.mean())**2).sum()))
    save("r2",pd.DataFrame(rows))


def reversal(d, parts, workers):
    """Why did Change help on validation and not on the test year?"""
    wx = pd.concat([pd.read_csv(ROOT/f"data/recent_{p}_weather.csv",parse_dates=["local"]) for p in ["dev","test"]]).set_index("local")
    hour = lambda c, k: wx[c].reindex(d.date+pd.to_timedelta(d.start+k,unit="h")).to_numpy()
    seen = np.nanmean([hour("tmpf",0),hour("tmpf",1)],axis=0)
    rain = pd.DataFrame(dict(date=d.date,wet=(hour("precip",0)>0)|(hour("precip",1)>0)))
    t = pd.DataFrame(dict(date=d.date,temp_error=np.abs(d.f_tmp-seen),rain_brier=(d.f_p06/100-rain.wet)**2,
                          abs_change=d.d_tmp.abs(),rain_change=d.d_p06.abs()))
    s = pd.concat([pd.read_csv(DEST/p/"seasons.csv").assign(period=p) for p in ["dev","test"]])
    w = s.pivot(index="season",columns="method",values="mae")
    edges = pd.to_datetime(w.index)
    t["season"] = [w.index[i] if i>=0 else None for i in np.searchsorted(edges,t.date,side="right")-1]
    t = t[t.season.notna()].groupby("season")[["temp_error","rain_brier","abs_change","rain_change"]].mean()
    t["change_gain"], t["period"] = w["+forecast"]-w["+anomaly"], s.drop_duplicates("season").set_index("season").period
    t["train_days"] = [int((d.date.drop_duplicates()<e).sum()) for e in edges]
    save("forecast_quality",t.reset_index())
    pick = chosen("test")
    def one(k, n, m):
        a,b = parts[k]
        a = a[a.date>=b.date.min()-pd.Timedelta(days=n)] if n else a
        l,r,tr = pick(m,k)
        return daily_scores(b,staged(a,b,m,l,r,[tr])[tr]).assign(season=k,history=n or 9999,method=m)
    g = pd.concat(Parallel(workers)(delayed(one)(k,n,m) for k in parts for n in (365,730,1095,0) for m in ("+forecast","+anomaly")))
    rows = []
    for n,x in g.groupby("history"):
        w = x.pivot(index="date",columns="method",values="mae")
        ix = blocks(len(w),7,5000,np.random.default_rng(SEED))
        rows.append(dict(history=n,weather=w["+forecast"].mean(),change=w["+anomaly"].mean(),**interval(w["+forecast"]-w["+anomaly"],ix)))
    save("history_length",pd.DataFrame(rows))


if __name__ == "__main__":
    q = argparse.ArgumentParser(description=__doc__)
    q.add_argument("part",choices=["families-dev","families-test","grid","assumed","reversal","tests"])
    q.add_argument("--workers",type=int,default=6)
    a = q.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if a.part == "tests":
        tests(); r2(); one_shift()
    else:
        dev = a.part in ["families-dev","grid"]
        d,_,_ = frame(["dev"] if dev else ["dev","test"])
        parts = {k:(x,y) for k,x,y in outer(d,"dev" if dev else "test")}
        {"families-dev":lambda:families(parts,"dev",a.workers),"families-test":lambda:families(parts,"test",a.workers),
         "grid":lambda:bigger_grid(parts,a.workers),"assumed":lambda:assumed(parts,a.workers),
         "reversal":lambda:reversal(d,parts,a.workers)}[a.part]()
