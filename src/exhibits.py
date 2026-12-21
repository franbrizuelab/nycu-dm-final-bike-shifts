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
    sensitivity()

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
            ("Inner tuning","A raw, B top 4, C all\nRank in each fit\n3 × 28 days per prefix"),
            ("Outer check","5 × 70 days\nCompare regret\nLock settings"),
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
    ax.set_ylim(-.31,1.39)
    ax.add_patch(plt.Rectangle((0,-.31),8.5,.275,color="#E8F2F3",linewidth=0))
    ax.text(4.25,-.175,"Separate checks    /    Rain in validation    •    Seoul rentals and reports    •    DC 2013    •    New DC block in 2014",
            ha="center",va="center",fontsize=9.5,color=INK)
    save(fig,"pipeline")


def sensitivity():
    d=read("nested_evaluation")
    a=d[d.family=="C"].groupby("option").regret.agg(["mean","std","size"])
    names=["default","max_iter=50","max_iter=200","learning_rate=0.03","learning_rate=0.12",
           "min_samples_leaf=10","min_samples_leaf=40","l2_regularization=0.0","l2_regularization=2.0"]
    labels=["Original","50 trees","200 trees","Rate 0.03","Rate 0.12","Minimum 10","Minimum 40","L2 = 0","L2 = 2"]
    fig,ax=plt.subplots(figsize=(3.55,1.86))
    ax.axvline(a.loc["default","mean"],color=SLATE,lw=.8,ls="--")
    for i,name in enumerate(names):
        u=a.loc[name]
        assert u["size"]==5
        c=INK if i==0 else TEAL
        ax.errorbar(u["mean"],i,xerr=u["std"],fmt="s" if i==0 else "o",color=c,
                    capsize=2,ms=4.4,lw=1.25)
        ax.text(66,i,f"{u['mean']:.1f}",ha="right",va="center",color=c,fontsize=9)
        if i in (0,2,4,6):
            ax.axhline(i+.5,color="#D7E0E4",lw=.55)
    ax.set(yticks=range(9),yticklabels=labels,ylim=(8.55,-.6),xlim=(24,66.4),
           xticks=[25,35,45,55],xlabel="Missed starts per day")
    save(fig,"sensitivity")


def pair_table(ci, gain):
    summary=read("development_deltas").set_index(["reference","metric"])
    rows=[]
    for metric, refs in [("regret",["Day type","A","B","XGB"]),("mae",["Day type","A+week","B"])]:
        for name in refs:
            r=summary.loc[(name,metric)]
            a=ci.loc["cv."+metric+"."+name]
            assert np.isclose(a["mean"],r["mean"])
            fields=[name.replace("A+week","A + week"),*[f"{r[f'f{i}']:.1f}" for i in range(1,6)],
                    f"{r['mean']:.2f}"+r"$\pm$"+f"{r.sd:.2f}",f"[{a.low:.1f}, {a.high:.1f}]"]
            if name=="XGB":
                fields.append("Validation only")
            else:
                primary=name=="Day type" and metric=="regret"
                b=gain.loc["C"] if primary else ci.loc["test."+metric+"."+name]
                fields.append((r"$^\ast$ " if primary else "")+f"{b['mean']:.2f} [{b.low:.2f}, {b.high:.2f}]")
            label=("Regret" if metric=="regret" else "MAE") if name==refs[0] else ""
            if label=="MAE":
                rows.append(r"\midrule")
            rows.append((label+" & "+" & ".join(fields)).replace("-","−")+r" \\")
    (DEST/"pair_table.tex").write_text("\n".join(rows)+"\n",encoding="utf8")


def tables():
    names={"Last week":"Last week","Fixed":"Fixed","Day type":"Day type","Profile":"Profile",
           "A":"A, raw","A+week":"A + week","B":"B, top 4","C-week":r"C $-$ week","C":"C, full"}
    levels=read("test_levels").set_index(["method","metric"])
    gain=read("gains_vs_day").set_index("method")
    ci=read("secondary_intervals").set_index("contrast")
    pair_table(ci,gain)
    for name in gain.index.difference(["C","Day type"]):
        r=ci.loc["gain."+name]
        assert np.isclose(gain.loc[name,"mean"],r["mean"])
        gain.loc[name,["low","high"]]=[r.low,r.high]
    slices=pd.read_csv(OUT/"slice_workingday.csv",header=[0,1],index_col=[0,1])
    group=slices[("regret","mean")].unstack("workingday")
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
                    score=str(int(gain.loc[name,"hits"]))
                if np.isclose(r[key],best):
                    score=r"\textbf{"+score+"}"
                if key=="cvmean":
                    score+=r"$\pm$"+f"{r.cvsd*scale:.1f}"
                fields.append(score)
                if key=="mean" and col=="regret":
                    for w in (1,0):
                        v=group.loc[name,w]
                        num=f"{v:.1f}"
                        fields.append(r"\textbf{"+num+"}" if np.isclose(v,group[w].min()) else num)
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
    # Two compact diagnostic tables for the report. The original transfer
    # and weather tables are still built below for detailed replication.
    bands=read("margin_bands").set_index("band")
    gap_rows=[]
    for code,label in [("tie", "Tie"), ("0-1", r"$(0,1]$"), ("1-5", r"$(1,5]$"), ("over 5",r"$>5$")]:
        r=bands.loc[code]
        gap_rows.append(" & ".join([label,str(int(r.days)),str(int(r.off)),str(int(r.misses)),
                                    f"{r.regret:.1f}"])+r" \\")
    (DEST/"margins.tex").write_text("\n".join(gap_rows)+"\n",encoding="utf8")
    by_unit=read("seoul_tie_levels").set_index(["unit","method"])
    audit_rows=[]
    for method,label in [("rule","Day type"),("profile","Profile"),("C","C"),("replay",r"C, later tie")]:
        fields=[label]
        for unit,col in [("starts","regret"),("starts","hits"),("reports","covered"),("reports","hits")]:
            values=by_unit.xs(unit)[col]
            value=values.loc[method]
            fmt=str(int(value)) if col=="hits" else f"{value:.1f}" if col=="regret" else f"{value:.2f}"
            best=values.min() if col=="regret" else values.max()
            fields.append(r"\textbf{"+fmt+"}" if np.isclose(value,best) else fmt)
        audit_rows.append(" & ".join(fields)+r" \\")
    (DEST/"seoul_audit.tex").write_text("\n".join(audit_rows)+"\n",encoding="utf8")
    # The same 15 windows and metrics are used in every stress test.
    a=[read(k) for k in ("seoul_extended","dc13_extended","dc13_h2_daily")]
    tickets=read("fault_levels").query("unit=='tickets'").set_index("method")
    lines=[]
    for method,label in [("Day type","Day type"),("Profile","Profile"),("C","C"),
                         ("C+P06","C + forecast")]:
        fields=[label]
        for j,d in enumerate(a):
            if j==1:
                for col in ("covered","hits"):
                    if method not in tickets.index:
                        fields.append("--")
                        continue
                    v=tickets.loc[method,col]
                    fmt=str(int(v)) if col=="hits" else f"{v:.2f}"
                    fields.append(r"\textbf{"+fmt+"}" if v==tickets[col].max() else fmt)
            lev=d.groupby("method").agg({"regret":"mean","hit":"sum","mae":"mean"})
            if method not in lev.index:
                fields.extend(["--"]*3)
                continue
            for col in ["regret","hit","mae"]:
                v=lev.loc[method,col]
                fmt=str(int(v)) if col=="hit" else f"{v:.1f}"
                best=lev[col].max() if col=="hit" else lev[col].min()
                fields.append(r"\textbf{"+fmt+"}" if np.isclose(v,best) else fmt)
        lines.append(" & ".join(fields)+r" \\")
    (DEST/"transfer.tex").write_text("\n".join(lines)+"\n",encoding="utf8")
    slices=read("replay_slices").set_index(["sample","group"])
    lines=[]
    for sample,label in [("Seoul","Seoul"),("DC13a","DC, Jan--Jun"),("DC13b","DC, Jul--Dec")]:
        fields=[label]
        for key in ["all","work","off","wet","dry"]:
            r=slices.loc[sample,key]
            if key=="all":
                fmt=f"{-r.C_minus_rule:.1f} [{-r.high:.1f}, {-r.low:.1f}]"
            else:
                fmt=f"{-r.C_minus_rule:.1f} ({int(r.n)})"
            fields.append(fmt.replace("-","−"))
        lines.append(" & ".join(fields)+r" \\")
    (DEST/"strata.tex").write_text("\n".join(lines)+"\n",encoding="utf8")
    imp=read("importance").set_index("feature")
    for name in imp.index:
        r=ci.loc["perm."+name]
        assert np.isclose(imp.loc[name,"mean"],r["mean"])
        imp.loc[name,["low","high"]]=[r.low,r.high]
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


def followup_tables():
    """Build all four panels from daily choices. Regret and MAE both favor small values."""
    def levels(d):
        return d.groupby("method").agg(R=("regret","mean"),MAE=("mae","mean"),
                    hits=("hit","sum"),n=("hit","size"),cover=("actual","mean"))

    def panel(name,data,order,cols):
        data=data.loc[list(order)]
        lines=[]
        for method,label in order.items():
            row=[label]
            for field,precision,sign in cols:
                v=data.loc[method,field]
                txt=f"{v:.{precision}f}".replace("-","−")
                if sign and np.isclose(v*sign,(data[field]*sign).max()):
                    txt=r"\textbf{"+txt+"}"
                row.append(txt)
            lines.append(" & ".join(row)+r" \\")
        (DEST/(name+".tex")).write_text("\n".join(lines)+"\n",encoding="utf8")

    basic=[("MAE",1,-1),("R",1,-1),("hits",0,1)]
    d=levels(read("seoul_extended"))
    t=read("seoul_tie_levels").set_index(["unit","method"])
    d.loc["Later"]=d.loc["C"]
    for label,key in [("Day type","rule"),("Profile","profile"),("C","C"),("Later","replay")]:
        d.loc[label,"hits"]=t.loc[("starts",key),"hits"]
        d.loc[label,"R"]=t.loc[("starts",key),"regret"]
        d.loc[label,"reports"]=t.loc[("reports",key),"covered"]
        d.loc[label,"tickets"]=t.loc[("reports",key),"hits"]
    assert (d.n==80).all()
    panel("panel_seoul",d,{"Day type":"Day type","Profile":"Profile","C":"C","Later":"C, later tie"},
          basic+[("reports",2,1),("tickets",0,1)])

    second=read("dc13_h2_daily")
    y=levels(pd.concat([read("dc13_extended"),second]))
    y["second"]=levels(second).hits
    y["second_r"]=levels(second).R
    order={"Day type":"Day type","Profile":"Profile","C":"C","C+P06":"C + rain"}
    assert (y.loc[list(order),"n"]==365).all()
    panel("panel_dc13",y,order,basic+[("second_r",1,-1),("second",0,1)])

    z=levels(read("dc14_daily"))
    z["gain"]=z.loc["Day type","R"]-z.R
    assert (z.n==184).all()
    panel("panel_dc14",z,{"Day type":"Day type","52 weeks":"52 weeks","C":"C","XGB":"XGB"},
          basic+[("cover",1,1),("gain",2,1)])

    r=read("rain_daily")
    base=read("development_daily").query("method=='Day type'").merge(
           r.query("method=='C'")[["date","wet"]],on="date",validate="1:1")
    r=pd.concat([base,r])
    a=levels(r)
    a["wet"]=levels(r[r.wet]).R
    a["dry"]=levels(r[~r.wet]).R
    a["wet_hits"]=levels(r[r.wet]).hits
    assert (a.n==350).all() and (levels(r[r.wet]).n==114).all()
    panel("panel_rain",a,{"Day type":"Day type","C":"C","C+P06":"C + rain","Calibrated":"Adjusted"},
          basic+[("wet",1,-1),("dry",1,-1),("wet_hits",0,1)])


if __name__ == "__main__":
    plots()
    tables()
    followup_tables()
