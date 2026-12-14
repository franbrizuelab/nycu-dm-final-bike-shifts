"""Run forward validation and lock the design BEFORE opening the July test block."""
import os
for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[var] = "1"
import argparse
import json
from hashlib import sha256
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import TimeSeriesSplit
from features import ROOT, OUT, CUT, HOURS, FULL, RAW, DIGEST, features, load, menus

MODELS = ["A", "B", "C", "A+week", "C-week"]
RULES = ["Last week", "Fixed", "Day type", "Profile"]
LEAVES = [4, 8, 16]
SEED = 1312
LOCK = OUT / "design.json"
PLAN = dict(raw=RAW, full=FULL, leaves=LEAVES, seed=SEED, cutoff=CUT, sha256=DIGEST,
            outer=[5,70], inner=[3,28], top_k=4, main="regret", hit_ratio=.90, gate=.80,
            block_days=7, draws=5000, permutations=30)


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def manifest():
    return {p.name: digest(p) for p in sorted((ROOT/"src").glob("*.py"))
            if p.name in ["experiment.py","features.py","audit.py"]}


def folds(d, key):
    """Split on whole dates; no training window shares a day with validation."""
    count, width = PLAN[key]
    dates = d.date.unique()
    for left, right in TimeSeriesSplit(n_splits=count, test_size=width).split(dates):
        fit = d[d.date.isin(dates[left])]
        val = d[d.date.isin(dates[right])]
        assert fit.date.max() < val.date.min() and len(val) == width*len(HOURS)
        yield fit, val


def columns(fit, method):
    if method == "B":
        r = fit[FULL + ["y"]].corr(method="spearman").y.drop("y").abs()
        return r.sort_values(ascending=False, kind="stable").index[:PLAN["top_k"]].tolist()
    return {"A": RAW, "C": FULL, "A+week": RAW+["week"],
            "C-week": [x for x in FULL if x != "week"]}[method]


def train(fit, cols, leaves):
    model = HistGradientBoostingRegressor(
        max_leaf_nodes=leaves, max_iter=100, loss="squared_error", learning_rate=.06,
        min_samples_leaf=20, l2_regularization=1., early_stopping=False, random_state=SEED)
    return model.fit(fit[cols], fit.y)


def rule(fit, val, method):
    if method == "Last week":
        return val.week.to_numpy()
    if method == "Profile":
        return val.profile.to_numpy()
    if method == "Fixed":
        return val.start.map(fit.groupby("start").y.mean()).to_numpy()
    assert method == "Day type"
    lookup = fit.groupby(["workingday","start"]).y.mean()
    return lookup.reindex(pd.MultiIndex.from_frame(val[["workingday","start"]])).to_numpy()


def scores(d, pred):
    y, p = menus(d, d.y), menus(d, pred)
    assert np.isfinite(p).all()
    ix = np.arange(len(y))
    best, pick = y.argmax(axis=1), p.argmax(axis=1)
    ceiling, actual = y[ix,best], y[ix,pick]
    return pd.DataFrame(dict(date=d.date.unique(), choice=HOURS[pick], oracle=HOURS[best],
                       peak=ceiling, actual=actual, forecast=p[ix,pick], regret=ceiling-actual,
                       hit=(actual >= PLAN["hit_ratio"]*ceiling).astype(float),
                       mae=np.abs(y-p).mean(axis=1)))


METRICS = ["regret","hit","mae"]


def select(d, stage):
    records = []
    for j, (fit, val) in enumerate(folds(d,"inner"), 1):
        for method in MODELS:
            cols = columns(fit, method)
            for n in LEAVES:
                pred = train(fit, cols, n).predict(val[cols])
                a = scores(val, pred)
                records.append(dict(outer=stage, fold=j, fit_end=str(fit.date.max().date()),
                               val_start=str(val.date.min().date()), val_end=str(val.date.max().date()),
                               method=method, columns=" ".join(cols), leaves=n, **a[METRICS].mean()))
    df = pd.DataFrame(records)
    means = df.groupby(["method","leaves"]).regret.mean().unstack()
    return means.idxmin(axis=1).astype(int).to_dict(), df


def evaluate(fit, val, settings):
    trained, preds, daily = {}, {}, []
    for name in RULES + MODELS:
        if name in RULES:
            p = rule(fit,val,name)
        else:
            cols = columns(fit, name)
            model = train(fit, cols, settings[name])
            trained[name] = model
            p = model.predict(val[cols])
        preds[name] = p
        daily.append(scores(val, p).assign(method=name))
    return pd.concat(daily,ignore_index=True), preds, trained


def develop():
    d = features(load())
    results, searches = [], []
    for k, (fit, val) in enumerate(folds(d,"outer"), 1):
        settings, inner = select(fit, str(k))
        searches.append(inner)
        daily, _, _ = evaluate(fit,val,settings)
        a = daily.groupby("method")[METRICS].mean().reset_index()
        results.append(a.assign(fold=k, train_days=fit.date.nunique(), valid_days=val.date.nunique(),
                       fit_end=fit.date.max().date(), valid_from=val.date.min().date(), valid_to=val.date.max().date(),
                       leaves=a.method.map(settings), top4=" ".join(columns(fit,"B"))))
        print("Fold", k, "finished:", settings, flush=True)
    cv = pd.concat(results,ignore_index=True)
    settings, inner = select(d,"refit")
    searches.append(inner)
    summary = cv.groupby("method")[METRICS].agg(["mean","std"])
    best = summary.loc[RULES+["A"],("regret","mean")].idxmin()
    print(summary.round(4), "\nRefit",settings,"\nBest external baseline",best)
    print(inner.groupby(["method","leaves"]).regret.mean().unstack().round(2))
    design = dict(plan=PLAN, sources=manifest(), settings=settings, baseline=best,
                  top4=columns(d,"B"), train_rows=len(d))
    if LOCK.exists() and json.loads(LOCK.read_text()) != design:
        raise RuntimeError("Design differs from the saved lock. Use a separate checkout for a new study.")
    cv.to_csv(OUT/"cv.csv", index=False)
    pd.concat(searches).to_csv(OUT/"search.csv", index=False)
    LOCK.write_text(json.dumps(design,indent=2,sort_keys=True)+"\n")


def final():
    from audit import analyze
    frozen = json.loads(LOCK.read_text())
    assert frozen["plan"] == PLAN and frozen["sources"] == manifest(), "The design changed"
    d = features(load(final=True))
    fit, val = d[d.date < CUT], d[d.date >= CUT]
    assert frozen["train_rows"] == len(fit) and frozen["top4"] == columns(fit,"B")
    assert features(load()).equals(fit.reset_index(drop=True))
    daily, preds, models = evaluate(fit,val,frozen["settings"])
    daily.to_csv(OUT/"daily.csv",index=False)
    val.assign(**preds).to_csv(OUT/"predictions.csv",index=False)
    print(daily.groupby("method")[METRICS].mean())
    analyze(val, daily, preds, models["C"], PLAN)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode",choices=["develop","test"])
    args = p.parse_args()
    develop() if args.mode == "develop" else final()

