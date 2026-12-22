"""Two explanatory figures for the staffing paper, drawn from saved test results."""
from recent import DEST, HOURS, LOAD, ROOT, agents, frame, np, pd
import argparse
from pathlib import Path as File
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from scipy.interpolate import PchipInterpolator

BLUE, ORANGE, INK, SOFT, RULE, NEED, PALE, MID = ("#257de0","#f47230","#191919","#666666","#d9d9d9","#e4e4e4",
                                                  "#c8c8c8","#8f8f8f")
STEPS = [("Profile","Usual pattern only"),("C-ratio","+ Boosting, calendar"),("+rain","+ Rain forecast"),
         ("+forecast","+ Temperature, wind, cloud"),("+anomaly","+ Change from recent days"),
         ("+recent","+ Recent demand")]
CLEAR = ["+rain","+forecast"]               # steps whose 95% interval excludes zero


def style():
    plt.rcParams.update({"font.family":["Liberation Sans","DejaVu Sans"],"font.size":8,"text.color":INK,
                         "axes.edgecolor":RULE,"axes.linewidth":.75,"xtick.color":SOFT,"ytick.color":SOFT,
                         "axes.labelcolor":SOFT,"svg.fonttype":"none","pdf.fonttype":42,
                         "lines.solid_capstyle":"round","lines.solid_joinstyle":"round"})


def pick():
    """Workdays of the test year with the rainiest and the most unusually warm forecast. Scores play no part."""
    d, _, _ = frame(["dev","test"])
    d = d[(d.date>="2025-12-01")&d.workingday.eq(1)]
    g = d.groupby("date").agg(rain=("f_p06","mean"),low=("f_p06","min"),high=("f_p06","max"),
                              warm=("d_tmp","mean"),top=("f_tmp","max"))
    return g.loc[[g.rain.idxmax(),g.warm.idxmax()]]


def two_days(save):
    days = pick()
    p = pd.read_csv(DEST/"test/predictions.csv",parse_dates=["date"])
    fig, axes = plt.subplots(1,2,figsize=(6.3,3.05),sharey=True)
    fig.subplots_adjust(left=.065,right=.99,top=.80,bottom=.135,wspace=.10)
    text = [("Rain all day",f"Forecast: {days.low.iloc[0]:.0f}–{days.high.iloc[0]:.0f}% chance of rain"),
            ("Suddenly warm",f"Forecast: up to {days.top.iloc[1]:.0f} °F, {days.warm.iloc[1]:.0f} °F warmer than recent days")]
    for i,(ax,day) in enumerate(zip(axes,days.index)):
        g = p[p.date.eq(day)]
        need, pro, mod = (agents(g[c],LOAD) for c in ["y","profile","+recent"])
        ax.bar(HOURS,need,width=.72,color=NEED,lw=0)
        # Shape-preserving curves: exact at every shift and never beyond the neighbouring values.
        x = np.linspace(HOURS[0],HOURS[-1],600)
        ax.plot(x,PchipInterpolator(HOURS,pro)(x),color=ORANGE,lw=1.7)
        smooth = PchipInterpolator(HOURS,mod)(x)
        ax.plot(x,smooth,color="white",lw=3.8)
        ax.plot(x,smooth,color=BLUE,lw=2.3)
        miss = [int(np.abs(v-need).sum()) for v in [pro,mod]]
        print(day.date(),"summed misses Profile, model:",miss,"at 17:00 need/profile/model",need[11],pro[11],mod[11])
        ax.text(0,1.135,text[i][0],transform=ax.transAxes,fontsize=11,fontweight="bold")
        ax.text(0,1.045,f"{day:%b} {day.day}. {text[i][1]}",transform=ax.transAxes,fontsize=7.2,color=SOFT)
        # The key carries the message, so no separate legend is needed.
        verb = "overbooks" if (pro-need).sum()>0 else "underbooks"
        for y,color,width,label in [(28,NEED,5.5,"Agents needed"),(25.3,BLUE,2.3,f"Our model: {miss[1]} off in total"),
                                    (22.6,ORANGE,1.7,f"Profile {verb}: {miss[0]} off in total")]:
            ax.plot([5.7,6.4],[y,y],color=color,lw=width,solid_capstyle="butt")
            ax.text(6.7,y,label,va="center",fontsize=7.8)
        ax.set(xlim=(5.5,20.5),ylim=(0,30),xticks=[6,9,12,15,18],yticks=[0,10,20,30],xlabel="Shift start")
        ax.set_xticklabels([f"{h}:00" for h in [6,9,12,15,18]])
        ax.grid(axis="y",color="#ececec",lw=.6); ax.set_axisbelow(True)
        ax.tick_params(length=0); ax.spines[["top","right","left"]].set_visible(False)
    axes[0].set_ylabel("Agents per shift")
    save(fig,"staffing_two_days")


def bar(ax, a, b, y, h, color, left, right, r=.028):
    """Horizontal bar with corners of r inches, square where it sits on the baseline."""
    box = ax.get_position(); w, t = ax.figure.get_size_inches()
    rx = r*np.ptp(ax.get_xlim())/(box.width*w); ry = r*np.ptp(ax.get_ylim())/(box.height*t)
    rx = min(rx,(b-a)/2)
    l, q = (rx if left else 0), (rx if right else 0)
    lo, hi = y-h/2, y+h/2
    M, L, C = Path.MOVETO, Path.LINETO, Path.CURVE3
    v = [(M,a+l,lo),(L,b-q,lo),(C,b,lo),(C,b,lo+ry*(q>0)),(L,b,hi-ry*(q>0)),(C,b,hi),(C,b-q,hi),(L,a+l,hi),(C,a,hi),
         (C,a,hi-ry*(l>0)),(L,a,lo+ry*(l>0)),(C,a,lo),(C,a+l,lo)]
    ax.add_patch(PathPatch(Path([x[1:] for x in v],[x[0] for x in v]),fc=color,lw=0))


def information(save):
    mae = pd.read_csv(DEST/"test/daily.csv").groupby("method").mae.mean()
    fig, ax = plt.subplots(figsize=(3.3,3.15))
    fig.subplots_adjust(left=.435,right=.965,top=.855,bottom=.03)
    ax.set(xlim=(0,440),ylim=(6.55,-.55)); ax.axis("off")
    rows = [n for _,n in STEPS]+["Final model"]
    start = mae[STEPS[0][0]]
    last = start
    for i,(m,name) in enumerate(STEPS):
        v = mae[m]
        if i == 0:
            bar(ax,0,v,i,.56,MID,False,True); ax.text(v-9,i,f"{v:.0f}",ha="right",va="center",color="white",fontweight="bold")
        else:
            strong = m in CLEAR
            bar(ax,v,last,i,.56,BLUE if strong else PALE,True,True)
            ax.text(v-7,i,f"−{last-v:.0f}",ha="right",va="center",fontweight="bold" if strong else "normal",
                    color=INK if strong else SOFT)
        ax.plot([v,v],[i+.28,i+.72],color=MID,lw=.6)
        last = v
    bar(ax,0,last,6,.56,BLUE,False,True); ax.text(last-9,6,f"{last:.0f}",ha="right",va="center",color="white",fontweight="bold")
    ax.plot([0,0],[-.4,6.4],color=RULE,lw=.75)
    for i,n in enumerate(rows):
        ax.text(-10,i,n,ha="right",va="center",fontsize=7.6,color=INK if i in [0,2,3,6] else SOFT,
                fontweight="bold" if i==6 else "normal")
    ax.text(last+14,5.86,f"−{100*(1-last/start):.0f}%",fontsize=16,fontweight="bold",va="center")
    ax.text(last+16,6.3,"error",fontsize=7.6,color=SOFT,va="center")
    fig.text(.02,.955,"Weather forecasts do most of the work",fontsize=9.6,fontweight="bold",va="center")
    fig.text(.02,.90,"Forecast error, rentals per shift, test year",fontsize=7.4,color=SOFT,va="center")
    save(fig,"staffing_information")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--destination",type=File,default=ROOT/"paper/figures")
    a.add_argument("--formats",nargs="+",default=["pdf"])
    a = a.parse_args()
    out = a.destination
    out.mkdir(parents=True,exist_ok=True)
    def save(fig, name):
        for ext in a.formats:
            fig.savefig(out/f"{name}.{ext}",dpi=300,facecolor="white")
        plt.close(fig)
    style()
    two_days(save)
    information(save)
