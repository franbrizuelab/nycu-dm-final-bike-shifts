"""Reconstruct the evening revision from the original prediction and hourly files."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from features import OUT, load
from audit import blocks


def read(name):
    return pd.read_csv(OUT/(name+".csv"))


class DecisionChecks(unittest.TestCase):
    def test_fixed_hit_definition(self):
        m = read("hit_minima")
        self.assertTrue((m.daily_percent == 90).all())
        self.assertEqual(m.minimum_hits.tolist(), [146,164,64,145,148])
        self.assertTrue(((m.minimum_hits-1)*100 < m.target_percent*m.days).all())
        self.assertTrue((m.minimum_hits*100 >= m.target_percent*m.days).all())
        d = read("daily")
        np.testing.assert_array_equal(d.hit, d.actual*10 >= 9*d.peak)
        h = d.groupby("method").hit.sum()
        self.assertEqual(set(h[h < 146].index), {"Fixed","A"})
        self.assertEqual([h["Day type"], h.Profile, h.C], [161,166,166])

    def test_precision_cost_and_training_scope(self):
        scale = read("decision_scale").iloc[0]
        p = read("paired_checks").iloc[0]
        self.assertEqual((p["first"], p["second"], p.metric), ("Day type","C","regret"))
        self.assertAlmostEqual(p.cvsd, scale.validation_sd)
        self.assertAlmostEqual(p.cvmean, scale.validation_gain)
        data = load()
        self.assertLess(str(data.dteday.max()), "2012-07-01")
        self.assertEqual(data.cnt.sum(), scale.training_starts)
        self.assertEqual(data[data.hr.isin(range(6,22))].cnt.sum(), scale.daytime_starts)
        d = read("daily")
        actual = d.pivot(index="date", columns="method", values="actual")
        shifts = d.pivot(index="date", columns="method", values="choice")
        inc = actual.C - actual["Day type"]
        change = shifts.C != shifts["Day type"]
        self.assertEqual((change.sum(), inc.sum()), (54,256))
        self.assertAlmostEqual(scale.break_even, 256/54)
        idx = blocks(182, 7, 5000, np.random.default_rng(1312))
        se = inc.to_numpy()[idx].mean(axis=1).std(ddof=1)
        self.assertAlmostEqual(scale.bootstrap_se, se)
        self.assertAlmostEqual(scale.normal_mde80, (norm.ppf(.975)+norm.ppf(.80))*se)
        for row in read("decision_cost").itertuples():
            net = inc-change*row.cost_per_change
            self.assertAlmostEqual(row.mean, net.mean())
            np.testing.assert_allclose([row.low,row.high],
                                       np.percentile(net.to_numpy()[idx].mean(1),[2.5,97.5]))
        self.assertEqual((inc-5*change).sum(), -14)

    def test_margin_leaders_and_aggregate(self):
        pred = read("predictions").sort_values(["date","C","start"], ascending=[True,False,True])
        first = pred.groupby("date").head(1).set_index("date")
        runner = pred.groupby("date").nth(1).set_index("date")
        d = read("margin_days").set_index("date")
        np.testing.assert_array_equal(first.start, d.choice)
        np.testing.assert_array_equal(runner.start, d.runner_up)
        np.testing.assert_allclose(100*(1-runner.C/first.C), d.percent, atol=1e-10)
        np.testing.assert_array_equal(d.regret, pred.groupby("date").y.max()-first.y)
        aug = d.loc["2012-08-25"]
        self.assertEqual((aug.choice, aug.runner_up, aug.regret), (15,12,434))
        self.assertEqual([round(aug[k],2) for k in ["top_forecast","second_forecast","gap"]],
                         [1022.97,1021.22,1.75])
        a = d.percent <= 1
        self.assertEqual((a.sum(),d.loc[a,"off"].sum(),d.loc[a,"regret"].sum()), (38,31,2680))
        self.assertEqual(d.regret.sum(),5687)
        np.testing.assert_array_equal(read("margin_bands").days, [24,14,98,46])
        checks = read("margin_checks")
        sans = checks[checks["sample"]=="without Aug 25"].iloc[0]
        self.assertAlmostEqual(sans.close_regret,(2680-434)/37)
        comp = d.groupby(["off", a]).regret.mean().unstack()
        freq = d.off.value_counts(normalize=True)
        expected = ((comp[True]-comp[False])*freq).sum()
        adj = read("margin_adjusted").iloc[0]
        self.assertAlmostEqual(expected, adj.standardized_gap)
        self.assertEqual(adj.valid_draws,4998)
        self.assertLess(adj.low, 0)
        self.assertGreater(adj.high, 0)

    def test_tie_replay_is_local(self):
        x = read("seoul_windows")
        p = x.pivot(index="date",columns="start",values="C")
        t = read("seoul_tie_days").set_index("date")
        d = read("seoul_extended").pivot(index="date",columns="method",values="choice")
        eq = d.C.eq(17) & d["Day type"].eq(18) & p[18].eq(p.max(axis=1))
        self.assertEqual(eq.sum(),31)
        np.testing.assert_array_equal(t.original,d.C)
        np.testing.assert_array_equal(t.rule,d["Day type"])
        np.testing.assert_array_equal(t.replay,np.where(eq,18,d.C))
        self.assertTrue(x[x.date.isin(eq[eq].index)].workingday.eq(1).all())
        self.assertEqual(t.starts_loss.sum(),8199)
        self.assertEqual(t.loc[eq,"starts_loss"].sum(),1170)
        late = d.C.eq(19) & d["Day type"].eq(18)
        self.assertEqual(late.sum(),4)
        self.assertEqual((t.loc[late,"starts_18"]-t.loc[late,"starts_20"]).sum(),3544)
        records = read("fault_alignment")
        records["date"] = records.hour.str[:10]
        records["hr"] = records.hour.str[11:13].astype(int)
        hr = records.pivot(index="date", columns="hr", values="tickets")
        np.testing.assert_array_equal(hr.loc[eq, [17,18,19]].sum(), [253,456,332])
        counts = hr.T.rolling(2).sum().T.iloc[:,1:]
        counts.columns = range(6,21)
        self.assertEqual((counts.max(axis=1) > 0).sum(),80)
        for label, picks, hits, tied_hits in [("C",d.C,26,13), ("replay",t.replay,38,25),
                                               ("rule",d["Day type"],48,25), ("profile",d.Profile,36,17)]:
            y = pd.Series([counts.loc[k,h] for k,h in picks.items()],index=picks.index)
            np.testing.assert_array_equal(y,t["reports_"+label])
            good = 10*y >= 9*counts.max(axis=1)
            self.assertEqual((good.sum(),good[eq].sum()),(hits,tied_hits))
        self.assertEqual((t.reports_replay-t.reports_C).sum(),79)
        self.assertEqual((10*t.starts_C>=9*t.starts_peak).sum(),63)
        self.assertEqual((10*t.starts_replay>=9*t.starts_peak).sum(),63)


if __name__ == "__main__":
    unittest.main()
