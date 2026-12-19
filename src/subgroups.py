"""Post-score diagnostics for every sample. No fitting or policy changes."""
import numpy as np
import pandas as pd
from features import OUT, ROOT, load
from transfer import draws
from faults import hourly
from audit import interval


def wx(file):
    v=pd.read_csv(ROOT/"data"/file,parse_dates=["local"]).set_index("local").p01i
    v=pd.to_numeric(v.replace("T",.001),errors="coerce")
    return v.groupby(v.index.normalize()).agg(lambda s:1 if (s>0).any() else
                                              (0 if s.count()==16 else np.nan))


def run():
    raw=load(final=True)
    dec=raw[raw.dteday.eq("2012-12-24") & raw.hr.between(6,21)]
    dec[["dteday","hr","holiday","workingday","weathersit","cnt"]].to_csv(OUT/"dec24.csv",index=False)
    print("December 24 workday / holiday",dec.workingday.unique(),dec.holiday.unique())
    for r in [11,13,17]:
        pair=dec[dec.hr.isin([r,r+1])]
        print(r,pair.weathersit.tolist(),pair.cnt.sum())
    w=hourly()
    w["wet"]=w["Rainfall(mm)"].gt(0)|w["Snowfall (cm)"].gt(0)
    cases=[
        ("DC12","daily","predictions",raw.loc[raw.hr.between(6,21)].groupby("dteday").weathersit.max().ge(3)),
        ("Seoul","seoul_extended","seoul_windows",w[w.Hour.between(6,21)].groupby("date").wet.max()),
        ("DC13a","dc13_extended","dc13_windows",wx("dca_after_scoring.csv")),
        ("DC13b","dc13_h2_daily","dc13_h2_windows",wx("dc13_h2_postscore.csv"))]
    rows=[]
    ties=[]
    for tag,actions,windows,wet in cases:
        d=pd.read_csv(OUT/(actions+".csv"),parse_dates=["date"])
        x=pd.read_csv(OUT/(windows+".csv"),parse_dates=["date"])
        g=d.pivot(index="date",columns="method",values="regret")
        day=x.groupby("date").workingday.first().reindex(g.index)
        w=wet.reindex(g.index)
        c=d[d.method=="C"].set_index("date")
        ref=d[d.method=="Day type"].set_index("date")
        preds=x.pivot(index="date",columns="start",values="C")
        alt=preds.to_numpy()[np.arange(len(preds)),ref.choice.to_numpy()-6]
        tied=(preds.max(axis=1)==alt)&c.choice.ne(ref.choice)
        ix=draws(len(g))
        print(tag,"unknown weather",w.isna().sum())
        for group,mask in [("all",day.notna()),("work",day.eq(1)),("off",day.eq(0)),
                          ("wet",w.eq(1)),("dry",w.eq(0))]:
            diff=g["C"]-g["Day type"]
            lo,hi=np.nanquantile(np.nanmean(diff.where(mask).to_numpy()[ix],axis=1),[.025,.975])
            rows.append(dict(sample=tag,group=group,n=int(mask.sum()),C_minus_rule=diff[mask].mean(),
                            low=lo,high=hi,**g[mask].mean().to_dict()))
            switch=c.choice.ne(ref.choice)&mask
            ties.append(dict(sample=tag,group=group,switches=int(switch.sum()),ties=int((tied&mask).sum()),
                      net_loss=diff[mask].sum(),tie_loss=diff[tied&mask].sum(),
                      disagreements_earlier=int((switch&(c.choice<ref.choice)).sum())))
    s=pd.DataFrame(rows)
    s.to_csv(OUT/"replay_slices.csv",index=False)
    print(s[["sample","group","n","Day type","C","C_minus_rule","low","high"]].round(2).to_string(index=False))
    t=pd.DataFrame(ties)
    t.to_csv(OUT/"ties.csv",index=False)
    print(t[t.group.isin(["all","work","off"])].to_string(index=False))


if __name__=="__main__":
    run()
