"""Optional offline rebuild of the two small inputs from the 2014 public archives."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import pandas as pd

SOURCES = {"trips.zip":"7467d6b356ba527b4e1b1d77d4bb5581c026736c67910c7a6215124a140fbdd9",
           "dca14.csv":"5b852a4a07be91b6f24e2ec907e56972f12613505547918383ad718cca669a5c"}


def prepare(src, dest):
    for name,expected in SOURCES.items():
        assert sha256((src/name).read_bytes()).hexdigest()==expected, name
    dest.mkdir(parents=True,exist_ok=True)
    counts=[]
    with ZipFile(src/"trips.zip") as z:
        for q in range(1,5):
            name=f"2014Q{q}-capitalbikeshare-tripdata.csv"
            with z.open(name) as srcfile:
                for batch in pd.read_csv(srcfile,usecols=["Start date"],chunksize=100000):
                    t=pd.to_datetime(batch["Start date"],format="%Y-%m-%d %H:%M:%S")
                    assert t.dt.year.eq(2014).all()
                    # Keep only the 28-day warmup, scoring period and January 1 for the 52-week lag.
                    use=((t>="2014-06-03")|(t<"2014-01-02"))&t.dt.hour.between(6,21)
                    counts.append(t[use].dt.floor("h").value_counts())
    x=pd.concat(counts).groupby(level=0).sum().sort_index()
    x.rename_axis("local").rename("cnt").to_csv(dest/"dc14_hourly.csv")
    print("Observed hours including historical inputs",len(x),"starts",x.sum())
    w=pd.read_csv(src/"dca14.csv",parse_dates=["valid"])
    assert set(w.station)=={"DCA"}
    w["local"]=w.valid.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None).dt.floor("h")
    w=w.sort_values("valid").drop_duplicates("local",keep="last").set_index("local")
    obs=w[["tmpf","relh","sknt"]].apply(pd.to_numeric,errors="coerce").ffill()
    obs["reported"]=(w.p01i.eq("T")|pd.to_numeric(w.p01i,errors="coerce").gt(0)).astype(int)
    nights=pd.date_range("2014-06-30 21:00","2014-12-30 21:00",freq="D",name="local")
    print("Missing scheduled evening records",len(nights.difference(obs.index)))
    eve=obs.loc[obs.index.hour==21].reindex(nights,method="ffill")
    assert not eve.isna().any().any()
    eve.to_csv(dest/"dc14_evenings.csv")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("--destination",type=Path,default=Path(__file__).resolve().parents[1]/"data")
    args=parser.parse_args()
    prepare(args.source,args.destination)
