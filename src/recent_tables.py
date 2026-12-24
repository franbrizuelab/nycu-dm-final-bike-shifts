"""Write the staffing paper's table bodies from saved results. No fitting."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IN, OUT = ROOT/"results/staffing/recent", ROOT/"paper/figures"
NAME = {"Day type":"Day type","Last week":"Last week","Profile":"Profile","Linear":"Linear","Poisson":"Poisson$^\\dagger$","Forest":"Random forest$^\\dagger$","Raw":"Raw boosting$^\\dagger$","C":"Base","C-ratio":"Ratio",
        "+rain":"+ Rain","+forecast":"+ Weather","+anomaly":"+ Change","+recent":"+ Recent (final)"}
read = lambda p, f: pd.read_csv(IN/p/(f+".csv"))
num = lambda v: f"{round(v)+0:d}".replace("-","$-$")
gap = lambda r: f"{num(r['mean'])} [{num(r.low)}, {num(r.high)}]"


def write(name, rows):
    (OUT/f"staffing_{name}.tex").write_text(" \\\\\n".join(" & ".join(r) for r in rows)+" \\\\\n")


def main():
    dev, test = read("dev","summary").set_index("method"), read("test","summary").set_index("method")
    season = read("test","seasons").pivot(index="method",columns="season",values="mae")
    raw = {p:pd.read_csv(IN/"ablation"/p/"raw.csv").set_index("season") for p in ["dev","test"]}
    for t,r in [(dev,raw["dev"]),(test,raw["test"])]:
        for c in r:
            t.loc["Raw",c+"_mean"], t.loc["Raw",c+"_std"] = r[c].mean(), r[c].std()
    season.loc["Raw"] = raw["test"].mae
    for m in ["Poisson","Forest"]:                 # added after the test, rules in the second addendum
        for t,p in [(dev,"dev"),(test,"test")]:
            r = pd.read_csv(IN/"checks"/f"family_{p}.csv").query("method==@m").set_index("season").drop(columns=["method","setting"])
            for c in r:
                t.loc[m,c+"_mean"], t.loc[m,c+"_std"] = r[c].mean(), r[c].std()
        season.loc[m] = r.mae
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
    field_effects()
    ablation()
    two_decisions(test)


def two_decisions(test):
    g = pd.read_csv(IN/"checks/one_shift.csv").query("period=='test'").set_index("method")
    rows = []
    for m,k in [("Fixed rule","Day type"),("Profile","Profile"),("Linear","Linear"),("Final","+recent")]:
        r = g.loc[m]
        gain = "--" if m=="Fixed rule" else f"{num(r.gain_mean)} [{num(r.gain_low)}, {num(r.gain_high)}]"
        rows.append([m if m!="Final" else "Final model",num(test.mae_mean[k]),f"{r.share:.1f}",gain])
    write("two",rows)


def field_effects():
    """Every input of the final model: association before modelling, effect after it."""
    g = read("test","importance").set_index("feature")
    rho = read("dev","correlations").set_index("feature").rho
    base = {"tmp":"Temperature","dpt":"Dew point","wsp":"Wind","gst":"Gusts","sky":"Cloud","p06":"Rain chance","q06":"Rain amount"}
    names = {"start":"Shift start","weekday":"Weekday","workingday":"Workday","holiday":"Holiday","mnth":"Month",
             "season":"Season","yr":"Year","temp21":"Temp. 21:00","hum21":"Humidity 21:00","wind21":"Wind 21:00",
             "sky21":"Rain 21:00","week":"Last week","share":"Share","scale":"Volume","profile":"Profile",
             **{"f_"+k:v for k,v in base.items()},**{"d_"+k:v+" $\\Delta$" for k,v in base.items()},
             "day_tmax":"Day's high","day_p06":"Day's rain ch.","day_q06":"Day's rain am.","casual":"Casual share",
             "electric":"E-bike share","last1":"Surprise, 1 day","last3":"Surprise, 3 days"}
    f = g[g.kind=="feature"].sort_values("mean",ascending=False)
    assert set(f.index)==set(names) and len(f)==36
    cell = lambda k: [names[k],f"{rho[k]:+.2f}".replace("+","\\phantom{$-$}").replace("-","$-$"),gap(f.loc[k])]
    clear = f[f.low>0]                             # the paper shows the fields whose interval excludes zero
    print(len(clear),"fields shown, largest effect left out",f[f.low<=0]["mean"].max())
    n = len(clear)//3
    assert len(clear)==3*n
    write("fields",[sum((cell(clear.index[i+j*n]) for j in range(3)),[]) for i in range(n)])


def ablation():
    dev, test = (pd.read_csv(IN/"ablation"/p/"summary.csv").set_index(["target","set"]) for p in ["dev","test"])
    gains = pd.read_csv(IN/"checks/tests.csv").set_index(["period","reference","method"])
    rows = []
    label = {"A":"A raw","B":"B top 18","C":"C ours"}
    for t in ["direct","relative"]:
        for k in "ABC":
            r = [label[k]]
            for p,x in [("dev",dev),("test",test)]:
                v = num(x.loc[(t,k),"mean"])
                if x["mean"].idxmin()==(t,k):
                    v = f"\\textbf{{{v}}}"
                g = gains.loc[(p,f"{k}/{t}",f"C/{t}")] if k!="C" else None
                r += [v]+(["--","--"] if g is None else [gap(g),f"{g.won:.0f}/{g.seasons:.0f}"])
            rows.append(r)
    head = lambda t: "\\multicolumn{7}{@{}l}{\\emph{"+t+"}}\\\\\n"
    rows[0][0] = head("Predicting rentals directly")+rows[0][0]
    rows[3][0] = "\\midrule\n"+head("Predicting rentals relative to Profile")+rows[3][0]
    write("ablation",rows)


if __name__ == "__main__":
    main()
