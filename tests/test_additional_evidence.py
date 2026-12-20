"""Check the retrospective analysis without opening a network connection or fitting."""
from pathlib import Path
import unittest
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1]/"results"


def read(file):
    return pd.read_csv(OUT/(file+".csv"))


class AdditionalEvidence(unittest.TestCase):
    def test_new_model_is_validation_only(self):
        t = read("xgb_tuning")
        self.assertEqual(len(t),45)
        self.assertTrue((t.train_to < t.valid_from).all())
        self.assertTrue((t.valid_to < t.outer_from).all())
        self.assertTrue((t.outer_from < "2012-07-01").all())
        d = read("development_daily")
        self.assertEqual(d.date.nunique(),350)
        self.assertEqual(len(d),3500)
        self.assertTrue((d.date < "2012-07-01").all())
        self.assertTrue((d.groupby(["method","fold"]).date.nunique()==70).all())
        self.assertNotIn("XGB",set(read("daily").method))
        self.assertNotIn("XGB",read("predictions").columns)
        observed = read("cv").set_index(["fold","method"])
        for k, part in t.groupby("fold"):
            means = part.groupby("leaves").regret.mean()
            self.assertEqual(set(means.index),{4,8,16})
            dates = d[d.fold==k]
            x = dates[dates.method=="XGB"]
            self.assertEqual(set(x.leaves), {means.idxmin()})
            self.assertEqual(set(part.outer_from),{x.date.min()})
            self.assertEqual(x.date.max(),observed.loc[(k,"C"),"valid_to"])
            self.assertTrue((dates.groupby("date").peak.nunique()==1).all())
            for metric in ("regret","mae","hit"):
                earlier=observed.loc[k,metric].sort_index()
                np.testing.assert_allclose(dates.groupby("method")[metric].mean()[earlier.index],earlier)

    def test_paired_differences(self):
        d=read("development_daily")
        ci=read("secondary_intervals").set_index("contrast")
        for _,row in read("development_deltas").iterrows():
            scores=d.pivot(index=["fold","date"],columns="method",values=row.metric)
            gap=scores[row.reference]-scores.C
            v=gap.groupby(level=0).mean()
            np.testing.assert_allclose(v, [row[f"f{i}"] for i in range(1,6)])
            self.assertAlmostEqual(row["mean"],v.mean())
            self.assertAlmostEqual(row.sd,v.std())
            self.assertAlmostEqual(ci.loc["cv."+row.metric+"."+row.reference,"mean"],gap.mean())
        s=read("seoul_stability")
        self.assertEqual(s.days.tolist(),[35]*4)
        self.assertTrue((s.training_end<s.valid_from).all())
        self.assertTrue((s.valid_to<"2018-09-01").all())
        np.testing.assert_allclose(s.gain,s.day_type-s.C)

    def test_interval_family(self):
        q=read("secondary_intervals").set_index("contrast")
        self.assertTrue(q.index.is_unique)
        self.assertEqual(len(q),56)
        self.assertNotIn("gain.C",q.index)
        self.assertTrue((q.family==len(q)).all())
        self.assertTrue((q.draws==100000).all())
        self.assertTrue((q.valid>=.99*q.draws).all())
        np.testing.assert_allclose(q["tail"],.025/len(q))
        self.assertTrue(((q.low<=q.raw_low)&(q.high>=q.raw_high)).all())
        for _,r in read("importance").iterrows():
            self.assertAlmostEqual(q.loc["perm."+r.feature,"mean"],r["mean"])
        d=read("daily")
        r=d.pivot(index="date",columns="method",values="regret")
        wet=read("context").set_index("date").wet
        self.assertAlmostEqual(q.loc["wet.minus.dry","mean"],r.C[wet].mean()-r.C[~wet].mean())
        self.assertAlmostEqual(q.loc["close.standardized","mean"],read("margin_adjusted").standardized_gap.iat[0])
        self.assertAlmostEqual(q.loc["seoul.report.fraction","mean"],48/80)
        later=pd.concat([read("dc13_extended"),read("dc13_h2_daily")])
        m=later.pivot(index="date",columns="method",values="regret")
        self.assertEqual(len(m),365)
        self.assertAlmostEqual(q.loc["dc13.gain","mean"],(m["Day type"]-m.C).mean())

    def test_diagnostics_and_budget(self):
        d=read("daily")
        worst=read("worst_choices")
        self.assertEqual(worst.date.tolist(),d[d.method=="C"].nlargest(3,"regret").date.tolist())
        self.assertTrue(worst.wet.all())
        np.testing.assert_array_equal(worst.peak-worst.actual,[434,409,409])
        wage=read("wages")
        totals=d.groupby("method").actual.sum()
        self.assertAlmostEqual(wage.total_break_even.iat[0],totals.C/totals["Day type"]-1)
        self.assertAlmostEqual(wage.payroll_increase.iat[1],54*.01/182)
        self.assertGreater(wage.relative_efficiency.iat[0],0)
        self.assertLess(wage.relative_efficiency.iat[1],0)

    def test_majority_alert(self):
        for i,(daily,window) in enumerate([("weather_daily","forecast_join"),("dc13_h2_daily","dc13_h2_windows")]):
            d=read(daily).query("method=='C'").set_index(["date","choice"])
            p=read(window).set_index(["date","start"]).p06
            probabilities=p.reindex(d.index)
            self.assertFalse(probabilities.isna().any())
            flag=probabilities.to_numpy()>=50
            miss=d.hit.to_numpy()==0
            o=read("forecast_alert").iloc[i]
            self.assertEqual((o["flags"],o.caught,o.false_alarms,o.misses),
                             (flag.sum(),(flag&miss).sum(),(flag&~miss).sum(),miss.sum()))
            self.assertAlmostEqual(o.minutes_per_day,30*flag.mean())


if __name__=="__main__":
    unittest.main()
