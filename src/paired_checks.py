"""Interval estimates, secondary paired comparisons and decision checks. No refitting."""
from features import OUT,ROOT
from audit import blocks,interval
from experiment import SEED,PLAN,METRICS
from scipy.stats import wilcoxon
import numpy as np
import pandas as pd


def run():
    daily=pd.read_csv(OUT/"daily.csv")
    folds=pd.read_csv(OUT/"cv.csv")
    cv=folds.pivot(index="fold",columns="method",values=METRICS)
    test=daily.pivot(index="date",columns="method",values=METRICS)
    assert len(cv)==5 and len(test)==182 and not test.isna().any().any()
    ix=blocks(len(test),7,5000,np.random.default_rng(SEED))
    rows=[]
    for method in daily.method.unique():
        for metric in METRICS:
            s=cv[metric][method]
            rows.append(dict(method=method,metric=metric,cvmean=s.mean(),cvsd=s.std(),
                             **interval(test[metric][method],ix)))
    levels=pd.DataFrame(rows)
    levels.to_csv(OUT/"test_levels.csv",index=False)
    print(levels.round(3).to_string(index=False))
    # Positive regret/MAE = first method incurs more loss. Hit is a proportion.
    pairs=[("Day type","C"),("A","C"),("B","C"),("Day type","Profile"),("C","Profile"),
           ("A+week","C"),("C-week","C"),("Fixed","Day type")]
    contrasts=[]
    for a,b in pairs:
        for metric in METRICS:
            diff=cv[metric][a]-cv[metric][b]
            diff_test=test[metric][a]-test[metric][b]
            row=dict(first=a,second=b,metric=metric,cvmean=diff.mean(),cvsd=diff.std(),
                     **interval(diff_test,ix))
            # Five expanding fits share observations. This paired rank check is descriptive.
            if metric=="regret":
                counts=(diff*70).round().to_numpy()
                assert np.all(counts!=0) and len(np.unique(np.abs(counts)))==5
                w=wilcoxon(counts,alternative="two-sided",method="exact")
                row.update(W=w.statistic,cv_signed_rank_p=w.pvalue)
            contrasts.append(row)
    pairs=pd.DataFrame(contrasts)
    pairs.to_csv(OUT/"paired_checks.csv",index=False)
    print(pairs[pairs.metric!='hit'].round(4).to_string(index=False))
    observed=pd.read_csv(OUT/"intervals.csv").query('block==7')
    for _,r in pairs[pairs.second.eq("C")].iterrows():
        old=observed.loc[observed.method.eq(r['first']) & observed.metric.eq(r.metric)].iloc[0]
        np.testing.assert_allclose(r[['mean','low','high']].astype(float),old[['mean','low','high']].astype(float))
    hit=[]
    for level in [85,90,95]:
        found=(daily.actual*100>=daily.peak*level)
        if level==90:
            assert found.eq(daily.hit).all()
        roll=daily.assign(ok=found).groupby("method").ok.agg(["size","sum","mean"]).reset_index()
        hit.append(roll.assign(level=level))
    gates=pd.concat(hit)
    gates.to_csv(OUT/"hit_thresholds.csv",index=False)
    print(gates.pivot(index="method",columns="level",values="sum"))
    bad=pd.read_csv(OUT/"errors.csv").head(3)
    case=bad[['date','start','week','y','pred','error','sky21','profile','wet_hours']].merge(
        daily[daily.method=="C"][['date','choice','oracle','actual','peak','regret']],on='date',validate='1:1')
    case.to_csv(OUT/"decision_cases.csv",index=False)


if __name__=="__main__":
    run()
