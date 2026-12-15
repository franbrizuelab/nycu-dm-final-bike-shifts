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

    fig,ax=plt.subplots(figsize=(8.5,1.05))
    ax.axis("off")
    ax.set(xlim=(0,5),ylim=(0,1))
    stages=[("At 22:00","Calendar, past\ntrips and weather"), ("Service day","16 hours\n15 windows"),
            ("Inputs","11 raw fields\n+ 4 from history"),("Boosting","A uses 11 raw\nB top 4, C all 15"),
            ("Choice","Rank 15 counts\nStaff one shift")]
    for j,(label,desc) in enumerate(stages):
        x=j+.5
        ax.text(x,.83,label,ha="center",va="center",weight="bold",fontsize=10.8,color=TEAL)
        ax.text(x,.32,desc,ha="center",va="center",linespacing=1.24,fontsize=9.9)
        if j:
            ax.annotate("",(j+.088,.83),(j-.088,.83),arrowprops=dict(arrowstyle="->",color=SLATE,lw=1.1))
            ax.plot([j,j],[.07,.58],color="#BCCCD5",linewidth=.65)
    save(fig,"pipeline")


def tables():
    names={"Last week":"Last week","Fixed":"Fixed start","Day type":"Day type","Profile":"Profile",
           "A":"A, raw","A+week":"A + week","B":"B, top four","C-week":r"C $-$ week","C":"C, full"}
    levels=read("test_levels").set_index(["method","metric"])
    rows=[]
    for name,label in names.items():
        fields=[label]
        if name in ("A","C"):
            rows.append(r"\midrule")
        for key in ("cvmean","mean"):
            for col in ("regret","hit","mae"):
                all_scores=levels.xs(col,level="metric")[key]
                best=all_scores.max() if col=="hit" else all_scores.min()
                r=levels.loc[(name,col)]
                scale=100 if col=="hit" else 1
                score=f"{r[key]*scale:.1f}"
                if np.isclose(r[key],best):
                    score=r"\textbf{"+score+"}"
                if key=="cvmean":
                    score+=r"\,$\pm$\,"+f"{r.cvsd*scale:.1f}"
                else:
                    score+=r"\,"+f"[{r.low*scale:.1f}, {r.high*scale:.1f}]"
                fields.append(score)
        rows.append(" & ".join(fields)+r" \\")
    (DEST/"scores.tex").write_text("\n".join(rows)+"\n",encoding="utf8")
    imp = read("importance").set_index("feature")
    label = ["Start hour","Weekday","Work status","Holiday","Month","Season","Year","Temperature",
             "Humidity","Wind speed","Weather code","Week","Share","Scale","Profile","All four lags","Share, scale, profile"]
    rows=[]
    for j,(k,r) in enumerate(imp.iterrows()):
        if j in [7,11,15]:
            rows.append(r"\midrule")
        rows.append(f"{label[j]} & ${r['mean']:.2f}$ & $[{r.low:.2f}, {r.high:.2f}]$"+r" \\")
    (DEST/"effects.tex").write_text("\n".join(rows)+"\n")


if __name__ == "__main__":
    plots()
    tables()
