"""Transfer only the two recommended rules. No DC model coefficients cross cities."""
from zipfile import ZipFile
from hashlib import sha256
import numpy as np
import pandas as pd
from features import OUT,ROOT,HOURS
from experiment import scores,rule,SEED,METRICS
from audit import blocks,interval

CUT_SEOUL="2018-09-01"
SHA="139e9908f0a3544bb222386855c9ce107e96467306bb8e4ce936aab59e7baac4"


def seoul():
    z=ROOT/"data/seoul.zip"
    assert sha256(z.read_bytes()).hexdigest()==SHA
    with ZipFile(z) as archive:
        r=pd.read_csv(archive.open('SeoulBikeData.csv'),encoding='latin1')
    r["date"]=pd.to_datetime(r.Date,format="%d/%m/%Y")
    assert len(r)==8760 and not r.duplicated(["date","Hour"]).any()
    r["workingday"]=((r.date.dt.dayofweek<5) & r.Holiday.eq("No Holiday")).astype(int)
    r["count_open"]=r["Rented Bike Count"].where(r["Functioning Day"].eq("Yes"))
    hours=r.pivot(index="date",columns="Hour",values="count_open").loc[:,6:21]
    assert (hours.index==pd.date_range("2017-12-01","2018-11-30")).all()
    status=r.groupby("date").workingday.first()
    valid=hours.notna().all(axis=1)
    print("Excluded for service interruptions",hours.index[~valid].strftime("%Y-%m-%d").tolist())
    rows=[]
    for day in hours.index[28:]:
        if not valid.loc[day]:
            continue
        daytype=int(status.loc[day])
        past=hours.loc[(hours.index<day)&valid&(status==daytype)]
        shape=past.loc[day-pd.Timedelta(days=28):]
        scale=past.loc[day-pd.Timedelta(days=14):]
        assert len(shape)>0 and len(scale)>0
        volume=scale.sum(axis=1).mean()
        observed=hours.loc[day].to_numpy()
        for h in HOURS:
            share=((shape[h]+shape[h+1])/shape.sum(axis=1)).mean()
            rows.append(dict(date=day, workingday=daytype, start=h, profile=share*volume,
                             y=observed[h-6]+observed[h-5]))
    d=pd.DataFrame(rows)
    fit,val=d[d.date<CUT_SEOUL],d[d.date>=CUT_SEOUL]
    print("Train and test",fit.date.nunique(),val.date.nunique())
    daily=[]
    for method in ['Day type','Profile']:
        pred=rule(fit,val,method)
        daily.append(scores(val,pred).assign(method=method))
    out=pd.concat(daily,ignore_index=True).merge(val[['date','workingday']].drop_duplicates(),on='date')
    print(out.groupby("method")[METRICS].agg(['mean','size']).round(3).to_string())
    print(out.groupby(["workingday","method"])[METRICS].mean().round(3).to_string())
    print(out.loc[out.method.eq('Day type')].groupby('workingday').choice.unique())
    out.to_csv(OUT/"seoul_daily.csv",index=False)
    ix=blocks(val.date.nunique(),7,5000,np.random.default_rng(SEED))
    vals=[]
    for metric in METRICS:
        x=out.pivot(index="date",columns="method",values=metric)
        vals.append(dict(metric=metric,**interval(x['Day type']-x.Profile,ix)))
    pd.DataFrame(vals).to_csv(OUT/"seoul_differences.csv",index=False)
    print(pd.DataFrame(vals).round(2).to_string(index=False))


if __name__=="__main__":
    seoul()
