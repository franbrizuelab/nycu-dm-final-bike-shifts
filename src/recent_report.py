"""Importance, largest errors and figures from the saved recent-data forecasts. Chooses nothing."""
from recent import (DEST, SETS, SHIFT_WX, DAY_WX, ANOM, RECENT, RULES, ORDER, LOAD, SEED, blocks, interval, frame,
                    outer, staged, agents, np, pd, Parallel, delayed)
import argparse
import matplotlib
import matplotlib.dates
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BEST = "+recent"
REPEATS = 10
BLUE, ORANGE, GREY, INK, MUTED = "#257de0", "#f47230", "#c2c2c2", "#191919", "#666666"
NAMES = {"C":"Original model (C)","C-ratio":"C relative to Profile","+rain":"+ rain forecast",
         "+forecast":"+ full weather forecast","+anomaly":"+ weather vs recent days",
         "+recent":"+ recent demand (final)","Linear":"Linear with weather","Profile":"Profile (no ML)"}
GROUPS = {"All weather forecasts":SHIFT_WX+DAY_WX+ANOM,"Forecast vs recent days":ANOM,
          "Forecast level":SHIFT_WX+DAY_WX,"Calendar and shift":["start","weekday","workingday","holiday","mnth","season","yr"],
          "Last evening's weather":["temp21","hum21","wind21","sky21"],
          "Rental history":["week","share","scale","profile"],"Recent demand and rider mix":RECENT}


def importance(d, period, out, workers):
    """Rise in daily MAE after shuffling a feature within a season. Profile's role as multiplier stays fixed."""
    s = pd.read_csv(out/"search.csv").query("method==@BEST")
    means = s.groupby(["stage","leaves","rate","trees"]).mae.mean()
    saved = pd.read_csv(out/"predictions.csv",parse_dates=["date"]).set_index(["date","start"])[BEST]
    groups = {f:[f] for f in SETS[BEST]} | GROUPS
    def season(k, a, b, seed):
        from unittest import mock
        leaves, rate, trees = means[k].idxmin()
        kept = {}
        import recent
        original = recent.HistGradientBoostingRegressor
        class Keep(original):
            def fit(self,*x,**y):
                kept["m"] = self
                return super().fit(*x,**y)
        with mock.patch.object(recent,"HistGradientBoostingRegressor",Keep):
            p = staged(a,b,BEST,int(leaves),float(rate),[int(trees)])[int(trees)]
        np.testing.assert_allclose(p,saved.reindex(pd.MultiIndex.from_frame(b[["date","start"]])),rtol=1e-4)
        rng = np.random.default_rng(seed)
        x, y, scale = b[SETS[BEST]], b.y.to_numpy(), b.profile.clip(lower=20).to_numpy()
        base, res = np.abs(p-y), {}
        for g,cols in groups.items():
            rise = 0
            for _ in range(REPEATS):
                z = x.copy()
                z[cols] = x[cols].to_numpy()[rng.permutation(len(x))]
                rise = rise+(np.abs(kept["m"].predict(z)*scale-y)-base)/REPEATS
            res[g] = rise
        return pd.DataFrame(res).assign(date=b.date.to_numpy()).groupby("date").mean()
    parts = Parallel(workers)(delayed(season)(k,a,b,SEED+i) for i,(k,a,b) in enumerate(outer(d,period)))
    daily = pd.concat(parts)
    ix = blocks(len(daily),7,5000,np.random.default_rng(SEED))
    t = pd.DataFrame([dict(feature=g,kind="group" if g in GROUPS else "feature",**interval(daily[g],ix)) for g in daily])
    t = t.sort_values(["kind","mean"],ascending=[False,False])
    t.to_csv(out/"importance.csv",index=False,float_format="%.6g",lineterminator="\n")
    print(t.round(1).to_string(index=False))


def save(fig, out, name):
    for ext in ["pdf","png"]:
        fig.savefig(out/f"{name}.{ext}",dpi=200,bbox_inches="tight",facecolor="white")
    plt.close(fig)


def pipeline(out):
    fig, ax = plt.subplots(figsize=(7.2,2.5))
    ax.set(xlim=(-1,101),ylim=(0,34)); ax.axis("off")
    boxes = [(0,23,22,10,"Trip history\nup to 21:59 tonight"),(0,12,22,10,"Tomorrow's weather\nforecast"),
             (0,1,22,10,"Calendar and\ntonight's weather"),(29,12,19,10,"Profile\nusual share\n× recent volume"),
             (54,12,20,10,"Boosted trees\nrentals / Profile"),(80,12,20,10,"Agents per shift\nrentals / 200, up")]
    for x,y,w,h,t in boxes:
        ax.add_patch(plt.Rectangle((x,y),w,h,fc="#eaf2fc" if x>50 else "white",ec=BLUE if x>50 else MUTED,lw=1))
        ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=6.8,color=INK)
    go = dict(arrowstyle="-|>",color=MUTED,lw=1)
    ax.annotate("",(29,19),(22,27),arrowprops=go)
    ax.annotate("",(54,17),(48,17),arrowprops=go)
    ax.annotate("",(80,17),(74,17),arrowprops=go)
    # Weather and calendar go around Profile to the model.
    ax.plot([22,25.5,25.5],[15,15,6],color=MUTED,lw=1); ax.plot([22,64],[6,6],color=MUTED,lw=1)
    ax.annotate("",(64,12),(64,6),arrowprops=go)
    ax.plot([22,64],[29,29],color=MUTED,lw=1); ax.annotate("",(64,22),(64,29),arrowprops=go)
    ax.text(100,1,"Decision made at 22:00 for the next day",ha="right",fontsize=7.5,color=MUTED)
    save(fig,out,"pipeline")


def figures(out, wide, pred, label):
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.edgecolor":GREY,"axes.labelcolor":MUTED,"xtick.color":MUTED,"ytick.color":MUTED})
    pipeline(out)
    names = [m for m in ORDER if m in wide]
    ix = blocks(len(wide),7,5000,np.random.default_rng(SEED))
    ci = pd.DataFrame([interval(wide[m],ix) for m in names],index=names).sort_values("mean")
    fig, ax = plt.subplots(figsize=(6.2,3))
    y = np.arange(len(ci))
    ax.barh(y,ci["mean"],height=.62,color=[BLUE if m==BEST else GREY for m in ci.index])
    ax.errorbar(ci["mean"],y,xerr=[ci["mean"]-ci.low,ci.high-ci["mean"]],fmt="none",ecolor=INK,elinewidth=.8,capsize=2)
    for i,(v,h) in enumerate(zip(ci["mean"],ci.high)):
        ax.text(h+8,i,f"{v:.0f}",va="center",color=INK)
    ax.set_yticks(y,[NAMES.get(m,m) for m in ci.index]); ax.invert_yaxis(); ax.tick_params(axis="y",length=0)
    ax.set_xlabel(f"Mean absolute error (rentals per shift), {label}. Bars: 95% interval")
    save(fig,out,"mae")
    # Example day: the date whose model MAE is the median, so it is neither the best nor the worst.
    day = (wide[BEST]-wide[BEST].median()).abs().idxmin()
    g = pred[pred.date.eq(day)]
    fig, ax = plt.subplots(figsize=(6.2,2.8))
    ax.plot(g.start,g.y,color=INK,lw=2,marker="o",ms=4,label="Actual")
    ax.plot(g.start,g[BEST],color=BLUE,lw=2,label="Final model")
    ax.plot(g.start,g.profile,color=ORANGE,lw=2,ls="--",label="Profile")
    ax.set(xlabel=f"Shift start (local hour), {day:%A %d %B %Y}",ylabel="Rentals in two-hour shift",ylim=(0,None),xticks=g.start)
    ax.set_xticklabels([f"{h}:00" if h%2==0 else "" for h in g.start])
    ax.grid(axis="y",color="#e7e7e7",lw=.7); ax.set_axisbelow(True); ax.legend(frameon=False)
    save(fig,out,"example_day")
    fig, ax = plt.subplots(figsize=(3.6,2.3))
    roll = wide[["Profile",BEST]].rolling(14,min_periods=7,center=True).mean()
    ax.plot(roll.index,roll.Profile,color=ORANGE,lw=2,ls="--",label="Profile")
    ax.plot(roll.index,roll[BEST],color=BLUE,lw=2,label="Final model")
    ax.set(xlabel="Forecast date",ylabel="MAE (rentals per shift)",ylim=(0,None))
    ax.grid(axis="y",color="#e7e7e7",lw=.7); ax.set_axisbelow(True); ax.legend(frameon=False,ncol=2,loc="lower left")
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[1,4,7,10] if len(wide)<400 else [1,7]))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %Y"))
    save(fig,out,"errors_over_time")


def main(period, workers):
    out = DEST/period
    d, wet, skipped = frame(["dev"] if period=="dev" else ["dev","test"])
    daily = pd.read_csv(out/"daily.csv",parse_dates=["date"])
    pred = pd.read_csv(out/"predictions.csv",parse_dates=["date"])
    wide = daily.pivot(index="date",columns="method",values="mae")
    figures(out,wide,pred,"validation" if period=="dev" else "test year")
    info = d.set_index(["date","start"])[["workingday","holiday","f_tmp","d_tmp","f_p06","f_q06"]]
    e = pred.assign(error=pred[BEST]-pred.y)
    e = e.loc[e.error.abs().sort_values(ascending=False).index].join(info,on=["date","start"])
    e["wet_day"] = e.date.map(wet)
    cols = ["date","start","y",BEST,"profile","error",*info.columns,"wet_day"]
    e[cols].head(30).to_csv(out/"errors.csv",index=False,float_format="%.6g",lineterminator="\n")
    print(e[cols].head(12).round(1).to_string(index=False))
    print("Distinct worst days\n",wide[BEST].nlargest(6).round(0).to_string())
    importance(d,period,out,workers)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--period",choices=["dev","test"],default="dev")
    p.add_argument("--workers",type=int,default=5)
    a = p.parse_args()
    main(a.period,a.workers)
