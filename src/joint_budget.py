"""Joint development-only rate, round and leaf search. Preserve the original design lock."""
from experiment import (OUT, FULL, SEED, LEAVES, CUT, METRICS, features, load,
                        folds, scores, HistGradientBoostingRegressor)
import numpy as np
import pandas as pd


def fit(prefix, leaves, rate, rounds):
    model = HistGradientBoostingRegressor(max_leaf_nodes=leaves, learning_rate=rate,
                max_iter=rounds, min_samples_leaf=20, loss="squared_error", l2_regularization=1.,
                early_stopping=False, random_state=SEED)
    return model.fit(prefix[FULL],prefix.y)


def run():
    dev = features(load())
    assert dev.date.nunique()==516 and dev.date.max()<pd.Timestamp(CUT)
    saved = pd.read_csv(OUT/"nested_candidates.csv")
    saved = saved[(saved.family=="C") & (saved.option=="default")].set_index(["fold","inner","leaves"])
    grid, checks = [], []
    for k,(prefix,outer) in enumerate(folds(dev,"outer"),1):
        for j,(a,b) in enumerate(folds(prefix,"inner"),1):
            assert a.date.max()<b.date.min() and b.date.max()<outer.date.min()
            for leaves in LEAVES:
                for rate in (.03,.06,.12):
                    # Once early stopping is off, the first m trees are identical at every later cap.
                    model = fit(a, leaves, rate, 200)
                    for n, pred in enumerate(model.staged_predict(b[FULL]),1):
                        if n not in (50,100,200):
                            continue
                        row = scores(b,pred)[METRICS].mean()
                        if n==100 and rate==.06:
                            np.testing.assert_allclose(row,saved.loc[(k,j,leaves),METRICS].astype(float))
                        grid.append(dict(fold=k,inner=j,train_end=a.date.max(),valid_start=b.date.min(),
                                    valid_end=b.date.max(),leaves=leaves,trees=n,rate=rate,**row))
        block = pd.DataFrame(grid).query("fold==@k")
        means = block.groupby(["leaves","trees","rate"],sort=True).regret.mean()
        assert len(means)==27 and len(block)==81
        leaves,n,rate=means.idxmin()
        m=fit(prefix, int(leaves),float(rate),int(n))
        row=scores(outer,m.predict(outer[FULL]))[METRICS].mean()
        checks.append(dict(fold=k,train_end=prefix.date.max(),valid_start=outer.date.min(),valid_end=outer.date.max(),
                 leaves=leaves,trees=n,rate=rate,inner_regret=means.min(),**row))
        print("Outer fold",k, "selected",leaves,n,rate,flush=True)
    pd.DataFrame(grid).to_csv(OUT/"joint_inner.csv",index=False)
    out=pd.DataFrame(checks)
    out.to_csv(OUT/"joint_outer.csv",index=False)
    print(out.to_string(index=False))
    print(out[METRICS].agg(["mean","std"]))


if __name__ == "__main__":
    run()
