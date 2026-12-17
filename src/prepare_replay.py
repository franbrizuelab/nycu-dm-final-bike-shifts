"""Optional rebuild of compact inputs from official files, separate from scoring."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import argparse
import pandas as pd
from features import ROOT

SOURCES = {
    "trip.zip": "https://s3.amazonaws.com/capitalbikeshare-data/2013-capitalbikeshare-tripdata.zip",
    "obs2.csv": "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=DCA&data=tmpf&data=relh&data=sknt&data=p01i&year1=2011&month1=1&day1=1&year2=2013&month2=7&day2=2&tz=Etc%2FUTC&format=onlycomma&latlon=no&elev=no&missing=M&trace=T&direct=no&report_type=3",
    "mos.csv": "https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?station=KDCA&model=GFS&sts=2012-06-30T00:00Z&ets=2013-07-01T00:00Z&format=csv",
}


def rebuild(cache, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        src = cache / name
        if not src.is_file():
            raise FileNotFoundError(f"Save {url} as {src}")
        print(name, sha256(src.read_bytes()).hexdigest())
    with ZipFile(cache / "trip.zip") as z:
        starts = pd.concat([pd.read_csv(z.open(f"2013Q{q}-capitalbikeshare-tripdata.csv"),
                            usecols=["Start date"])["Start date"] for q in (1, 2)])
    t = pd.to_datetime(starts, format="%Y-%m-%d %H:%M:%S")
    assert t.between("2013-01-01", "2013-06-30 23:59:59").all()
    # Only publish aggregated starts within the service day.
    counts = t.loc[t.dt.hour.between(6, 21)].dt.floor("h").value_counts().sort_index()
    counts.rename_axis("local").rename("cnt").to_csv(destination / "dc2013_hourly.csv")
    print("Trips in Q1 and Q2",len(t),"service hours",len(counts),"service starts",counts.sum())
    w = pd.read_csv(cache / "obs2.csv", parse_dates=["valid"])
    assert set(w.station) == {"DCA"}
    w["local"] = (w.valid.dt.tz_localize("UTC").dt.tz_convert("America/New_York")
                  .dt.tz_localize(None).dt.floor("h"))
    # Last routine observation in the hour. Use the latest available continuous value by 22:00.
    w = w.sort_values("valid").drop_duplicates("local", keep="last").set_index("local")
    obs = w[["tmpf", "relh", "sknt"]].apply(pd.to_numeric, errors="coerce").ffill()
    # A missing precipitation group is not evidence of dry weather.
    obs["reported"] = (w.p01i.eq("T") | (pd.to_numeric(w.p01i,errors="coerce")>0)).astype(int)
    obs = obs.loc[(obs.index.hour==21) & (obs.index.year>=2011) &
                  (obs.index<"2013-06-30")].copy()
    obs.to_csv(destination / "dca_evenings.csv")
    q = w.loc[(w.index>="2013-01-01") & (w.index<"2013-07-01") &
              (w.index.hour>=6) & (w.index.hour<=21),["p01i"]]
    assert set(q.p01i[pd.to_numeric(q.p01i, errors="coerce").isna()]).issubset({"M","T"})
    q.to_csv(destination / "dca_after_scoring.csv")
    m = pd.read_csv(cache / "mos.csv",parse_dates=["runtime","ftime"])
    hrs = (m.ftime-m.runtime).dt.total_seconds()/3600
    fc = m.loc[m.station.eq("KDCA") & m.model.eq("GFS") & m.runtime.dt.hour.eq(12) &
               m.runtime.between("2012-12-31","2013-06-30") & hrs.isin([24,30,36,42]),
               ["runtime","ftime","p06"]].sort_values(["runtime","ftime"])
    assert len(fc)==181*4 and fc.p06.between(0,100).all() and not fc.duplicated(["runtime","ftime"]).any()
    fc.astype({"p06":"int64"}).to_csv(destination / "kdca_p06_2013.csv",index=False)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path, help="Folder with trip.zip, obs2.csv and mos.csv")
    p.add_argument("--destination", type=Path, default=ROOT / "data")
    args=p.parse_args()
    rebuild(args.cache, args.destination)
