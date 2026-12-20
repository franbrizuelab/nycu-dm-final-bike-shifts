"""Additional development-only model comparisons. No DC test rows enter a fit."""
from experiment import (OUT, LEAVES, SEED, FULL, CUT, METRICS, load, features, folds,
                        train, scores, evaluate, rule)
from transfer import seoul_frame, CUT_SEOUL
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor
import numpy as np
import pandas as pd


def xgb_score(fit, val, leaves):
    assert fit.date.max() < val.date.min() and val.date.max() < pd.Timestamp(CUT)
    model = XGBRegressor(n_estimators=100, learning_rate=.06, tree_method="hist",
                         grow_policy="lossguide", max_depth=0, max_leaves=leaves,
                         min_child_weight=20, reg_lambda=1., max_bin=255,
                         objective="reg:squarederror", random_state=SEED, n_jobs=1)
    model.fit(fit[FULL], fit.y)
    return scores(val, model.predict(val[FULL]))


def compare():
    dev = features(load())
    assert dev.date.nunique() == 516 and dev.date.max() < pd.Timestamp(CUT)
    prior = pd.read_csv(OUT/"cv.csv").set_index(["fold","method"])
    tuning, daily = [], []
    for k,(prefix,outer) in enumerate(folds(dev,"outer"),1):
        opts = []
        for limit in LEAVES:
            errors = []
            for j,(a,b) in enumerate(folds(prefix,"inner"),1):
                m = xgb_score(a,b,limit)
                errors.append(m.regret.mean())
                tuning.append(dict(fold=k,inner=j,train_to=a.date.max(),valid_from=b.date.min(),
                                   valid_to=b.date.max(),outer_from=outer.date.min(),
                                   leaves=limit,**m[METRICS].mean()))
            opts.append((np.mean(errors),limit))
        limit = min(opts)[1]
        x = xgb_score(prefix,outer,limit).assign(fold=k,method="XGB",leaves=limit)
        previous = prior.loc[k]
        settings = previous.leaves.dropna().astype(int).to_dict()
        panel,_,_ = evaluate(prefix,outer,settings)
        np.testing.assert_allclose(panel.groupby("method")[METRICS].mean().sort_index(),
                                   previous[METRICS].sort_index(),atol=1.e-8)
        daily.extend([panel.assign(fold=k,leaves=panel.method.map(settings)),x])
    a = pd.concat(daily,ignore_index=True)
    a.to_csv(OUT/"development_daily.csv",index=False)
    pd.DataFrame(tuning).to_csv(OUT/"xgb_tuning.csv",index=False)
    agg = a.groupby(["method","fold"])[METRICS].mean()
    print(agg.loc["XGB"])
    print(agg.groupby("method").agg(["mean","std"]).round(3).to_string())
    agg.to_csv(OUT/"development_scores.csv")
    gaps=[]
    for ref in ("Day type","A","B","A+week","XGB"):
        for outcome in ["regret","mae"]:
            diff=agg.loc[ref,outcome]-agg.loc["C",outcome]
            gaps.append(dict(reference=ref,metric=outcome,**{f"f{i}":v for i,v in diff.items()},
                             mean=diff.mean(),sd=diff.std()))
    g=pd.DataFrame(gaps)
    print(g.round(3).to_string(index=False))
    g.to_csv(OUT/"development_deltas.csv",index=False)


def seoul_check():
    d=seoul_frame()
    d=d[d.date<CUT_SEOUL]
    dates=d.date.sort_values().unique()
    assert len(dates)==244
    rows=[]
    for k,(i,j) in enumerate(TimeSeriesSplit(n_splits=4,test_size=35).split(dates),1):
        a,b=d[d.date.isin(dates[i])],d[d.date.isin(dates[j])]
        assert a.date.max()<b.date.min() and b.date.max()<pd.Timestamp(CUT_SEOUL)
        m=train(a,FULL,4)
        r=scores(b,rule(a,b,"Day type"))
        c=scores(b,m.predict(b[FULL]))
        rows.append(dict(fold=k,fit=len(i),training_end=a.date.max(),valid_from=b.date.min(),
                         valid_to=b.date.max(),days=len(j),C=c.regret.mean(),day_type=r.regret.mean(),
                         gain=(r.regret-c.regret).mean()))
    v=pd.DataFrame(rows)
    v.to_csv(OUT/"seoul_stability.csv",index=False)
    print(v.to_string(index=False, float_format="%.2f"))
    print("Seoul gain across development folds",v.gain.mean(),v.gain.std())


if __name__=="__main__":
    compare()
    seoul_check()
