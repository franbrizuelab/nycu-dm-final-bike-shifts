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

    # Draw the timeline separately from the information path for a single decision.
    fig,ax=plt.subplots(figsize=(8.5,1.39))
    fig.subplots_adjust(left=0,right=1,top=1,bottom=0)
    ax.axis("off")
    ax.set(xlim=(0,8.5),ylim=(0,1.39))
    for x0,x1,c,s in [(0,5.93,INK,"Jan 2011 – Jun 2012     /     516 dates to fit and validate"),
                       (5.96,8.5,TEAL,"Jul – Dec 2012  /  182 test dates")]:
        ax.add_patch(plt.Rectangle((x0,1.055),x1-x0,.335,color=c,linewidth=0))
        ax.text((x0+x1)/2,1.22,s,color="white",fontsize=10.4,ha="center",va="center")
    stages=[("Clean","16 service hours\n15 shifts\n28 prior days"),
            ("At 22:00","7 calendar, 4 weather\nWeek, share, scale\nShare × scale"),
            ("Fit models","A raw, B top 4, C all\nRank in each fit\nTune leaves, 3 × 28"),
            ("Validate","5 × 70 dates\nRank by regret\nLock settings"),
            ("Decide","Update history\nPick maximum\nScore next day")]
    edges=[0,1.53,3.49,5.38,6.93,8.5]
    for j,(label,desc) in enumerate(stages):
        x=(edges[j]+edges[j+1])/2
        ax.text(x,.835,label,ha="center",va="center",weight="bold",fontsize=11,color=TEAL)
        ax.text(x,.337,desc,ha="center",va="center",linespacing=1.22,fontsize=10.0)
        if j:
            x=edges[j]
            ax.annotate("",(x+.144,.835),(x-.144,.835),
                        arrowprops=dict(arrowstyle="->",color=SLATE,lw=1.2))
            ax.plot([x,x],[.03,.62],color="#BCCCD5",linewidth=.7)
    save(fig,"pipeline")


def tables():
    names={"Last week":"Last week","Fixed":"Fixed","Day type":"Day type","Profile":"Profile",
           "A":"A, raw","A+week":"A + week","B":"B, top 4","C-week":r"C $-$ week","C":"C, full"}
    levels=read("test_levels").set_index(["method","metric"])
    gain=read("gains_vs_day").set_index("method")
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
                if key=="mean" and col=="hit":
                    score=f"{int(gain.loc[name,'hits'])} ({score})"
                if np.isclose(r[key],best):
                    score=r"\textbf{"+score+"}"
                if key=="cvmean":
                    score+=r"$\pm$"+f"{r.cvsd*scale:.1f}"
                elif col=="regret":
                    score+=r"\,"+f"[{r.low:.1f}, {r.high:.1f}]"
                fields.append(score)
        g=gain.loc[name]
        delta = f"{g['mean']:.2f} [{g.low:.2f}, {g.high:.2f}]".replace("-","−")
        if name=="Day type":
            delta="Reference"
        elif g["mean"]==gain["mean"].max():
            delta=delta.replace(f"{g['mean']:.2f}",r"\textbf{"+f"{g['mean']:.2f}"+"}")
        elif name=="C":
            delta=r"$^\ast$ "+delta
        fields.append(delta)
        rows.append(" & ".join(fields)+r" \\")
    (DEST/"scores.tex").write_text("\n".join(rows)+"\n",encoding="utf8")
    imp=read("importance").set_index("feature")
    corr=pd.read_csv(OUT/"train_spearman.csv",index_col=0)
    label=["Start","Weekday","Work","Holiday","Month","Season","Year","Temp.",
           "Humidity","Wind","Sky","Week","Share","Scale","Profile","All four","Matched"]
    labels=dict(zip(imp.index,label))
    rows=[]
    for j,(k,r) in enumerate(imp.iterrows()):
        if j in [7,11,15]:
            rows.append(r"\midrule")
        a,b="",""
        if j<15:
            peers=corr[k].drop(["y",k])
            peer=peers.abs().idxmax()
            a=f"{corr.loc[k,'y']:.3f}"
            b=f"{labels[peer]} {peers[peer]:.2f}".replace("Humidity","Hum.")
        places = 1 if abs(r["mean"])>=100 else 2
        effect=f"{r['mean']:.{places}f} [{r.low:.{places}f}, {r.high:.{places}f}]"
        rows.append(" & ".join([label[j],a,b,effect]).replace("-","−").replace("−−","--")+r" \\")
    (DEST/"effects.tex").write_text("\n".join(rows)+"\n",encoding="utf8")


if __name__ == "__main__":
    plots()
    tables()
