"""Independent checks for the tables and secondary analyses in the revision."""
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))

from experiment import PLAN, OUT, CUT, METRICS
from audit import blocks,interval
import numpy as np
import pandas as pd


def read(name, **kwargs):
    return pd.read_csv(OUT/(name+".csv"),**kwargs)


class Revision(unittest.TestCase):
    def test_cutoff_perturbations(self):
        a=read("cutoff_checks")
        self.assertEqual(len(a),698)
        self.assertTrue(a.cutoff.is_unique and a.cutoff.is_monotonic_increasing)
        self.assertTrue((a.changed_features==0).all() and (a.altered_targets==15).all())
        np.testing.assert_array_equal(a.prefix_windows,np.arange(1,699)*15)

    def test_table_and_paired_contrasts(self):
        raw=read("daily")
        draws=blocks(182,7,5000,np.random.default_rng(PLAN["seed"]))
        level=read("test_levels")
        self.assertEqual(len(level),27)
        for _,r in level.iterrows():
            d=raw[raw.method==r.method].sort_values("date")
            v=interval(d[r.metric],draws)
            np.testing.assert_allclose([r['mean'],r.low,r.high],[v['mean'],v['low'],v['high']])
        pairs=read("paired_checks")
        for _,r in pairs.iterrows():
            g=raw.pivot(index="date",columns="method",values=r.metric)
            v=interval(g[r['first']]-g[r.second],draws)
            np.testing.assert_allclose([r['mean'],r.low,r.high],[v['mean'],v['low'],v['high']])
        choice=raw.pivot(index="date",columns="method",values="choice")
        actual=raw.pivot(index="date",columns="method",values="actual")
        swaps=choice.C!=choice['Day type']
        self.assertEqual(int(swaps.sum()),54)
        self.assertEqual(int((actual.C-actual['Day type']).sum()),256)
        self.assertEqual(int((actual.C>actual['Day type']).sum()),26)
        self.assertEqual(int((actual.C<actual['Day type']).sum()),28)
        p=pairs[(pairs['first']=="Day type")&(pairs.second=="C")&(pairs.metric=="regret")]
        self.assertEqual(p.cv_signed_rank_p.item(),.625)
        thresh=read("hit_thresholds")
        self.assertEqual(thresh[(thresh.level==95)&(thresh.method=="C")]['sum'].item(),150)
        self.assertEqual(thresh[(thresh.level==95)&(thresh.method=="Day type")]['sum'].item(),147)

    def test_weather_alignment(self):
        f=read("forecast_join",parse_dates=['date','runtime_utc','cutoff_utc','end0_utc','end1_utc'])
        self.assertEqual(len(f),7740)
        self.assertTrue(f.date.lt(pd.Timestamp(CUT)).all())
        self.assertEqual(set((f.cutoff_utc-f.runtime_utc).dt.total_seconds()/3600),{14.,15.})
        for h in [0,1]:
            local=f.date+pd.to_timedelta(f.start+h,unit='h')
            start=local.dt.tz_localize('America/New_York').dt.tz_convert("UTC").dt.tz_localize(None)
            distance=(f[f'end{h}_utc']-start).dt.total_seconds()/3600
            self.assertTrue(distance.between(1,6).all())
        np.testing.assert_allclose(f.p06,(f.p0+f.p1)/2)

    def test_paired_weather_and_settings(self):
        d=read("weather_daily")
        self.assertTrue(d.date.lt(CUT).all())
        self.assertEqual(d.groupby(['date','method']).ngroups,700)
        self.assertEqual(d[d.wet].date.nunique(),114)
        c=d[d.method.eq("C")].groupby("fold")[METRICS].mean()
        locked=read("cv").query("method=='C'").set_index('fold')[METRICS]
        np.testing.assert_allclose(c,locked)
        self.assertEqual(d[d.wet & d.method.eq('C')].hit.sum(),79)
        self.assertEqual(d[d.wet & d.method.eq('C+P06')].hit.sum(),78)
        sens=read("sensitivity_folds")
        self.assertEqual(len(sens),50)
        self.assertTrue((sens[sens.setting!="C+P06"].groupby('fold').leaves.nunique()==1).all())
        w=read("weather_tuning")
        self.assertEqual(len(w),45)
        self.assertTrue((w.fit_end<w.val_start).all() and (w.val_end<CUT).all())
        edges=read('cv').query("method=='C'").set_index('fold').valid_from
        self.assertTrue((w.val_end<w.fold.map(edges)).all())
        for metric in METRICS:
            tab=read('weather_effects').query("outcome==@metric").set_index('group')
            self.assertAlmostEqual(tab.loc['all','gain'],tab.loc[['wet','dry'],'overall_contribution'].sum())

    def test_error_cases_and_shift(self):
        cases=read('decision_cases')
        self.assertEqual(cases.choice.tolist(),[17,17,12])
        self.assertEqual(cases.regret.tolist(),[0,207,16])
        np.testing.assert_allclose(cases.peak-cases.actual,cases.regret)
        self.assertEqual(cases.error.round().tolist(),[-942,-863,-790])
        merged=read('daily').merge(read('context'),on="date",validate="many_to_one")
        for name,n in [('C',47),('Day type',42)]:
            wet=merged[merged.wet & merged.method.eq(name)]
            self.assertEqual(len(wet),57)
            self.assertEqual(wet.hit.sum(),n)

    def test_seoul_results(self):
        d=read("seoul_daily")
        self.assertEqual(d.date.nunique(),80)
        self.assertEqual(len(d),160)
        self.assertTrue(d.date.between("2018-09-01","2018-11-30").all())
        base=d[d.method.eq("Day type")]
        self.assertTrue((base.choice==17+base.workingday).all())
        for name,s in [("Day type",70),("Profile",68)]:
            m=d[d.method==name]
            np.testing.assert_array_equal(m.regret,m.peak-m.actual)
            np.testing.assert_array_equal(m.hit,(m.actual>=m.peak*.90).astype(int))
            self.assertEqual(m.hit.sum(),s)
        gap=read('seoul_differences').set_index('metric')
        self.assertAlmostEqual(gap.loc['regret','mean'],-10.275)
        self.assertLess(gap.loc['regret','low'],0)
        self.assertGreater(gap.loc['regret','high'],0)
        self.assertGreater(gap.loc['mae','low'],0)


if __name__=="__main__":
    unittest.main()
