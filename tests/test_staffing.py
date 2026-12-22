"""Staffing study, development stage. Reads saved outputs and refits at most two small models."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from staffing import (DEST, ORDER, TREES, FLOOR, frame, folds, rain, agents, scores,
                      staged, predict, inputs, np, pd, CUT, OUT, ROOT)


class Staffing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = frame()
        cls.fit, cls.val = next(iter(folds(cls.d,"outer")))

    def test_rain_was_issued_before_the_decision(self):
        old = pd.read_csv(OUT/"forecast_join.csv",parse_dates=["date","runtime_utc","cutoff_utc"])
        np.testing.assert_allclose(self.d.rain,old.p06)
        lead = (old.cutoff_utc-old.runtime_utc).dt.total_seconds()/3600
        self.assertEqual(set(lead),{14.,15.})
        # Later runs must not matter: corrupt every run from the service date onwards.
        t = pd.read_csv(ROOT/"data/kdca_p06.csv",parse_dates=["runtime","ftime"])
        day = pd.Timestamp("2012-02-24")
        t.loc[t.runtime>=day,"p06"] = 0
        keep = self.d.date <= day
        np.testing.assert_array_equal(rain(self.d,t)[keep],self.d.rain[keep])

    def test_agents_and_scores(self):
        self.assertEqual(agents([-5,0,1,200,201,400],200).tolist(),[0,0,1,1,2,2])
        exact = scores(self.val,self.val.y)
        self.assertTrue(exact[["mae","bias","short_200","idle_200"]].eq(0).all(axis=None))
        self.assertTrue(exact[["within20","within1_200"]].eq(1).all(axis=None))
        over = scores(self.val,self.val.y+200)
        self.assertTrue(np.allclose(over.idle_200,1) and over.short_200.eq(0).all())

    def test_models(self):
        both = staged(self.fit,self.val,"C-ratio",4,.06,TREES)
        for t in TREES:
            np.testing.assert_allclose(both[t],predict(self.fit,self.val,"C-ratio",(4,.06,t)))
        self.assertNotIn("rain",inputs(self.fit,"C-ratio"))
        self.assertEqual(len(inputs(self.fit,"C-ratio+rain")),16)
        self.assertEqual(len(inputs(self.fit,"B")),4)
        self.assertLess((self.d.profile<FLOOR).mean(),.005)

    def test_saved_validation(self):
        for place in [DEST,DEST/"airport"]:
            s = pd.read_csv(place/"search.csv",parse_dates=["fit_end","val_start","val_end"])
            self.assertEqual(len(s),6*3*5*18)
            self.assertTrue(((s.fit_end<s.val_start)&(s.val_end<CUT)).all())
            d = pd.read_csv(place/"daily.csv",parse_dates=["date"])
            self.assertEqual((d.date.nunique(),len(d)),(350,350*len(ORDER)))
            first = d.groupby("fold").date.min()
            for k,g in s[s.outer!="refit"].groupby("outer"):
                self.assertLess(g.val_end.max(),first[int(k)])
            best = s.groupby(["outer","method","leaves","rate","trees"]).mae.mean()
            chosen = pd.read_csv(place/"settings.csv")
            for r in chosen.itertuples():
                self.assertAlmostEqual(best[r.outer,r.method,r.leaves,r.rate,r.trees],
                                       best[r.outer,r.method].min(),places=3)
            wide = d.pivot(index="date",columns="method",values="mae")
            for r in pd.read_csv(place/"paired.csv").itertuples():
                self.assertAlmostEqual((wide[r.reference]-wide[r.method]).mean(),r.mean,places=2)
        # The rules must agree with the frozen study's own validation scores.
        old = pd.read_csv(OUT/"cv.csv").set_index(["method","fold"]).mae
        new = pd.read_csv(DEST/"folds.csv").set_index(["method","fold"]).mae
        for m in ["Fixed","Day type","Last week","Profile"]:
            np.testing.assert_allclose(new[m],old[m],rtol=1e-4)


if __name__=="__main__":
    unittest.main()
