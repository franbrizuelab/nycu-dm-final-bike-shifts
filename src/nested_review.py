"""Re-estimate sensitivity choices strictly inside each development training prefix."""
from experiment import (OUT, FULL, RAW, LEAVES, CUT, SEED, METRICS, folds, load,
                        features, scores, HistGradientBoostingRegressor)
from features import ADDED
import pandas as pd
import numpy as np

# Family and configuration order break ties after the leaf cap.
GRIDS = {
    "C": [("default",{})] + [(f"{a}={v}",{a:v}) for a,values in [
        ("learning_rate",[.03,.12]),("max_iter",[50,200]),
        ("min_samples_leaf",[10,40]),("l2_regularization",[0.,2.])] for v in values],
    "B": [(f"k={k}",{"k":k}) for k in (4,2,8)],
    "A": [("raw",{})], "H11": [("history",{})]
}


def evaluate(fit, val, family, name, options, leaves):
    assert fit.date.max() < val.date.min() and val.date.max() < pd.Timestamp(CUT)
    options = options.copy()
    if family=="B":
        rank = fit[FULL+["y"]].corr(method="spearman").y.drop("y").abs()
        cols = rank.sort_values(ascending=False,kind="stable").index[:options.pop("k")].tolist()
    else:
        cols = {"C":FULL,"H11":RAW[:7]+ADDED,"A":RAW}[family]
    args = dict(max_leaf_nodes=leaves,max_iter=100,loss="squared_error",learning_rate=.06,
                min_samples_leaf=20,l2_regularization=1.,early_stopping=False,random_state=SEED)
    m=HistGradientBoostingRegressor(**(args|options)).fit(fit[cols],fit.y)
    score=scores(val,m.predict(val[cols]))
    return dict(family=family,option=name,leaves=leaves,fields=" ".join(cols),
                train_from=fit.date.min(),train_to=fit.date.max(),train_days=fit.date.nunique(),
                valid_from=val.date.min(),valid_to=val.date.max(),valid_days=val.date.nunique(),
                **score[METRICS].mean())


def run():
    d=features(load())
    assert d.date.nunique()==516
    old=pd.read_csv(OUT/"cv.csv").set_index(["fold","method"])
    tuning, estimates=[],[]
    for fold,(prefix,outer) in enumerate(folds(d,"outer"),1):
        splits=list(folds(prefix,"inner"))
        for family, options in GRIDS.items():
            choices=[]
            for index,(name,params) in enumerate(options):
                for leaves in LEAVES:
                    rows=[]
                    for j,(a,b) in enumerate(splits,1):
                        r=evaluate(a,b,family,name,params,leaves)
                        tuning.append(dict(fold=fold,inner=j,**r))
                        rows.append(r["regret"])
                    choices.append((np.mean(rows),leaves,index))
            # Each one-at-a-time option also gets its own inner-selected leaf cap.
            winner=min(choices)
            for i,(name,params) in enumerate(options):
                loss,leaves,_=best=min(c for c in choices if c[2]==i)
                r=evaluate(prefix,outer,family,name,params,leaves)
                estimates.append(dict(fold=fold,chosen=best==winner,inner_mean=loss,**r))
                if i==0 and family!="H11":
                    prev=old.loc[(fold,family)]
                    assert leaves==int(prev.leaves)
                    np.testing.assert_allclose([r[k] for k in METRICS],prev[METRICS].astype(float))
        print(f"Fold {fold} complete",flush=True)
    t,e=pd.DataFrame(tuning),pd.DataFrame(estimates)
    assert len(t)==630 and len(e)==70 and e.chosen.sum()==20
    t.to_csv(OUT/"nested_candidates.csv",index=False)
    e.to_csv(OUT/"nested_evaluation.csv",index=False)
    chosen=e[e.chosen]
    print(chosen[["fold","family","option","leaves","regret"]].round(2).to_string(index=False))
    print(chosen.groupby("family")[METRICS].agg(["mean","std"]).round(3).to_string())
    print(e.groupby(["family","option"]).regret.agg(["mean","std"]).round(3).to_string())
    pivot=chosen.pivot(index="fold",columns="family",values="regret")
    print("A - H11 per-fold gains", (pivot.A-pivot.H11).agg(["mean","std"]))


if __name__=="__main__":
    run()
