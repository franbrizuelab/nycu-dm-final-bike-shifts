"""Optional rebuild of the December 19 aggregates from the four original public files."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import argparse
import pandas as pd
from features import ROOT

ORIGINALS = {
    "seoul_faults.xlsx":"80ef681bdecfa70bc0d28afb40171bc3e16e7c9ae52f90dab038538749e5bb74",
    "trip.zip":"722a0ac4900f66a4dc93a8460e6cf36b9d94431fd096302c61db178a331fbdd4",
    "obs.csv":"04145fbdfc3446e0ec6432b467bf77fc8f6ecc14c958899e83572a03679036b4",
    "mos.csv":"08429fd39bd3e51c553f2d3f7082c1bbb384862ad2ad91cd0ce1e0ae7e294384"
}


def seoul(src, dest):
    # Open source only for optional rebuilding. No bike-level records are exported.
    import openpyxl
    wb=openpyxl.load_workbook(src/"seoul_faults.xlsx",read_only=True,data_only=True)
    try:
        a=pd.DataFrame(wb.active.iter_rows(min_row=2,max_col=3,values_only=True),
                       columns=["bike","time","category"])
    finally:
        wb.close()
    assert len(a)==181592 and not a.isna().any().any()
    a=a[(a.time>="2018-09-01") & (a.time<"2018-12-01")].copy()
    assert len(a)==13233
    a["hour"]=a.time.dt.floor("h")
    a["tickets"]=(~a.duplicated(["bike","time"])).astype(int)
    a["rows"]=1
    grid=pd.date_range("2018-09-01","2018-11-30 23:00",freq="h",name="hour")
    counts=a.groupby("hour")[["tickets","rows"]].sum().reindex(grid,fill_value=0)
    assert counts.tickets.sum()==12079
    counts.to_csv(dest/"seoul_faults_hourly.csv")


def dc(src, dest):
    with ZipFile(src/"trip.zip") as z:
        t=pd.concat([pd.to_datetime(pd.read_csv(z.open(f"2013Q{q}-capitalbikeshare-tripdata.csv"),
                     usecols=["Start date"])["Start date"],format="%Y-%m-%d %H:%M:%S")
                     for q in (3,4)])
    assert t.between("2013-07-01","2013-12-31 23:59:59").all()
    counts=t[t.dt.hour.between(6,21)].dt.floor("h").value_counts().sort_index()
    counts.rename_axis("local").rename("cnt").to_csv(dest/"dc13_h2_hourly.csv")
    print("Trips",len(t),"service hours",len(counts),"service starts",counts.sum())
    w=pd.read_csv(src/"obs.csv",parse_dates=["valid"])
    assert set(w.station)=={"DCA"}
    w["local"]=w.valid.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None).dt.floor("h")
    w=w.sort_values("valid").drop_duplicates("local",keep="last").set_index("local")
    obs=w[["tmpf","relh","sknt"]].apply(pd.to_numeric,errors="coerce").ffill()
    obs["reported"]=(w.p01i.eq("T") | pd.to_numeric(w.p01i,errors="coerce").gt(0)).astype(int)
    late=obs.loc[(obs.index.hour==21)&(obs.index>="2013-06-30")&(obs.index<"2013-12-31")]
    late.to_csv(dest/"dc13_h2_evenings.csv")
    early=obs.loc[(obs.index.hour==14)&(obs.index>="2011-01-01")&(obs.index<"2013-12-31"),["reported"]]
    early.to_csv(dest/"dca_afternoon.csv")
    mask=(w.index>="2013-07-01")&(w.index<"2014-01-01")&(w.index.hour>=6)&(w.index.hour<=21)
    w.loc[mask,["p01i"]].to_csv(dest/"dc13_h2_postscore.csv")
    m=pd.read_csv(src/"mos.csv",parse_dates=["runtime","ftime"])
    lead=(m.ftime-m.runtime).dt.total_seconds()/3600
    fc=m.loc[m.station.eq("KDCA")&m.model.eq("GFS")&m.runtime.dt.hour.eq(12)&
             m.runtime.between("2013-06-30","2013-12-31")&lead.isin([24,30,36,42]),
             ["runtime","ftime","p06"]].sort_values(["runtime","ftime"])
    assert len(fc)==184*4 and fc.p06.between(0,100).all() and not fc.duplicated(["runtime","ftime"]).any()
    fc.astype({"p06":"int64"}).to_csv(dest/"dc13_h2_forecasts.csv",index=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--destination",type=Path,default=ROOT/"data")
    a=p.parse_args()
    a.destination.mkdir(parents=True,exist_ok=True)
    for f,digest in ORIGINALS.items():
        if sha256((a.source/f).read_bytes()).hexdigest()!=digest:
            raise ValueError(f"Unexpected source version: {f}. See data/README.md")
    seoul(a.source,a.destination)
    dc(a.source,a.destination)
