"""Independent checks on the December 19 extension using only bundled files."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from experiment import OUT, ROOT, SEED, FULL, RAW, load, features
from audit import blocks

DATA = ROOT/"data"


def read(name, **kwargs):
    return pd.read_csv(OUT/(name+".csv"), **kwargs)


def draws(n):
    return blocks(n, 7, 5000, np.random.default_rng(SEED))


class Extension(unittest.TestCase):
    def test_selection_precedes_each_outer_fold(self):
        inner = read("nested_candidates")
        outer = read("nested_evaluation")
        self.assertEqual((len(inner), len(outer), outer.chosen.sum()), (630, 70, 20))
        self.assertTrue((inner.valid_days == 28).all() and (outer.valid_days == 70).all())
        for table in [inner, outer]:
            self.assertTrue((table.train_to < table.valid_from).all())
            self.assertLess(table.valid_to.max(), "2012-07-01")
            self.assertTrue(table.loc[table.family.isin(["H11", "A"]), "fields"].str.split().str.len().eq(11).all())
            self.assertEqual(set(table.loc[table.family == "A", "fields"]), {" ".join(RAW)})
            self.assertEqual(set(table.loc[table.family == "H11", "fields"]), {" ".join(RAW[:7]+FULL[11:])})
        self.assertEqual(outer.groupby("fold").train_days.first().tolist(), [166,236,306,376,446])
        for (i, family), a in inner.groupby(["fold", "family"]):
            b = outer[(outer.fold == i) & (outer.family == family)]
            self.assertEqual(a.valid_to.max(), b.train_to.min())
            self.assertLess(a.valid_to.max(), b.valid_from.min())
            self.assertTrue(a.groupby(["option", "leaves"]).inner.nunique().eq(3).all())
            scores = a.groupby(["option", "leaves"], sort=False).regret.mean()
            for row in b.itertuples():
                curve = scores.loc[row.option].sort_index()
                self.assertEqual(curve.idxmin(), row.leaves)
                self.assertAlmostEqual(curve.min(), row.inner_mean)
            winner = b.sort_values(["inner_mean", "leaves"], kind="stable").iloc[0]
            self.assertTrue(winner.chosen)
            self.assertEqual(b.chosen.sum(), 1)
        selected = outer[outer.chosen].pivot(index="fold", columns="family", values="regret")
        self.assertAlmostEqual((selected.A-selected.H11).mean(), 4.41, places=2)
        self.assertAlmostEqual(selected.C.mean(), 43.79, places=2)

    def test_ranking_uses_only_its_own_training_span(self):
        d = features(load())
        for src in ["nested_candidates", "nested_evaluation"]:
            a = read(src)
            for end, group in a[a.family == "B"].groupby("train_to"):
                prefix = d[d.date <= end]
                corr = prefix[FULL+["y"]].corr(method="spearman")["y"].drop("y").abs()
                order = corr.sort_values(ascending=False, kind="stable").index
                self.assertEqual(set(group.option), {"k=2","k=4","k=8"})
                for r in group.itertuples():
                    self.assertEqual(r.fields.split(), list(order[:int(r.option[2:])]))

    def test_faults_reuse_original_choices(self):
        data = pd.read_csv(DATA/"seoul_faults_hourly.csv", parse_dates=["hour"])
        self.assertEqual(list(data), ["hour", "tickets", "rows"])
        self.assertEqual((len(data), data.tickets.sum(), data.rows.sum()), (91*24, 12079, 13233))
        self.assertTrue((data.rows >= data.tickets).all())
        saved = read("seoul_extended", parse_dates=["date"])
        acts = read("fault_daily", parse_dates=["date"])
        self.assertEqual(len(acts), 2*3*80)
        times = saved.pivot(index="date", columns="method", values="choice")
        h = data[data.hour.dt.hour.between(6,21) & data.hour.dt.normalize().isin(times.index)]
        self.assertEqual((len(h), h.tickets.sum(), h.rows.sum()), (1280,7981,8713))
        for unit, expect in [("tickets", [48,36,26]), ("rows", [45,34,26])]:
            hourly = h[unit].to_numpy().reshape(80,16)
            totals = hourly[:,1:] + hourly[:,:-1]
            peaks = totals.max(axis=1)
            self.assertGreater(peaks.min(), 0)
            for name, hits in zip(["Day type", "Profile", "C"], expect):
                rows = acts[(acts.unit == unit) & (acts.method == name)].sort_values("date")
                covered = totals[np.arange(80), times[name].to_numpy()-6]
                np.testing.assert_array_equal(rows.hour, times[name])
                np.testing.assert_array_equal(rows.covered, covered)
                np.testing.assert_array_equal(rows.missed, peaks-covered)
                np.testing.assert_array_equal(rows.hit, 10*covered >= 9*peaks)
                self.assertEqual(rows.hit.sum(), hits)
        x = acts[acts.unit == "tickets"].pivot(index="date", columns="method", values="covered")
        gain = (x.C-x["Day type"]).to_numpy()
        self.assertAlmostEqual(gain.mean(), -2.25)
        np.testing.assert_allclose(np.quantile(gain[draws(80)].mean(1), [.025,.975]), [-3.575,-1.075])

    def test_exclusive_hour_rates(self):
        x = read("fault_alignment", parse_dates=["hour"])
        self.assertAlmostEqual(x.starts.corr(x.tickets, method="spearman"), .814, places=3)
        acted = read("seoul_extended").pivot(index="date", columns="method", values="choice")
        def mask(name):
            age = x.hour.dt.hour.to_numpy().reshape(80,16)-acted[name].to_numpy()[:,None]
            return (age == 0) | (age == 1)
        a, b = mask("Day type"), mask("C")
        ix = draws(80)
        def rate(k):
            self.assertEqual(k.sum(), 55)
            reports = (x.tickets.to_numpy().reshape(80,16)*k).sum(1)
            starts = (x.starts.to_numpy().reshape(80,16)*k).sum(1)
            return 1000*reports.sum()/starts.sum(), 1000*reports[ix].sum(1)/starts[ix].sum(1)
        left, li = rate(a & ~b)
        right, ri = rate(b & ~a)
        gap = read("fault_rate_gap").iloc[0]
        self.assertAlmostEqual(left-right, gap.rule_minus_C)
        np.testing.assert_allclose(np.quantile(li-ri, [.025,.975]), gap[["low","high"]])

    def test_dc_night_before_forecasts(self):
        w = read("dc13_h2_windows", parse_dates=["date"])
        self.assertEqual((w.date.nunique(), len(w)), (184, 2760))
        self.assertEqual(w.date.min(), pd.Timestamp("2013-07-01"))
        self.assertEqual(w.date.max(), pd.Timestamp("2013-12-31"))
        obs = pd.read_csv(DATA/"dca_afternoon.csv", parse_dates=["local"]).set_index("local")
        prior = w.date - pd.Timedelta(days=1)
        np.testing.assert_array_equal(w.prior14, obs.reported.reindex(prior+pd.Timedelta(hours=14)).fillna(0))
        eve = pd.read_csv(DATA/"dc13_h2_evenings.csv", parse_dates=["local"]).set_index("local")
        np.testing.assert_allclose(w[["temp21","hum21","wind21","sky21"]],
                                   eve.reindex(prior+pd.Timedelta(hours=21), method="ffill"))
        cycles = pd.read_csv(DATA/"dc13_h2_forecasts.csv", parse_dates=["runtime","ftime"])
        forecasts = cycles.set_index(["runtime","ftime"]).p06
        zone = "America/New_York"
        runs = prior + pd.Timedelta(hours=12)
        cutoff = (prior+pd.Timedelta(hours=22)).dt.tz_localize(zone).dt.tz_convert(None)
        self.assertEqual(set((cutoff-runs).dt.total_seconds()/3600), {14,15})
        expected = np.zeros(len(w))
        for i in [1,2]:
            end = (w.date+pd.to_timedelta(w.start+i, unit="h")).dt.tz_localize(zone).dt.tz_convert(None)
            expected += forecasts.loc[list(zip(runs, end.dt.ceil("6h")))].to_numpy()/2
        np.testing.assert_allclose(w.p06, expected)

    def test_dc_all_later_decisions(self):
        w = read("dc13_h2_windows")
        a = read("dc13_h2_daily")
        source = pd.read_csv(DATA/"dc13_h2_hourly.csv").cnt.to_numpy().reshape(184,16)
        self.assertEqual(source.sum(), 1310725)
        actual = source[:,1:] + source[:,:-1]
        np.testing.assert_array_equal(w.y, actual.ravel())
        for name, hits in {"Day type":162, "Profile":157, "C":155, "C+P06":139, "C+P06+14":139}.items():
            pred = w[name].to_numpy().reshape(184,15)
            pick = pred.argmax(axis=1)
            chosen = actual[np.arange(184),pick]
            out = a[a.method == name].sort_values("date")
            np.testing.assert_array_equal(out.choice, pick+6)
            np.testing.assert_array_equal(out.regret, actual.max(1)-chosen)
            np.testing.assert_allclose(out.mae, np.abs(actual-pred).mean(1))
            self.assertEqual((chosen*10 >= actual.max(1)*9).sum(), hits)
        np.testing.assert_allclose(w["C+P06"], w["C+P06+14"])
        p = a.pivot(index="date", columns="method", values="regret")
        benefit = (p["Day type"]-p.C).to_numpy()
        self.assertAlmostEqual(benefit.mean(), -16.837, places=3)
        np.testing.assert_allclose(np.quantile(benefit[draws(184)].mean(1), [.025,.975]),
                                   [-31.570788,-5.950951], atol=.000001)

    def test_slices_ties_and_case(self):
        dec = read("dec24").set_index("hr")
        self.assertTrue(dec.workingday.eq(1).all() and dec.holiday.eq(0).all())
        self.assertEqual(dec.loc[[11,12],"cnt"].sum(), 259)
        self.assertTrue(dec.loc[[17,18],"weathersit"].eq(3).all())
        self.assertEqual(dec.loc[[17,18],"cnt"].tolist(), [26,26])
        t = read("replay_slices").pivot(index="sample",columns="group",values="n")
        np.testing.assert_array_equal(t["all"], t.work+t.off)
        self.assertEqual((t["all"]-t.wet-t.dry).to_dict(), {"DC12":0,"DC13a":1,"DC13b":4,"Seoul":0})
        z = read("seoul_windows")
        p = z[z.workingday == 1].pivot(index="date", columns="start", values="C")
        self.assertEqual((p.idxmax(axis=1) == 17).sum(), 39)
        self.assertEqual(((p.idxmax(axis=1) == 17) & (p[18] == p.max(axis=1))).sum(), 31)


if __name__ == "__main__":
    unittest.main()
