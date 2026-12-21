"""Independent checks of the December 21 follow-up and its time boundaries."""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from experiment import OUT, ROOT, FULL, SEED, digest
from audit import blocks
from check_2014 import inputs, windows, training
from transfer import dc_frame


def read(name):
    return pd.read_csv(OUT/(name+".csv"))


class FollowupChecks(unittest.TestCase):
    def test_original_test_from_daily_coverage(self):
        daily=read("daily").pivot(index="date",columns="method",values="actual")
        v=(daily.C-daily["Day type"]).to_numpy()
        idx=blocks(182,7,5000,np.random.default_rng(SEED))
        sim=v[idx].mean(axis=1)
        row=read("primary_test").iloc[0]
        self.assertAlmostEqual(row["mean"],v.mean())
        np.testing.assert_allclose([row.low,row.high],np.quantile(sim,[.025,.975]))
        tail=((sim<=0)|(sim>=2*v.mean()-1.e-12)).sum()
        self.assertEqual(int(row["tail"]),int(tail))
        self.assertAlmostEqual(row.p_centered,(tail+1)/5001)
        self.assertEqual(round(row.p_centered,3),.567)
        self.assertNotIn("XGB",daily.columns)

    def test_all_joint_search_winners(self):
        scores=read("joint_inner")
        check=read("joint_outer")
        self.assertEqual(len(scores),405)
        self.assertEqual(len(check),5)
        self.assertTrue((scores.train_end<scores.valid_start).all())
        for row in check.itertuples():
            a=scores[scores.fold==row.fold]
            self.assertLess(a.valid_end.max(),row.valid_start)
            self.assertLess(row.valid_end,"2012-07-01")
            means=a.groupby(["leaves","trees","rate"]).regret.agg(["mean","size"])
            self.assertEqual(len(means),27)
            self.assertTrue((means["size"]==3).all())
            self.assertEqual(means["mean"].idxmin(),(row.leaves,row.trees,row.rate))
            self.assertAlmostEqual(means["mean"].min(),row.inner_regret)
        self.assertEqual(check.rate.eq(.12).sum(),1)
        rule=read("cv").query("method=='Day type'").sort_values("fold")
        gap=rule.regret.to_numpy()-check.regret
        np.testing.assert_allclose([gap.mean(),gap.std()],[.894285714,9.323503],atol=1.e-6)

    def test_forecast_adjustment(self):
        a=read("rain_windows")
        self.assertEqual(len(a),350*15)
        self.assertLess(a.date.max(),"2012-07-01")
        t=read("forecast_join").set_index(["date","start"])
        np.testing.assert_allclose(t.loc[pd.MultiIndex.from_frame(a[["date","start"]]),"p06"],a.p06)
        fits=read("rain_fits")
        for row in fits.itertuples():
            d=a[a.fold==row.fold]
            self.assertLess(row.train_to,d.date.min())
            self.assertEqual((row.valid_from,row.valid_to),(d.date.min(),d.date.max()))
            logit=np.log((d.p06+.5)/(100.5-d.p06))
            prob=1/(1+np.exp(-(row.intercept+row.slope*logit)))
            np.testing.assert_allclose(prob,d.calibrated_prob)
            expected=d.baseline*(prob*row.wet_ratio+(1-prob)*row.dry_ratio)/row.pooled
            np.testing.assert_allclose(d.calibrated,expected)
            self.assertAlmostEqual(np.mean((prob-d.observed)**2),row.brier_calibrated)
        pred=a.loc[a.groupby("date").calibrated.idxmax()].set_index("date")
        days=read("rain_daily").query("method=='Calibrated'").set_index("date")
        np.testing.assert_array_equal(days.choice,pred.start)
        np.testing.assert_array_equal(days.regret,a.groupby("date").y.max()-pred.y)
        np.testing.assert_array_equal(days.wet,a.groupby("date")["observed"].any())

    def test_wet_gap_changes(self):
        d=read("rain_daily")
        for row in read("rain_levels").itertuples():
            x=d[d.method==row.method]
            if row.scope!="All":
                x=x[x.wet.eq(row.scope=="Wet")]
            self.assertEqual((len(x),x.hit.sum()),(row.n,row.hits))
            self.assertAlmostEqual(x.regret.mean(),row.regret)
            self.assertAlmostEqual(x.mae.mean(),row.mae)
        r=d.pivot(index=["fold","date","wet"],columns="method",values="regret")
        gains=(r.C-r.Calibrated)
        diff=gains.groupby(["fold","wet"]).mean().unstack()
        self.assertEqual((diff[True]>diff[False]).sum(),3)
        self.assertAlmostEqual(gains.groupby("wet").mean().diff().iloc[1],25.27757954,places=6)

    def test_new_training_dates_and_leaf_cap(self):
        a=training()
        old=dc_frame()
        old=old[old.date<"2012-07-01"]
        self.assertEqual(a.date.nunique(),516)
        np.testing.assert_allclose(a[FULL+["y"]],old[FULL+["y"]])
        t=read("dc14_tuning")
        self.assertEqual(len(t),9)
        self.assertTrue((t.train_end<t.valid_start).all())
        self.assertLess(t.valid_end.max(),"2012-07-01")
        self.assertEqual(t.groupby("leaves").regret.mean().idxmin(),8)
        self.assertTrue(t.chosen.equals(t.leaves.eq(8)))

    def test_seasonal_baseline_and_calendar(self):
        self.assertEqual(digest(ROOT/"data/dc14_hourly.csv"),
                         "762090f064effcf965b5aa965a27bda7754a8418a5f91763e7b48fe0e00a92be")
        self.assertEqual(digest(ROOT/"data/dc14_evenings.csv"),
                         "c2013b5d314e4c7dd42df6e9c1a1c505da6287e125eed43bffa08deba47d8ec5")
        h,eve=inputs()
        z=read("dc14_windows")
        dt=pd.to_datetime(z.date)
        self.assertEqual(len(z),184*15)
        for lag,col in [(0,"y"),(7,"week"),(364,"52 weeks")]:
            old=dt-pd.to_timedelta(lag,unit="D")
            y=h.reindex(old).to_numpy()
            k=z.start.to_numpy()-6
            expected=(y[:,:-1]+y[:,1:])[np.arange(len(y)),k]
            np.testing.assert_array_equal(expected,z[col])
        when=dt-pd.Timedelta(hours=3)
        np.testing.assert_allclose(eve.reindex(when),z[["temp21","hum21","wind21","sky21"]])
        self.assertEqual(z[z.holiday==1].date.nunique(),6)
        self.assertTrue(z[z.date=="2014-12-26"].workingday.eq(1).all())

    def test_new_period_future_perturbation(self):
        h,eve=inputs()
        original=windows(h,eve)
        cutoff=pd.Timestamp("2014-09-23")
        h.loc[h.index>=cutoff]+=713
        eve.loc[eve.index>=cutoff]=0
        altered=windows(h,eve)
        use=original.date<=cutoff
        np.testing.assert_allclose(original.loc[use,FULL+["seasonal"]],altered.loc[use,FULL+["seasonal"]])
        np.testing.assert_array_equal((altered.y-original.y)[original.date==cutoff],np.repeat(1426,15))

    def test_new_replay_and_closure(self):
        p=read("dc14_windows")
        d=read("dc14_daily")
        self.assertEqual(len(d),184*4)
        for name,part in d.groupby("method"):
            pick=p.loc[p.groupby("date")[name].idxmax()].set_index("date")
            q=part.set_index("date")
            np.testing.assert_array_equal(q.choice,pick.start)
            np.testing.assert_array_equal(q.actual,pick.y)
            np.testing.assert_array_equal(q.peak,p.groupby("date").y.max())
            np.testing.assert_array_equal(q.hit,q.actual*10>=q.peak*9)
            np.testing.assert_allclose(q.mae,(p[name]-p.y).abs().groupby(p.date).mean())
        v=d.pivot(index="date",columns="method",values="actual")
        a=(v.XGB-v["Day type"]).to_numpy()
        ix=blocks(len(v),7,5000,np.random.default_rng(SEED))
        r=read("dc14_gain").iloc[0]
        np.testing.assert_allclose([r["mean"],r.low,r.high],[a.mean(),*np.quantile(a[ix].mean(1),[.025,.975])])
        c=read("dc14_closure").set_index("calendar")
        self.assertEqual(c.choice.tolist(),[17,13])
        dec=p[p.date=="2014-12-26"].set_index("start")
        np.testing.assert_array_equal(c.actual,dec.loc[c.choice,"y"])
        self.assertEqual(dec.y.max(),671)
        self.assertEqual(c.loc["closure","actual"]-c.loc["ordinary","actual"],331)


if __name__=="__main__":
    unittest.main()
