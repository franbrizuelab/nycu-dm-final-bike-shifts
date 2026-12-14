"""Build complete daily menus. At 22:00 local time set tomorrow's 2h shift."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
BUNDLE = ROOT / "data/bike-sharing.zip"
DIGEST = "b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"
START = "2011-01-29"
CUT = "2012-07-01"
HOURS = np.arange(6, 21)
RAW = ["start", "weekday", "workingday", "holiday", "mnth", "season", "yr",
       "temp21", "hum21", "wind21", "sky21"]
ADDED = ["week", "share", "scale", "profile"]
FULL = RAW + ADDED


def load(final=False):
    if sha256(BUNDLE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected the original UCI archive, see data/README.md.")
    with ZipFile(BUNDLE) as z:
        df = pd.read_csv(z.open("hour.csv"), parse_dates=["dteday"])
    if not final:
        df = df.loc[df.dteday < CUT].copy()
    assert not df.duplicated(["dteday", "hr"]).any()
    return df


def features(df):
    grid = pd.date_range(df.dteday.min(), df.dteday.max(), name="date")
    meta = ["weekday", "workingday", "holiday", "mnth", "season", "yr"]
    cal = df.groupby("dteday")[meta].first().reindex(grid)
    assert not cal.isna().any().any()
    # No count or weather from the forecast date enters the calendar.
    assert (cal.weekday == (cal.index.dayofweek + 1) % 7).all()
    assert (cal.workingday == ((cal.weekday.between(1, 5)) & (cal.holiday == 0))).all()
    w = df.loc[df.hr.eq(21)].set_index("dteday")[["temp", "hum", "windspeed", "weathersit"]]
    w.columns = RAW[-4:]
    yesterday = w.reindex(grid).shift(1).ffill()
    counts = df.pivot(index="dteday", columns="hr", values="cnt").reindex(index=grid, columns=range(6,22))
    valid = counts.notna().all(axis=1)
    # Ignore partial menus for history too. Always shift on a dense calendar.
    counts.loc[~valid, :] = np.nan
    slots = (counts + counts.shift(-1, axis=1))[HOURS]
    total = counts.sum(axis=1, min_count=16)
    share = slots.div(total, axis=0)
    prior_week = slots.shift(7)
    pieces = []
    for kind in (0, 1):
        match = cal.workingday.eq(kind)
        # Each past date has equal weight in the typical daily shape.
        shape = share.where(match, axis=0).shift(1).rolling(28, min_periods=1).mean()
        scale = total.where(match).shift(1).rolling(14, min_periods=1).mean()
        profile = shape.mul(scale, axis=0)
        for start in HOURS:
            a = cal.join(yesterday)
            a["start"] = int(start)
            a["share"] = shape[start]
            a["scale"] = scale
            a["profile"] = profile[start]
            a["week"] = prior_week[start].fillna(profile[start])
            a["fallback"] = prior_week[start].isna()
            a["y"] = slots[start]
            pieces.append(a.loc[match & valid & (grid >= START)])
    data = pd.concat(pieces).reset_index().sort_values(["date", "start"]).reset_index(drop=True)
    assert not data[FULL + ["y"]].isna().any().any()
    assert data.groupby("date").size().eq(len(HOURS)).all()
    return data


def menus(d, values):
    """Input must be ordered by date then start."""
    assert np.array_equal(d.start.to_numpy().reshape(-1, len(HOURS))[0], HOURS)
    return np.asarray(values).reshape(-1, len(HOURS))


if __name__ == "__main__":
    raw = load()
    d = features(raw)
    print(len(raw), "hours", d.shape, "training starts")
    print(d.groupby(["workingday","start"]).y.mean().unstack(0).round(1))
    corr = d[FULL + ["y"]].corr(method="spearman")
    print(corr.y.round(3).sort_values(ascending=False))
    print(corr.loc[ADDED, ADDED].round(3))
    print("Other pairs above 0.6:", [(a, b, round(corr.loc[a,b], 3)) for j,a in enumerate(RAW)
                                     for b in FULL[j+1:] if abs(corr.loc[a,b]) > .6])
    print(d.groupby("workingday").date.nunique())
    print(d.groupby("workingday").apply(lambda g: pd.Series({
        "week MAE": (g.y-g.week).abs().mean(),
        "profile MAE": (g.y-g.profile).abs().mean()}),include_groups=False))
    print("Working status changed from one week earlier:")
    changed = raw.groupby("dteday").workingday.first().diff(7).abs().eq(1)
    print(d.groupby(d.date.map(changed)).apply(lambda g: pd.Series({
        "days":g.date.nunique(),"week MAE": (g.y-g.week).abs().mean(),
        "profile MAE": (g.y-g.profile).abs().mean()}),include_groups=False))
    print("Yesterday weather missing after warm-up",len(pd.date_range(START,raw.dteday.max()).difference(
        raw.loc[raw.hr.eq(21),"dteday"] + pd.Timedelta(days=1))))
    corr.to_csv(OUT / "train_spearman.csv")
    d.groupby(["workingday","start"]).y.agg(["mean", "std", "size"]).to_csv(OUT/"train_curve.csv")

