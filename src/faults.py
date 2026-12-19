"""Evaluate the three already saved Seoul actions on distinct fault registrations."""
from zipfile import ZipFile
import numpy as np
import pandas as pd
from transfer import DATA, OUT, draws
from audit import interval

METHODS=["Day type","Profile","C"]


def hourly():
    with ZipFile(DATA/"seoul.zip") as z:
        w=pd.read_csv(z.open("SeoulBikeData.csv"),encoding="latin1")
    w["hour"]=pd.to_datetime(w.Date,format="%d/%m/%Y")+pd.to_timedelta(w.Hour,unit="h")
    faults=pd.read_csv(DATA/"seoul_faults_hourly.csv",parse_dates=["hour"])
    assert len(faults)==91*24 and faults.hour.is_unique
    z=w.merge(faults,on="hour",validate="one_to_one")
    z["date"]=z.hour.dt.normalize()
    z["starts"]=z["Rented Bike Count"]
    return z


def run():
    a=pd.read_csv(OUT/"seoul_extended.csv",parse_dates=["date"])
    choice=a.pivot(index="date",columns="method",values="choice").sort_index()
    assert len(choice)==80
    z=hourly()
    z=z[z.date.isin(choice.index)&z.Hour.between(6,21)].sort_values("hour").copy()
    assert z["Functioning Day"].eq("Yes").all() and len(z)==80*16
    def matrix(field):
        a=z.pivot(index="date",columns="Hour",values=field)
        assert a.index.equals(choice.index) and a.notna().all().all()
        return a.to_numpy()
    starts=matrix("starts")
    h=np.arange(6,22)
    chosen={k:((h-choice[k].to_numpy()[:,None])>=0)&((h-choice[k].to_numpy()[:,None])<2)
            for k in METHODS}
    for k in METHODS:
        ref=a[a.method==k].sort_values("date")
        np.testing.assert_equal((starts*chosen[k]).sum(1),ref.actual.to_numpy())
    ref=chosen["Day type"]
    c=chosen["C"]
    strata={"C only":c&~ref,"Day type only":ref&~c,"Common":c&ref,
            "Outside":~c&~ref,"All":np.ones_like(c)}
    ix=draws(len(choice))
    rows,levels,comparisons,ratios=[],[],[],[]
    for key in ("tickets","rows"):
        requests=matrix(key)
        peak=(requests[:,:-1]+requests[:,1:]).max(1)
        print(key,"hours",requests.size,"reports",requests.sum(),"minimum peak",peak.min())
        assert (peak>0).all()
        covered={k:(requests*mask).sum(1) for k,mask in chosen.items()}
        for k,count in covered.items():
            r=pd.DataFrame({"date":choice.index,"unit":key,"method":k,"hour":choice[k].values,
                            "peak":peak,"covered":count,"missed":peak-count,"hit":count*10>=9*peak})
            rows.append(r)
            levels.append(dict(unit=key,method=k,days=len(r),hits=r.hit.sum(),covered=count.mean(),
                               regret=r.missed.mean(),total=count.sum(),peak=peak.mean()))
            if k!="Day type":
                comparisons.append(dict(unit=key,method=k,**interval(count-covered["Day type"],ix)))
        for group,flag in strata.items():
            req=(requests*flag).sum(axis=1)
            trips=(starts*flag).sum(axis=1)
            boot=1000*req[ix].sum(axis=1)/trips[ix].sum(axis=1)
            low,high=np.quantile(boot,[.025,.975])
            ratios.append(dict(unit=key,group=group,n_hours=flag.sum(),reports=req.sum(),starts=trips.sum(),
                               per_1000=1000*req.sum()/trips.sum(),low=low,high=high))
    # Each bootstrap resample retains paired dates and recomputes both denominators.
    def exclusive_rate(mask,indices):
        reports=(matrix("tickets")*mask).sum(1)
        exposure=(starts*mask).sum(1)
        return 1000*reports[indices].sum(1)/exposure[indices].sum(1)
    def difference(indices):
        return exclusive_rate(ref&~c,indices)-exclusive_rate(c&~ref,indices)
    gap=difference(np.arange(len(choice))[None,:])[0]
    lo,hi=np.quantile(difference(ix),[.025,.975])
    pd.DataFrame([dict(rule_minus_C=gap,low=lo,high=hi)]).to_csv(OUT/"fault_rate_gap.csv",index=False)
    print("Day type minus C, reports / 1000 starts",gap,lo,hi)
    pd.concat(rows,ignore_index=True).to_csv(OUT/"fault_daily.csv",index=False)
    for f,lines in [("levels",levels),("gains",comparisons),("rates",ratios)]:
        frame=pd.DataFrame(lines)
        frame.to_csv(OUT/("fault_"+f+".csv"),index=False)
        print(frame.round(3).to_string(index=False))
    # No inference from treating 1,280 serially correlated hours as independent.
    rho=z.starts.corr(z.tickets,method="spearman")
    # Correlation after removing typical hour and work status from both series.
    work=pd.read_csv(OUT/"seoul_windows.csv",parse_dates=["date"]).groupby("date").workingday.first()
    z["work"]=z.date.map(work)
    z["expected_starts"]=z.groupby(["work","Hour"]).starts.transform("mean")
    z["expected_reports"]=z.groupby(["work","Hour"]).tickets.transform("mean")
    adj=(z.starts-z.expected_starts).corr(z.tickets-z.expected_reports,method="spearman")
    print("Hourly rank correlation raw, within clock/work residuals",rho,adj)
    z[["hour","work","starts","tickets","rows","expected_starts","expected_reports"]].to_csv(
        OUT/"fault_alignment.csv",index=False)
    diff=choice.C.ne(choice["Day type"])
    print("Changed dates",diff.sum(),"Starts gained",((c*starts).sum()-(ref*starts).sum()))


if __name__=="__main__":
    run()
