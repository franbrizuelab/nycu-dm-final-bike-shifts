"""Run with python -m unittest discover -s tests."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from experiment import (features, load, FULL, HOURS, folds, columns, scores, PLAN,
                        manifest, LOCK, np, pd, json)


class Timing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = load()
        cls.d = features(cls.raw)

    def test_no_lookahead(self):
        cutoff = pd.Timestamp("2012-02-24")
        different = self.raw.copy()
        cut = different.dteday >= cutoff
        different.loc[cut,"cnt"] += 10000
        different.loc[cut,["weathersit","temp","hum","windspeed"]] = 0
        altered = features(different)
        prior = self.d.date <= cutoff
        pd.testing.assert_frame_equal(self.d.loc[prior, FULL], altered.loc[prior, FULL])
        self.assertFalse(self.d.loc[prior,"y"].equals(altered.loc[prior,"y"]))

    def test_slot(self):
        r = self.d.iloc[-1]
        prev = self.raw[self.raw.dteday.eq(r.date-pd.Timedelta(days=1))]
        self.assertEqual(prev.loc[prev.hr.eq(21),"temp"].item(), r.temp21)
        hours = self.raw[self.raw.dteday.eq(r.date) & self.raw.hr.isin([r.start,r.start+1])]
        self.assertEqual(hours.cnt.sum(),r.y)
        self.assertTrue((self.d.profile == self.d.share*self.d.scale).all())

    def test_folds(self):
        seen = set()
        for fit, val in folds(self.d, "outer"):
            self.assertGreater(val.date.min(), fit.date.max())
            self.assertFalse(seen.intersection(val.date))
            seen.update(val.date)
            self.assertTrue((val.groupby("date").size()==len(HOURS)).all())
            for earlier, later in folds(fit, "inner"):
                self.assertLess(earlier.date.max(),later.date.min())
                self.assertLess(later.date.max(),val.date.min())
                self.assertEqual(len(columns(earlier,"B")),4)
        self.assertEqual(len(seen),350)

    def test_scoring(self):
        exact = scores(self.d,self.d.y)
        self.assertTrue(exact.regret.eq(0).all() and exact.mae.eq(0).all() and exact.hit.eq(1).all())
        self.assertTrue(scores(self.d,np.zeros(len(self.d))).choice.eq(6).all())

    def test_freeze(self):
        if LOCK.exists():
            frozen = json.loads(LOCK.read_text())
            self.assertEqual(frozen["plan"],PLAN)
            self.assertEqual(frozen["sources"],manifest())
            self.assertEqual(frozen["top4"],columns(self.d,"B"))


if __name__ == "__main__":
    unittest.main()
