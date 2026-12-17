"""Checks independent of model fitting for the second revision."""
import sys
from pathlib import Path
import unittest

import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from experiment import OUT, ROOT, METRICS, SEED, FULL, load, features
from audit import interval, blocks


def read(name):
    return pd.read_csv(OUT/(name+".csv"))


class Followup(unittest.TestCase):
    def test_all_paired_gaps(self):
        d=read("daily")
        x=d.pivot(index="date",columns="method",values="regret")
        indices=blocks(182,7,5000,np.random.default_rng(SEED))
        gaps=read("gains_vs_day").set_index("method")
        self.assertEqual(set(gaps.index),set(x))
        for method in x:
            r=gaps.loc[method]
            a=interval(x["Day type"]-x[method],indices)
            np.testing.assert_allclose(r[["mean","low","high"]],list(a.values()))
            self.assertEqual(r.hits,d.loc[d.method==method,"hit"].sum())
        self.assertEqual(gaps.loc["Profile","hits"],166)
        self.assertEqual(gaps.loc["C","hits"],166)
        self.assertAlmostEqual(read("monthly_gain")["mean"].std(),6.7350005127)
        sizes=read("hit_thresholds").pivot(index="level",columns="method",values="sum")
        np.testing.assert_array_equal(sizes["Day type"],[168,161,147])
        np.testing.assert_array_equal(sizes["C"],[169,166,150])

    def test_cost_and_proxy(self):
        part=read("competing_hours")
        np.testing.assert_array_equal(part[["C_only","rule_only","both"]].sum(),[27562,27306,200200])
        actual=read("daily").pivot(index="date",columns="method",values="actual")
        np.testing.assert_array_equal(part.C_only+part.both,actual.C)
        np.testing.assert_array_equal(part.rule_only+part.both,actual["Day type"])
        self.assertLess(actual.C.sum()/actual["Day type"].sum(),1.0012)
        self.assertLess(part.C_only.sum()*(1-.0093),part.rule_only.sum())
        ny=pd.read_csv(ROOT/"data/citibike_2017.csv")
        self.assertEqual(ny.month.nunique(),12)
        self.assertAlmostEqual(ny.calls.corr(ny.trips,method="spearman"),.7740817475)
        z=1000*ny.calls/ny.trips
        self.assertEqual([round(z.min(),1),round(z.max(),1)],[6.3,13.7])

    def test_weather_gaps_and_budget(self):
        raw=load(final=True)
        scored=features(raw)
        days=pd.date_range("2011-01-29","2012-12-31")
        missing=days.difference(raw.loc[raw.hr==21,"dteday"]+pd.Timedelta(days=1))
        self.assertEqual(missing.strftime("%Y-%m-%d").tolist(),["2011-08-28","2012-10-30"])
        self.assertFalse(scored.date.isin(missing).any())
        budget=read("feature_budget")
        self.assertEqual(len(budget),15)
        self.assertTrue(budget.groupby("fold").leaves.nunique().eq(1).all())
        b=read("cv").query("method=='B'").sort_values("fold")
        np.testing.assert_allclose(b[METRICS],budget[budget.k==4][METRICS])
        np.testing.assert_array_equal(budget.groupby("k").regret.mean().round(1),[63.9,44.6,48.7])

    def test_replay_decisions(self):
        for sample,n,hits in [("dc13",181,{"Day type":160,"Profile":150,"C":148,"C+P06":148}),
                              ("seoul",80,{"Day type":70,"Profile":68,"C":63})]:
            p=read(sample+"_windows")
            d=read(sample+"_extended")
            self.assertEqual(len(p),15*n)
            self.assertFalse(p[FULL].isna().any().any())
            self.assertEqual(set(d.method),set(hits))
            for m, count in hits.items():
                actual=d[d.method==m].set_index("date").sort_index()
                selected=p.loc[p.groupby("date")[m].idxmax()].set_index("date")
                np.testing.assert_array_equal(actual.choice,selected.start)
                np.testing.assert_array_equal(actual.actual,selected.y)
                np.testing.assert_array_equal(actual.regret,p.groupby("date").y.max()-selected.y)
                np.testing.assert_allclose(actual.mae,(p[m]-p.y).abs().groupby(p.date).mean())
                np.testing.assert_array_equal(actual.hit,actual.actual>=.9*actual.peak)
                self.assertEqual(actual.hit.sum(),count)
            ix=blocks(n,7,5000,np.random.default_rng(SEED))
            for _,r in read(sample+"_gains").iterrows():
                wide=d.pivot(index="date",columns="method",values=r.metric)
                v=wide[r.reference]-wide[r.alternative]
                stats=interval(-v if r.metric=="hit" else v,ix)
                np.testing.assert_allclose([r["mean"],r.low,r.high],list(stats.values()))
        old=read("seoul_daily")
        pd.testing.assert_frame_equal(d.iloc[:len(old)],old[d.columns],check_dtype=False)
        self.assertEqual(len(p[(p.workingday==1)&(p.start==6)]),54)

    def test_new_period_targets_and_forecasts(self):
        # Reconstruct labels and the previous evening's weather, including DST transition.
        x=read("dc13_windows")
        x.date=pd.to_datetime(x.date)
        self.assertEqual(x.date.min(),pd.Timestamp("2013-01-01"))
        self.assertEqual(x.date.max(),pd.Timestamp("2013-06-30"))
        source=ROOT/"data"
        trips=pd.read_csv(source/"dc2013_hourly.csv",parse_dates=["local"]).set_index("local").cnt
        t=x.date+pd.to_timedelta(x.start,unit="h")
        np.testing.assert_array_equal(x.y,trips.loc[t].values+trips.loc[t+pd.Timedelta(hours=1)].values)
        eve=pd.read_csv(source/"dca_evenings.csv",parse_dates=["local"]).set_index("local")
        eve=eve.reindex(x.date-pd.Timedelta(hours=3),method="ffill")
        np.testing.assert_allclose(x[FULL[7:11]],eve)
        fc=pd.read_csv(source/"kdca_p06_2013.csv",parse_dates=["runtime","ftime"])
        fc=fc.set_index(["runtime","ftime"]).p06
        run=x.date-pd.Timedelta(hours=12)
        self.assertTrue((run.dt.hour==12).all())
        pp=[]
        for i in [0,1]:
            local=t+pd.Timedelta(hours=i)
            utc=local.dt.tz_localize("America/New_York").dt.tz_convert(None)
            end=(utc+pd.Timedelta(hours=1)).dt.ceil("6h")
            pp.append(fc.loc[pd.MultiIndex.from_arrays([run,end])].to_numpy())
        np.testing.assert_allclose(x.p06,(pp[0]+pp[1])/2)
        self.assertTrue(set(["p01i","flag","error"]).isdisjoint(x.columns))

    def test_postscore_mechanism(self):
        z=read("dc13_postscore")
        w=read("dc13_windows")
        np.testing.assert_allclose(z.error,w.C-w.y)
        self.assertEqual(z.flag.isna().sum(),6)
        self.assertEqual(z.flag.sum(),516)
        key=["workingday","start"]
        control=z[z.flag==0].groupby(key).error.mean().rename("ref")
        y=z[z.flag==1].join(control,on=key)
        self.assertFalse(y.ref.isna().any())
        stats=read("dc13_bias").iloc[0]
        self.assertAlmostEqual((y.error-y.ref).mean(),stats.difference)
        self.assertTrue(260<stats.low<stats.difference<stats.high<386)


if __name__=="__main__":
    unittest.main()
