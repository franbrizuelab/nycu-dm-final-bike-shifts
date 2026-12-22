"""How many agents does each of tomorrow's 15 shifts need? Development dates only.

Every number here comes from complete days before 2012-07-01. See STAFFING_PROTOCOL.md.
Run `python src/staffing.py` (UCI weather) and `python src/staffing.py --weather airport`.
"""
# experiment must be imported first: it pins the numeric libraries to one thread.
from experiment import (ROOT, OUT, FULL, RAW, CUT, HOURS, SEED, LEAVES, RULES,
                        load, features, folds, columns, rule)
from audit import blocks, interval
from features import menus
import argparse
import json
from itertools import product
from joblib import Parallel, delayed
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

DEST = OUT/"staffing"
ZONE = "America/New_York"
BOOSTED = ["A", "B", "C", "C-ratio", "C-ratio+rain"]
ORDER = ["Fixed", "Day type", "Last week", "Profile"] + BOOSTED
TREES = [100, 200]
GRID = list(product(LEAVES, [.03, .06, .12]))   # leaves, rate; each fit scores both tree counts
LOADS = [100, 200, 300]     # assumed rentals handled per agent and shift
MAIN = 200
FLOOR = 20.                 # rentals; keeps the ratio target finite on very quiet shifts
RELEASE = pd.Timedelta(hours=4)     # typical MOS release lag, see data/README.md


def rain(d, table):
    """Mean 6h rain probability over the two service hours, from the previous 12 UTC run."""
    f = table.set_index(["runtime","ftime"]).p06
    assert f.index.is_unique
    def utc(local):
        return local.dt.tz_localize(ZONE).dt.tz_convert("UTC").dt.tz_localize(None)
    run = d.date-pd.Timedelta(hours=12)
    night = utc(d.date-pd.Timedelta(hours=2))
    assert (run+RELEASE < night).all(), "Forecast not out by 22:00"
    parts = []
    for h in (0,1):
        end = utc(d.date+pd.to_timedelta(d.start+h,unit="h")).dt.floor("6h")+pd.Timedelta(hours=6)
        parts.append(f.reindex(pd.MultiIndex.from_arrays([run,end])).to_numpy())
    p = (parts[0]+parts[1])/2
    assert np.isfinite(p).all() and ((p>=0)&(p<=100)).all(), "Missing rain forecast"
    return p


def frame(weather="uci"):
    if weather == "uci":
        d = features(load())
    else:
        from check_2014 import training
        d = training()
    table = pd.read_csv(ROOT/"data/kdca_p06.csv",parse_dates=["runtime","ftime"])
    d["rain"] = rain(d,table)
    assert d.date.max() < pd.Timestamp(CUT) and d.date.nunique() == 516
    return d


def inputs(fit, method):
    if method.startswith("C-ratio"):
        return FULL + (["rain"] if method.endswith("rain") else [])
    return columns(fit,method)


def staged(fit, val, method, leaves, rate, trees):
    """Forecasts after each tree count in `trees`. Boosting is sequential, without subsampling or
    early stopping, so the first 100 trees of a 200-tree fit equal a separate 100-tree fit.
    Squared loss in rentals for every model. Ratio models learn y/profile, weight profile^2."""
    cols = inputs(fit,method)
    m = HistGradientBoostingRegressor(
        max_leaf_nodes=leaves, max_iter=max(trees), learning_rate=rate, loss="squared_error",
        min_samples_leaf=20, l2_regularization=1., early_stopping=False, random_state=SEED)
    if method.startswith("C-ratio"):
        base = fit.profile.clip(lower=FLOOR)
        w = base**2
        # Mean weight 1 keeps l2_regularization comparable with the count models.
        m.fit(fit[cols],fit.y/base,sample_weight=w/w.mean())
        scale = val.profile.clip(lower=FLOOR).to_numpy()
    else:
        m.fit(fit[cols],fit.y)
        scale = 1.
    return {t:p*scale for t,p in enumerate(m.staged_predict(val[cols]),1) if t in trees}


def predict(fit, val, method, setting):
    leaves, rate, trees = setting
    return staged(fit,val,method,leaves,rate,[trees])[trees]


def agents(rentals, load_per_agent):
    return np.ceil(np.maximum(np.asarray(rentals,float),0)/load_per_agent)


def scores(d, pred):
    """One row per day, averaged over its 15 shifts."""
    y, p = d.y.to_numpy(float), np.asarray(pred,float)
    assert np.isfinite(p).all() and len(p) == len(y)
    cols = {"mae":np.abs(p-y), "bias":p-y, "within20":np.abs(p-y) <= .2*y}
    for k in LOADS:
        gap = agents(p,k)-agents(y,k)
        cols |= {f"within1_{k}":np.abs(gap)<=1, f"short_{k}":np.maximum(-gap,0),
                 f"idle_{k}":np.maximum(gap,0)}
    out = pd.DataFrame({c:menus(d,v).mean(axis=1) for c,v in cols.items()})
    out.insert(0,"date",d.date.unique())
    return out


def tune(jobs, workers):
    """jobs: {stage: training frame}. Lowest mean inner MAE; ties go to the smaller setting."""
    tasks = [(stage,j,fit,val,m,s) for stage,d in jobs.items()
             for j,(fit,val) in enumerate(folds(d,"inner"),1) for m in BOOSTED for s in GRID]
    def one(stage, j, fit, val, m, s):
        return [dict(outer=stage,inner=j,method=m,leaves=s[0],rate=s[1],trees=t,
                     mae=np.abs(p-val.y.to_numpy()).mean(),
                     fit_end=fit.date.max(),val_start=val.date.min(),val_end=val.date.max())
                for t,p in staged(fit,val,m,*s,TREES).items()]
    done = Parallel(n_jobs=workers)(delayed(one)(*t) for t in tasks)
    search = pd.DataFrame([row for part in done for row in part])
    means = search.groupby(["outer","method","leaves","rate","trees"]).mae.mean()
    best = {k:g.idxmin()[2:] for k,g in means.groupby(level=[0,1])}
    return {k:(int(a),float(b),int(c)) for k,(a,b,c) in best.items()}, search


def wet_days():
    """Realised weather, for reporting only. Same definition as src/audit.py."""
    raw = load()
    wx = raw[raw.hr.between(6,21)].pivot(index="dteday",columns="hr",values="weathersit")
    return (wx>=3).any(axis=1)


def paired(daily):
    wide = daily.pivot(index="date",columns="method",values="mae")
    fold = daily.groupby("date").fold.first()
    ix = blocks(len(wide),7,5000,np.random.default_rng(SEED))
    rows = []
    pairs = [(r,m) for r in ["Profile","A"] for m in BOOSTED if m != r]
    # Two attribution steps: what the ratio target adds, then what the rain forecast adds.
    for ref,m in pairs+[("C","C-ratio"),("C-ratio","C-ratio+rain")]:
        gap = wide[ref]-wide[m]
        f = gap.groupby(fold).mean()
        rows.append(dict(reference=ref,method=m,**interval(gap,ix),fold_sd=f.std(),
                         folds_better=int((f>0).sum()),**{f"f{k}":v for k,v in f.items()}))
    return pd.DataFrame(rows)


def growth(panel, fits):
    """Does C fall short exactly where recent volume exceeds anything it was trained on?"""
    d = panel.copy()
    d["beyond"] = d.scale > d.fold.map({k:f.scale.max() for k,f in fits.items()})
    rows = []
    for scope,g in [*((f"fold {k}",g) for k,g in d.groupby("fold")),
                    ("volume beyond training",d[d.beyond]),("volume within training",d[~d.beyond]),
                    ("all",d)]:
        row = dict(scope=scope,days=g.date.nunique(),beyond=g.beyond.mean(),actual=g.y.mean())
        for m in ["Profile","A","B","C","C-ratio"]:
            row |= {f"bias {m}":(g[m]-g.y).mean(), f"mae {m}":(g[m]-g.y).abs().mean()}
        rows.append(row)
    return pd.DataFrame(rows)


def develop(weather="uci", workers=-1):
    out = DEST if weather == "uci" else DEST/"airport"
    out.mkdir(parents=True,exist_ok=True)
    d = frame(weather)
    outer = {str(k):x for k,x in enumerate(folds(d,"outer"),1)}
    settings, search = tune({k:fit for k,(fit,_) in outer.items()} | {"refit":d}, workers)
    daily, panels, chosen = [], [], []
    for k,(fit,val) in outer.items():
        p = {}
        for m in ORDER:
            p[m] = rule(fit,val,m) if m in RULES else predict(fit,val,m,settings[k,m])
            daily.append(scores(val,p[m]).assign(method=m,fold=int(k)))
        panels.append(val.assign(fold=int(k),**p))
    for (k,m),s in settings.items():
        fit = d if k == "refit" else outer[k][0]
        chosen.append(dict(outer=k,method=m,leaves=s[0],rate=s[1],trees=s[2],
                           columns=" ".join(inputs(fit,m)) if m == "B" else ""))
    daily, panel = pd.concat(daily,ignore_index=True), pd.concat(panels,ignore_index=True)
    days = panel.groupby("date")[["workingday"]].first().join(wet_days().rename("wet"))
    daily = daily.join(days,on="date")
    metrics = [c for c in daily if c not in ["date","method","fold","workingday","wet"]]
    by_fold = daily.groupby(["method","fold"])[metrics].mean()
    summary = by_fold.groupby("method").agg(["mean","std"]).loc[ORDER]
    slices = pd.concat([daily.groupby(["method",c]).mae.agg(["size","mean"]).reset_index()
                        .rename(columns={c:"value","size":"days","mean":"mae"}).assign(slice=c)
                        for c in ["workingday","wet"]],ignore_index=True)
    pairs = paired(daily)
    grow = growth(panel,{int(k):fit for k,(fit,_) in outer.items()})
    summary.columns = ["_".join(c) for c in summary.columns]
    for name,table in dict(search=search,settings=pd.DataFrame(chosen),daily=daily,predictions=panel,
                           folds=by_fold.reset_index(),summary=summary.reset_index(),paired=pairs,
                           slices=slices,growth=grow).items():
        table.to_csv(out/(name+".csv"),index=False,float_format="%.6g",lineterminator="\n")
    leader = summary.mae_mean.idxmin()
    model = summary.mae_mean[BOOSTED].idxmin()
    (out/"choice.json").write_text(json.dumps(dict(
        weather=weather,leader=leader,best_boosted=model,floor=FLOOR,rentals_per_agent=MAIN,
        setting=dict(zip(["leaves","rate","trees"],settings["refit",model])),
        columns=inputs(d,model)),indent=2)+"\n")
    pd.set_option("display.width",220,"display.max_columns",40)
    print(summary[[c for c in summary if "_std" not in c]].round(3).to_string())
    print(by_fold.mae.unstack().loc[ORDER].assign(sd=summary.mae_std).round(1).to_string())
    print(pd.DataFrame(chosen).pivot(index="method",columns="outer",values=["leaves","rate","trees"]).to_string())
    print(pairs.round(2).to_string(index=False))
    print(slices.pivot(index="method",columns=["slice","value"],values="mae").loc[ORDER].round(1).to_string())
    print(slices[slices.method.eq("Profile")].to_string(index=False))
    print(grow.round(2).to_string(index=False))
    print("Leader:",leader,"| best boosted:",model)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weather",choices=["uci","airport"],default="uci")
    p.add_argument("--workers",type=int,default=-1,help="parallel processes (default: all cores)")
    a = p.parse_args()
    develop(a.weather,a.workers)
