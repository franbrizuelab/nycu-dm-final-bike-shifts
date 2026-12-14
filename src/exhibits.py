"""Rebuild the paper's main exhibits from saved scores without refitting any model."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from features import ROOT, OUT, HOURS

DEST = ROOT/"paper"/"figures"
DEST.mkdir(exist_ok=True)
INK, TEAL, RED, SLATE = "#172F48", "#00756F", "#AD4329", "#42596C"
plt.rcParams.update({"font.size":9, "font.family":"DejaVu Sans", "axes.labelcolor":INK,
                     "pdf.fonttype":42, "text.color":INK,"axes.spines.top":False,
                     "axes.spines.right":False, "axes.edgecolor":"#97ABB7",
                     "axes.spines.left":False, "xtick.color":SLATE, "ytick.color":SLATE,
                     "axes.axisbelow":True, "xtick.major.size":3, "ytick.major.size":0})


def read(name):
    return pd.read_csv(OUT/(name+".csv"))


def curves(ax, series):
    for j,(label, ys) in enumerate(series):
        ax.plot(HOURS, ys, color=[TEAL, RED][j], lw=1.8, marker=["o","s"][j],
                markersize=3, label=label, linestyle=["-","--"][j])
    ax.set(xlim=(5.8,20.2), xticks=HOURS[::2], xlabel="Start hour (local time)", ylabel="Rentals per 2 hours")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y",color="#D7E0E4",linewidth=.6)
    ax.legend(loc="lower center",bbox_to_anchor=(.5,1), frameon=False, ncol=2,
              columnspacing=1.3, handlelength=1.9, handletextpad=.5)


def save(fig, name):
    fig.savefig(DEST/(name+".pdf"), bbox_inches="tight",pad_inches=.03,
                metadata={"Creator":"Matplotlib","CreationDate":None})
    plt.close(fig)


def plots():
    curve=read("train_curve")
    fig,ax=plt.subplots(figsize=(3.48,1.88))
    curves(ax,[(label,curve.loc[curve.workingday.eq(i),"mean"])
               for i,label in [(1,"Workday"),(0,"Day off")]])
    ax.set_yticks([0,250,500,750,1000])
    save(fig,"hours")
    pred=read("predictions")
    row=pred[pred.date.eq("2012-08-25")]
    fig,ax=plt.subplots(figsize=(3.48,1.88))
    curves(ax,[("Observed",row.y),("Full model",row.C)])
    ax.set_yticks([0,300,600,900,1200])
    save(fig,"near_tie")

    fig,ax=plt.subplots(figsize=(8.0,1.10))
    ax.axis("off")
    ax.set(xlim=(0,5),ylim=(0,1))
    stages=[("Logs","Weather, time\nand rentals"), ("Grid","16 hours\n15 shifts"),
            ("Features","11 raw fields\n4 lag features"),("Boosting","15 predicted\nshift counts"),
            ("Choice","Pick maximum\nScore next day")]
    for j,(label,desc) in enumerate(stages):
        x=j+.5
        ax.text(x,.84,label,ha="center",va="center",weight="bold",fontsize=10.6,color=TEAL)
        ax.text(x,.31,desc,ha="center",va="center",linespacing=1.27,fontsize=9.8)
        if j:
            ax.annotate("",(j+.085,.84),(j-.085,.84),arrowprops=dict(arrowstyle="->",color=SLATE,lw=1.1))
    save(fig,"pipeline")


def tables():
    names={"Last week":"Last week","Fixed":"Fixed start","Day type":"Day type","Profile":"Profile alone",
           "A":"A. Raw","A+week":"A plus week","B":"B. Top four","C-week":"C minus week","C":"C. Full"}
    cv, daily = read("cv"),read("daily")
    metrics = ["regret","hit","mae"]
    for df in (cv,daily):
        df["hit"] *= 100
    mean = cv.groupby("method")[metrics].mean()
    sd = cv.groupby("method")[metrics].std()
    test = daily.groupby("method")[metrics].mean()
    rows=[]
    for name, label in names.items():
        fields = [label]
        if name in ("A","C"):
            rows.append(r"\midrule")
        for source in (mean,test):
            for col in metrics:
                x = source.loc[name,col]
                best = source[col].max() if col=="hit" else source[col].min()
                s = f"{x:.1f}"
                if x==best:
                    s = r"\mathbf{"+s+"}"
                if source is mean:
                    s += r"\,{\pm}\,"+f"{sd.loc[name,col]:.1f}"
                fields.append("$"+s+"$")
        rows.append(" & ".join(fields)+r" \\")
    (DEST/"scores.tex").write_text("\n".join(rows)+"\n")
    imp = read("importance").set_index("feature")
    label = ["Start hour","Weekday","Work status","Holiday","Month","Season","Year","Temperature",
             "Humidity","Wind speed","Weather code","Week","Share","Scale","Profile","All four jointly","Share, scale, profile"]
    rows=[]
    for j,(k,r) in enumerate(imp.iterrows()):
        if j in [7,11,15]:
            rows.append(r"\midrule")
        rows.append(f"{label[j]} & ${r['mean']:.2f}$ & $[{r.low:.2f}, {r.high:.2f}]$"+r" \\")
    (DEST/"effects.tex").write_text("\n".join(rows)+"\n")


if __name__ == "__main__":
    plots()
    tables()
