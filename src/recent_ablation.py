"""Raw, top-k and engineered inputs under one protocol. Added after the test, so it chooses nothing."""
from recent import (DEST, SETS, SHIFT_WX, RAW, GRID, TREES, SEED, FLOOR, HistGradientBoostingRegressor, Parallel,
                    delayed, blocks, daily_scores, interval, frame, outer, inner, np, pd)
import argparse

ALL = SETS["+recent"]
A = RAW+SHIFT_WX
K = len(A)
TARGETS = ["direct","relative"]
MODELS = [(s,t) for t in TARGETS for s in "ABC"]


def columns(fit, which, target):
    if which != "B":
        return {"A":A,"C":ALL}[which]
    y = fit.y if target=="direct" else fit.y/fit.profile.clip(lower=FLOOR)
    r = fit[ALL].corrwith(y,method="spearman").abs()
    return list(r.sort_values(ascending=False,kind="stable").index[:K])


def staged(fit, val, which, target, leaves, rate, trees):
    cols = columns(fit,which,target)
    m = HistGradientBoostingRegressor(loss="squared_error",max_leaf_nodes=leaves,max_iter=max(trees),learning_rate=rate,
                                      min_samples_leaf=20,l2_regularization=1.,early_stopping=False,random_state=SEED)
    scale = 1.
    if target == "direct":
        m.fit(fit[cols],fit.y)
    else:
        base = fit.profile.clip(lower=FLOOR)
        m.fit(fit[cols],fit.y/base,sample_weight=base**2/(base**2).mean())
        scale = val.profile.clip(lower=FLOOR).to_numpy()
    return {t:p*scale for t,p in enumerate(m.staged_predict(val[cols]),1) if t in trees}, cols


def raw_scores(period):
    """All metrics for the strong baseline (set A, direct), refitted from its saved settings."""
    out = DEST/"ablation"/period
    d, _, _ = frame(["dev"] if period=="dev" else ["dev","test"])
    chosen = pd.read_csv(out/"settings.csv").query("set=='A' and target=='direct'").set_index("season")
    rows = []
    for k,a,b in outer(d,period):
        c = chosen.loc[k]
        p,_ = staged(a,b,"A","direct",int(c.leaves),float(c.rate),[int(c.trees)])
        rows.append(daily_scores(b,p[int(c.trees)]).assign(season=k))
    t = pd.concat(rows)
    old = pd.read_csv(out/"daily.csv",parse_dates=["date"]).query("set=='A' and target=='direct'").set_index("date").mae
    np.testing.assert_allclose(t.set_index("date").mae,old.reindex(t.date),rtol=1e-4)
    t = t.groupby("season")[["mae","within20","within1","short","idle"]].mean().reset_index()
    t.to_csv(out/"raw.csv",index=False,float_format="%.6g",lineterminator="\n")
    print(t.round(3).to_string(index=False))


def main(period, workers):
    out = DEST/"ablation"/period
    out.mkdir(parents=True,exist_ok=True)
    d, wet, _ = frame(["dev"] if period=="dev" else ["dev","test"])
    parts = {k:(a,b) for k,a,b in outer(d,period)}
    # The final model was already tuned in the main study with this same search.
    new = [m for m in MODELS if m!=("C","relative")]
    def search(k,j,a,b,w,t,s):
        p,_ = staged(a,b,w,t,*s,TREES)
        return [dict(stage=k,inner=j,set=w,target=t,leaves=s[0],rate=s[1],trees=n,mae=np.abs(v-b.y.to_numpy()).mean())
                for n,v in p.items()]
    jobs = [(k,j,a,b,w,t,s) for k,(fit,_) in parts.items() for j,(a,b) in enumerate(inner(fit),1)
            for w,t in new for s in GRID]
    grid = pd.DataFrame([r for x in Parallel(workers)(delayed(search)(*j) for j in jobs) for r in x])
    old = pd.read_csv(DEST/period/"search.csv").query("method=='+recent'").assign(set="C",target="relative")
    grid = pd.concat([grid,old[grid.columns]])
    means = grid.groupby(["stage","set","target","leaves","rate","trees"]).mae.mean()
    def score(k,w,t):
        a,b = parts[k]
        leaves,rate,trees = means[k,w,t].idxmin()
        p,cols = staged(a,b,w,t,int(leaves),float(rate),[int(trees)])
        return pd.DataFrame(dict(date=b.date.to_numpy(),start=b.start.to_numpy(),y=b.y.to_numpy(),p=p[int(trees)],
                                 season=k,set=w,target=t)), dict(season=k,set=w,target=t,leaves=leaves,rate=rate,
                                                                 trees=trees,fields=" ".join(cols))
    got = Parallel(workers)(delayed(score)(k,w,t) for k in parts for w,t in MODELS)
    pred = pd.concat([x for x,_ in got])
    final = pd.read_csv(DEST/period/"predictions.csv",parse_dates=["date"]).set_index(["date","start"])["+recent"]
    mine = pred[(pred.set=="C")&(pred.target=="relative")].set_index(["date","start"]).p
    np.testing.assert_allclose(mine,final.reindex(mine.index),rtol=1e-4)      # same model as the main study
    pred["mae"] = (pred.p-pred.y).abs()
    daily = pred.groupby(["set","target","season","date"]).mae.mean().reset_index()
    daily["workingday"] = daily.date.map(d.groupby("date").workingday.first())
    daily["wet"] = daily.date.map(wet)
    season = daily.groupby(["set","target","season"]).mae.mean()
    table = season.groupby(level=[0,1]).agg(["mean","std"])
    wide = daily.pivot(index="date",columns=["set","target"],values="mae")
    info = daily.drop_duplicates("date").set_index("date").reindex(wide.index)
    ix = blocks(len(wide),7,5000,np.random.default_rng(SEED))
    gaps = []
    for x,y in [((s,t),("C",t)) for t in TARGETS for s in "AB"]+[(("A","direct"),("C","relative")),
                                                               (("C","direct"),("C","relative"))]:
        g = wide[x]-wide[y]
        s = g.groupby(info.season).mean()
        gaps.append(dict(reference="/".join(x),method="/".join(y),**interval(g,ix),percent=100*g.mean()/wide[x].mean(),
                         season_sd=s.std(),seasons_better=int((s>0).sum()),seasons=len(s)))
    gaps = pd.DataFrame(gaps)
    slices = pd.concat([daily.dropna(subset=[c]).groupby(["set","target",c]).mae.agg(["size","mean"]).reset_index()
                        .rename(columns={c:"value"}).assign(slice=c) for c in ["workingday","wet"]])
    for n,t in dict(search=grid,settings=pd.DataFrame([x for _,x in got]),daily=daily,seasons=season.reset_index(),
                    summary=table.reset_index(),paired=gaps,slices=slices).items():
        t.to_csv(out/(n+".csv"),index=False,float_format="%.6g",lineterminator="\n")
    pd.set_option("display.width",200)
    print(period,"\n",table.round(1).to_string(),"\n",gaps.round(1).to_string(index=False),"\n",
          slices.pivot(index=["set","target"],columns=["slice","value"],values="mean").round(0).to_string(),flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--period",choices=["dev","test"],default="dev")
    p.add_argument("--workers",type=int,default=6)
    p.add_argument("--raw-only",action="store_true",help="only refit the raw baseline from saved settings")
    a = p.parse_args()
    if not a.raw_only:
        main(a.period,a.workers)
    raw_scores(a.period)
