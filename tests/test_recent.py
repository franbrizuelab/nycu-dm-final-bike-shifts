"""Leak and alignment checks on development data, then arithmetic checks of saved test results."""
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
import recent
from recent import np, pd, ROOT, SETS, frame, outer, inner

DAY = pd.Timestamp("2024-06-12")
read_csv = pd.read_csv


def corrupted(path, **k):
    """Scramble everything that could not be known at 22:00 on the night before DAY."""
    t = read_csv(path,**k)
    name = Path(path).name
    if "hourly" in name:
        t.loc[t.local>=DAY,["starts","casual","electric"]] = 999
    elif "weather" in name:
        t.loc[t.local>=DAY,["tmpf","relh","sknt","precip"]] = 7
    elif "forecasts" in name:
        t.loc[t.date>DAY,recent.WX] = 5
    return t


class Recent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d, cls.wet, cls.skipped = frame(["dev"])

    def test_no_lookahead(self):
        with mock.patch.object(recent.pd,"read_csv",corrupted):
            other, _, _ = frame(["dev"])
        cols = SETS["+recent"]
        keep = self.d.date<=DAY
        pd.testing.assert_frame_equal(self.d.loc[keep,cols],other.loc[other.date<=DAY,cols])
        self.assertFalse(self.d.loc[self.d.date.eq(DAY),"y"].equals(other.loc[other.date.eq(DAY),"y"]))

    def test_forecasts_precede_the_decision(self):
        f = read_csv(ROOT/"data/recent_dev_forecasts.csv",parse_dates=["date","runtime","ftime"])
        r = f.groupby("date").runtime.agg(["first","nunique"])
        self.assertTrue(r["nunique"].eq(1).all())
        night = (r.index-pd.Timedelta(hours=2)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
        lead = (night-pd.DatetimeIndex(r["first"])).total_seconds()/3600
        self.assertTrue((lead>=4).all())
        self.assertLess(lead.max(),24)

    def test_history_by_hand(self):
        h = read_csv(ROOT/"data/recent_dev_hourly.csv",parse_dates=["local"]).set_index("local").starts
        row = self.d[(self.d.date==DAY)&(self.d.start==17)].iloc[0]
        self.assertEqual(row.y,h[DAY+pd.Timedelta(hours=17)]+h[DAY+pd.Timedelta(hours=18)])
        cal = self.d.groupby("date").workingday.first()
        past = cal[(cal.index<DAY)&cal.eq(1)].index
        total = {x:h[x+pd.Timedelta(hours=6):x+pd.Timedelta(hours=21)].sum() for x in past[past>=DAY-pd.Timedelta(days=28)]}
        share = np.mean([(h[x+pd.Timedelta(hours=17)]+h[x+pd.Timedelta(hours=18)])/t for x,t in total.items()])
        scale = np.mean([t for x,t in total.items() if x>=DAY-pd.Timedelta(days=14)])
        self.assertAlmostEqual(row.profile,share*scale,places=6)

    def test_folds_and_calendar(self):
        seen = 0
        for _,a,b in outer(self.d,"dev"):
            self.assertLess(a.date.max(),b.date.min())
            seen += b.date.nunique()
            for x,y in inner(a):
                self.assertLess(x.date.max(),y.date.min())
                self.assertLess(y.date.max(),b.date.min())
                self.assertEqual(y.date.nunique(),56)
        self.assertEqual(seen,731)
        off = set(self.d[self.d.holiday.eq(1)].date.dt.strftime("%F"))
        self.assertTrue({"2022-04-15","2023-04-17","2024-06-19","2025-07-04","2022-12-26"}<=off)
        self.assertLess(self.d.date.max(),pd.Timestamp("2025-12-01"))

    def test_saved_results(self):
        for period,days in [("dev",731),("test",365)]:
            out = recent.DEST/period
            p = read_csv(out/"predictions.csv",parse_dates=["date"])
            day = read_csv(out/"daily.csv",parse_dates=["date"])
            self.assertEqual((p.date.nunique(),len(p)),(days,days*15))
            wide = day.pivot(index="date",columns="method",values="mae")
            for m,c in [("Profile","profile"),("Linear","Linear"),("+recent","+recent")]:
                np.testing.assert_allclose((p[c]-p.y).abs().groupby(p.date).mean(),wide[m],rtol=1e-4)
            s = read_csv(out/"search.csv",parse_dates=["fit_end","val_start","val_end"])
            self.assertTrue((s.fit_end<s.val_start).all())
            self.assertTrue((s.val_end<pd.to_datetime(s.stage)).all())
            h = read_csv(ROOT/f"data/recent_{period}_hourly.csv",parse_dates=["local"]).set_index("local").starts
            t = p.date+pd.to_timedelta(p.start,unit="h")
            np.testing.assert_array_equal(p.y,h.reindex(t).to_numpy()+h.reindex(t+pd.Timedelta(hours=1)).to_numpy())
        r = read_csv(out/"paired.csv").query("reference=='Profile'").set_index("method").loc["+recent"]
        self.assertEqual(r.reference,"Profile")
        self.assertAlmostEqual((wide.Profile-wide["+recent"]).mean(),r["mean"],places=2)
        self.assertTrue(r.low>0 and r.percent>=15)

    def test_feature_comparison(self):
        import recent_ablation as ab
        self.assertEqual((len(ab.A),len(ab.ALL)),(18,36))
        self.assertFalse(set(ab.A)&{"week","share","scale","profile",*recent.ANOM,*recent.RECENT})
        # Set B is chosen from the training rows alone.
        fit = self.d[self.d.date<"2024-01-01"]
        for t in ab.TARGETS:
            self.assertEqual(len(ab.columns(fit,"B",t)),18)
        for period,days in [("dev",731),("test",365)]:
            out = recent.DEST/"ablation"/period
            day = read_csv(out/"daily.csv")
            wide = day.pivot(index="date",columns=["set","target"],values="mae")
            self.assertEqual(wide.shape,(days,6))
            main = read_csv(recent.DEST/period/"daily.csv").query("method=='+recent'").set_index("date").mae
            np.testing.assert_allclose(wide[("C","relative")],main.reindex(wide.index),rtol=1e-4)
            g = read_csv(out/"paired.csv").set_index(["reference","method"])["mean"]
            self.assertAlmostEqual((wide[("A","direct")]-wide[("C","direct")]).mean(),g[("A/direct","C/direct")],places=2)

    def test_added_checks(self):
        import recent_checks as ck
        out = ck.OUT
        # Independent noise with a clear mean is found, pure noise is not.
        noise = np.random.default_rng(1).normal(size=365)
        self.assertLess(ck.dm(noise+1)[1],.001)
        self.assertAlmostEqual(ck.dm(noise)[0],-ck.dm(-noise)[0])
        # At 200 rentals per agent the load table repeats the published roster cost and share within one agent.
        cost = read_csv(out/"load_cost.csv").set_index(["load","ratio"])
        old = read_csv(recent.DEST/"test/costs.csv").query("reference=='Profile + buffer'").set_index("ratio")
        for k in (1,3,5):
            self.assertAlmostEqual(cost.loc[(200,k),"model"],old.model_cost[k],places=3)
            self.assertAlmostEqual(cost.loc[(200,k),"mean"],old["mean"][k],places=3)
        # The primary gain is the published one, and each check covers every season.
        t = read_csv(out/"tests.csv").set_index(["period","reference","method"])
        self.assertAlmostEqual(t.loc[("test","Profile","+recent"),"mean"],153.181,places=2)
        self.assertEqual(set(t.loc["dev"].seasons)|set(t.loc["test"].seasons),{8,4})
        # One shift by hand.
        p = read_csv(recent.DEST/"test/predictions.csv")
        got = p.loc[p.groupby("date")["+recent"].idxmax(),"y"].mean()
        one = read_csv(out/"one_shift.csv").set_index(["period","method"])
        self.assertAlmostEqual(got,one.loc[("test","Final"),"covered"],places=1)


if __name__=="__main__":
    unittest.main()
