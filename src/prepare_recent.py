"""Rebuild the compact 2021-2026 inputs from public archives. See data/README.md.

INPUT/trips holds YYYYMM-capitalbikeshare-tripdata.zip. INPUT/wx holds NBS-*.csv and asos*.csv.
Only months inside the chosen period are opened, so the test year stays closed until it is needed.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZipFile
import pandas as pd

PERIODS = {"dev":("2021-12-01","2025-11-30"), "test":("2025-12-01","2026-11-30")}
ZONE = "America/New_York"
FIELDS = ["tmp","dpt","wsp","gst","sky","p06","q06"]
LAG = pd.Timedelta(hours=4)         # assumed release delay, applied to every run


def trips(path):
    parts = []
    with ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".csv") and "MACOSX" not in n]
        for n in names:
            with z.open(n) as f:
                parts.append(pd.read_csv(f,usecols=["ride_id","rideable_type","started_at","member_casual"],
                                         dtype=str))
    t = pd.concat(parts)
    rows = len(t)
    t = t.drop_duplicates("ride_id")
    hour = pd.to_datetime(t.started_at,format="ISO8601").dt.floor("h")
    out = pd.DataFrame(dict(starts=1,casual=t.member_casual.eq("casual").astype(int),
                            electric=t.rideable_type.eq("electric_bike").astype(int))).groupby(hour.to_numpy()).sum()
    return path.name, rows, rows-len(t), sorted(t.rideable_type.unique()), out


def forecasts(files, days):
    """For each service date keep the newest blend run that was out by 22:00 the night before."""
    f = pd.concat([pd.read_csv(p,usecols=["runtime","ftime",*FIELDS],parse_dates=["runtime","ftime"])
                   for p in files]).drop_duplicates(["runtime","ftime"],keep="last")
    night = (days-pd.Timedelta(hours=2)).tz_localize(ZONE).tz_convert("UTC").tz_localize(None)
    runs = pd.DataFrame(dict(runtime=pd.DatetimeIndex(sorted(f.runtime.unique()))))
    pick = pd.merge_asof(pd.DataFrame(dict(date=days,limit=night-LAG)),runs,left_on="limit",
                         right_on="runtime",direction="backward")
    out = pick[["date","runtime"]].merge(f,on="runtime")
    begin = (out.date+pd.Timedelta(hours=6)).dt.tz_localize(ZONE).dt.tz_convert("UTC").dt.tz_localize(None)
    # Service hours 06:00-22:00 plus the reports needed to interpolate or close a 6h block.
    keep = (out.ftime>=begin-pd.Timedelta(hours=3)) & (out.ftime<=begin+pd.Timedelta(hours=21))
    return out[keep].sort_values(["date","ftime"])


def weather(files):
    w = pd.concat([pd.read_csv(p,parse_dates=["valid"],low_memory=False) for p in files]).sort_values("valid")
    w["local"] = w.valid.dt.tz_localize("UTC").dt.tz_convert(ZONE).dt.tz_localize(None).dt.floor("h")
    w = w.drop_duplicates("local",keep="last").set_index("local")
    out = w[["tmpf","relh","sknt"]].apply(pd.to_numeric,errors="coerce")
    amount = pd.to_numeric(w.p01i.replace("T","0.001"),errors="coerce")
    return out.assign(precip=amount)


def prepare(source, dest, period):
    start, end = PERIODS[period]
    months = pd.date_range(start,end,freq="MS").strftime("%Y%m")
    paths = [source/"trips"/f"{m}-capitalbikeshare-tripdata.zip" for m in months]
    with ProcessPoolExecutor(3) as pool:
        done = list(pool.map(trips,paths))
    for name,rows,dup,kinds,_ in done:
        print(name,"rows",rows,"duplicate ids",dup,kinds)
    x = pd.concat([d[-1] for d in done]).groupby(level=0).sum().sort_index()
    x = x.loc[(x.index>=start)&(x.index<pd.Timestamp(end)+pd.Timedelta(days=1))]
    x.rename_axis("local").to_csv(dest/f"recent_{period}_hourly.csv",lineterminator="\n")
    days = pd.date_range(start,end)
    fc = forecasts(sorted((source/"wx").glob("NBS-*.csv")),days)
    fc.to_csv(dest/f"recent_{period}_forecasts.csv",index=False,lineterminator="\n")
    w = weather(sorted((source/"wx").glob("asos*.csv")))
    w = w.loc[(w.index>=start)&(w.index<pd.Timestamp(end)+pd.Timedelta(days=1))]
    w = w[w.index.hour.isin(range(6,22))]
    w.to_csv(dest/f"recent_{period}_weather.csv",lineterminator="\n")
    print("trips",x.starts.sum(),"hours",len(x),"forecast days",fc.date.nunique(),"of",len(days),"weather hours",len(w))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--period",choices=PERIODS,default="dev")
    p.add_argument("--destination",type=Path,default=Path(__file__).resolve().parents[1]/"data")
    a = p.parse_args()
    prepare(a.source,a.destination,a.period)
