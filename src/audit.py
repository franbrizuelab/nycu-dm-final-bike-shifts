"""Prespecified contrasts. Positive A-C or B-C regret means C loses fewer rides."""
import numpy as np
import pandas as pd
from features import OUT, FULL, HOURS, menus


def blocks(n, size, draws, rng):
    first = rng.integers(0, n, (draws, int(np.ceil(n/size))))
    return ((first[:,:,None]+np.arange(size)) % n).reshape(draws,-1)[:,:n]


def interval(values, ix):
    v = np.asarray(values)
    low, high = np.quantile(v[ix].mean(axis=1), [.025,.975])
    return dict(mean=v.mean(), low=low, high=high)


def analyze(d, daily, preds, model, plan):
    rng = np.random.default_rng(plan["seed"])
    n = d.date.nunique()
    ci, impacts = [], []
    for width in [plan["block_days"],14]:
        idx = blocks(n, width, plan["draws"], rng)
        if width == plan["block_days"]:
            ix = idx
        for metric in ["regret","mae","hit"]:
            wide = daily.pivot(index="date",columns="method",values=metric)
            for name in wide.columns:
                v = wide[name] - wide.C if name != "C" else wide.C
                ci.append(dict(method=name,metric=metric,block=width,**interval(v,idx)))
    pd.DataFrame(ci).to_csv(OUT/"intervals.csv",index=False)
    # Marginal permutation: break associations, keep observed feature values.
    # Average perturbation error within each day before bootstrapping days.
    x, y = d[FULL].copy(), d.y.to_numpy()
    ref = np.abs(preds["C"]-y)
    groups = {f:[f] for f in FULL}
    groups["All history"] = ["week","scale","share","profile"]
    groups["Matched history"] = ["scale","share","profile"]
    for label, cols in groups.items():
        delta = []
        for _ in range(plan["permutations"]):
            altered = x.copy()
            altered[cols] = x[cols].to_numpy()[rng.permutation(len(x))]
            delta.append(np.abs(model.predict(altered)-y)-ref)
        loss = menus(d, np.mean(delta,axis=0)).mean(axis=1)
        impacts.append(dict(feature=label, **interval(loss,ix)))
    pd.DataFrame(impacts).to_csv(OUT/"importance.csv",index=False)
    # Use actual target-day conditions only AFTER scoring for diagnostic slices.
    from features import load
    raw = load(final=True)
    wx = raw[raw.hr.between(6,21)].pivot(index="dteday", columns="hr", values="weathersit")
    conditions = pd.DataFrame(index=wx.index)
    conditions["wet"] = (wx>=3).any(axis=1)
    conditions["wet_pm"] = (wx[[17,18]]>=3).any(axis=1)
    conditions["wet_am"] = (wx[[7,8]]>=3).any(axis=1)
    conditions["worst_sky"] = wx.max(axis=1)
    conditions["wet_hours"] = wx.apply(lambda x:" ".join(str(i) for i in x.index[x>=3]),axis=1)
    meta = d.groupby("date")[["workingday","holiday","fallback"]].first().join(conditions)
    meta.to_csv(OUT/"context.csv")
    panel = daily.join(meta,on="date")
    for cat in ["workingday","wet","wet_pm","holiday"]:
        panel.groupby(["method",cat])[["regret","hit","mae"]].agg(["size","mean"]).to_csv(OUT/("slice_"+cat+".csv"))
    cases = d.assign(pred=preds["C"],error=d.y.to_numpy()-preds["C"])
    cases = cases.loc[cases.error.abs().sort_values(ascending=False).index].join(conditions,on="date")
    cases.head(30).to_csv(OUT/"errors.csv", index=False)
    print("Largest absolute errors\n",cases.head(5).to_string(index=False))
    print("Worst decisions\n",panel[panel.method.eq("C")].nlargest(5,"regret").to_string(index=False))

