"""Write the staffing paper's table bodies and copy its figures from saved results. No fitting."""
from shutil import copyfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IN, OUT = ROOT/"results/staffing/recent", ROOT/"paper/figures"
NAME = {"Day type":"Day type","Last week":"Last week","Profile":"Profile","Linear":"Linear","C":"Base","C-ratio":"Ratio",
        "+rain":"+ Rain","+forecast":"+ Weather","+anomaly":"+ Change","+recent":"+ Recent (final)"}
read = lambda p, f: pd.read_csv(IN/p/(f+".csv"))
num = lambda v: f"{v:.0f}".replace("-","$-$")
gap = lambda r: f"{num(r['mean'])} [{num(r.low)}, {num(r.high)}]"


def write(name, rows):
    (OUT/f"staffing_{name}.tex").write_text(" \\\\\n".join(" & ".join(r) for r in rows)+" \\\\\n")


def main():
    dev, test = read("dev","summary").set_index("method"), read("test","summary").set_index("method")
    season = read("test","seasons").pivot(index="method",columns="season",values="mae")
    rows = []
    for m,label in NAME.items():
        t = test.loc[m]
        cells = [num(dev.mae_mean[m])+"$\\pm$"+num(dev.mae_std[m]),num(t.mae_mean),*map(num,season.loc[m]),
                 num(100*t.within20_mean),num(100*t.within1_mean),f"{t.short_mean:.2f}",f"{t.idle_mean:.2f}"]
        rows.append([label]+cells)
    # Bold the best value of each column, judged before rounding.
    ids = list(NAME)
    best = [dev.mae_mean[ids].idxmin(),test.mae_mean[ids].idxmin(),*(season.loc[ids,c].idxmin() for c in season),
            test.within20_mean[ids].idxmax(),test.within1_mean[ids].idxmax(),test.short_mean[ids].idxmin(),
            test.idle_mean[ids].idxmin()]
    for j,m in enumerate(best,1):
        i = ids.index(m)
        rows[i][j] = f"\\textbf{{{rows[i][j]}}}"
    rows[3][0] = "\\midrule\n"+rows[3][0]
    write("scores",rows)
    a, b = (read(p,"paired").set_index(["reference","method"]) for p in ["dev","test"])
    pairs = [("Profile","+recent"),("Linear","+recent"),("Profile","C"),("C","C-ratio"),("C-ratio","+rain"),
             ("+rain","+forecast"),("+forecast","+anomaly"),("+anomaly","+recent")]
    short = {**NAME,"+recent":"+ Recent"}
    rows = [[f"{short[x]} $\\to$ {short[y]}"+("$^\\ast$" if i==0 else ""),gap(a.loc[(x,y)]),gap(b.loc[(x,y)])]
            for i,(x,y) in enumerate(pairs)]
    rows[2][0] = "\\midrule\n"+rows[2][0]
    write("steps",rows)
    c = read("test","costs").set_index(["ratio","reference"])
    rows = []
    for k in [1,3,5]:
        p, q = c.loc[(k,"Profile")], c.loc[(k,"Profile + buffer")]
        rows.append([f"{k}:1",f"{p.reference_cost:.2f}",f"{q.reference_cost:.2f}",f"\\textbf{{{q.model_cost:.2f}}}",
                     f"{q['mean']:.2f} [{q.low:.2f}, {q.high:.2f}]",f"{q.percent:.0f}\\%"])
    write("costs",rows)
    i = read("test","importance")
    label = {"All weather forecasts":"All weather forecasts","Forecast vs recent days":"\\quad change from recent days",
             "Forecast level":"\\quad forecast level","Calendar and shift":"Calendar and shift",
             "Recent demand and rider mix":"Recent demand, rider mix","Rental history":"Rental history",
             "Last evening's weather":"Last evening's weather"}
    g = i.set_index("feature")
    write("importance",[[t,gap(g.loc[f])] for f,t in label.items()])
    s = read("test","slices").set_index(["slice","value","method"])["mean"]
    write("slices",[[t,*(num(s[x,v,m]) for m in ["Profile","Linear","+recent"]),
                     f"{100*(1-s[x,v,'+recent']/s[x,v,'Profile']):.0f}\\%"] for t,x,v in
                    [("Workday","workingday",1),("Day off","workingday",0),("Dry day","wet",0),("Wet day","wet",1)]])
    # Own names: paper/figures/pipeline.pdf belongs to the earlier paper.
    for f in ["pipeline","errors_over_time"]:
        copyfile(IN/"test"/(f+".pdf"),OUT/f"staffing_{f}.pdf")


if __name__ == "__main__":
    main()
