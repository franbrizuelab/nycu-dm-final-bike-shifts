"""Reconstruct all published decisions directly from predictions. No fitting."""
from pathlib import Path
import numpy as np
import pandas as pd
from features import OUT, ROOT, load, START, CUT

def check():
    read = lambda name: pd.read_csv(OUT / (name+".csv"), parse_dates=["date"])
    p, daily = read("predictions"), read("daily")
    raw = load(final=True)
    h = raw[raw.hr.between(6,21)].pivot(index="dteday", columns="hr", values="cnt").dropna()
    test = h[h.index>=CUT]
    assert len(h.loc[(h.index>=START) & (h.index<CUT)]) == 516
    assert len(test) == 182 and len(p) == 2730 and len(daily) == 182*9
    np.testing.assert_array_equal(p.y.to_numpy(),(test.values[:,:-1]+test.values[:,1:]).ravel())
    for m in daily.method.unique():
        g = daily[daily.method.eq(m)].set_index("date")
        selected = p.loc[p.groupby("date")[m].idxmax()].set_index("date")
        peak = p.groupby("date").y.max()
        actual = selected.y
        np.testing.assert_array_equal(g.index,peak.index)
        np.testing.assert_array_equal(g.choice,selected.start)
        np.testing.assert_array_equal(g.actual,actual)
        np.testing.assert_array_equal(g.regret,peak-actual)
        np.testing.assert_array_equal(g.hit,actual>=.9*peak)
        np.testing.assert_allclose(g.mae,(p[m]-p.y).abs().groupby(p.date).mean())
    wide = daily.pivot(index="date",columns="method",values="regret")
    assert round((wide["Day type"]-wide.C).mean(),2)==1.41
    assert daily[daily.method.eq("C")].hit.sum()==166
    assert daily[daily.method.eq("Day type")].hit.sum()==161
    assert wide.C.idxmax()==pd.Timestamp("2012-08-25") and wide.C.max()==434
    cases = read("errors")
    i = (p.y - p.C).abs().nlargest(3).index
    np.testing.assert_allclose(cases.error.iloc[:3],(p.y-p.C).loc[i])
    print("Confirmed 2,730 observed windows, 1,638 policy decisions, scores and top errors.")

if __name__ == "__main__":
    check()
