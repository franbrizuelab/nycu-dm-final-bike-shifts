"""Graphics for the talk, one per slide, drawn from the saved results. Text is sized for a 13.3 x 7.5 inch slide.

Profile (the usual pattern) is orange, our model blue, what really happened grey. Titles stay on the slide itself.
"""
from recent_graphics import BLUE, DEST, FLOOR, HOURS, INK, LOAD, NEED, ORANGE, PALE, ROOT, RULE, SOFT, agents as whole, bar, frame, np, pd, plt
from scipy.interpolate import PchipInterpolator
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

OUT = ROOT/"docs/slides"
REAL, TINT, LIGHT = "#8f8f8f", "#eaf2fc", "#a9cdf5"
DAY = "2026-05-22"
read = lambda f: pd.read_csv(DEST/(f+".csv"))
comma = lambda v: f"{v:,.0f}".replace("-","−")



def agents(v, load):
    n = whole(v,load)
    return pd.Series(n,index=v.index) if isinstance(v,pd.Series) else n


def canvas(w=12, h=5):
    fig = plt.figure(figsize=(w,h))
    return fig, fig.add_axes([0,0,1,1],xlim=(0,w),ylim=(0,h),xticks=[],yticks=[],frameon=False)


def save(fig, name):
    fig.savefig(OUT/f"{name}.png",dpi=200,facecolor="white")
    plt.close(fig)


def clean(ax, grid=None):
    ax.tick_params(length=0); ax.spines[["top","right","left"]].set_visible(False); ax.set_axisbelow(True)
    if grid:
        ax.grid(axis=grid,color="#ececec",lw=1)


def bars(ax, names, values, colors, labels, top, size=18, h=.62):
    """Horizontal bars with the name on the left and the value at the end."""
    ax.set(xlim=(0,top),ylim=(len(names)-.45,-.55),xticks=[],yticks=[]); ax.set_frame_on(False)
    for i,(n,v,c,l) in enumerate(zip(names,values,colors,labels)):
        bar(ax,0,v,i,h,c,False,True,r=.06)
        ax.text(-.015*top,i,n,ha="right",va="center",fontsize=size,fontweight="bold" if c==BLUE else "normal")
        ax.text(v+.012*top,i,l,va="center",fontsize=size+2,fontweight="bold",color=INK)
    ax.plot([0,0],[-.45,len(names)-.55],color=RULE,lw=1.5)


def friday_agents(f):
    fig, ax = canvas(12,4.6)
    for i,(name,c,color) in enumerate([("Usual pattern","profile",ORANGE),("Our model","+recent",BLUE),("Really needed","y",REAL)]):
        y, n = 3.75-1.45*i, int(agents(f[c],LOAD)[17])
        ax.text(2.75,y,name,ha="right",va="center",fontsize=22,fontweight="bold" if i==1 else "normal")
        for k in range(n):
            x = 3.2+k*.34
            ax.add_patch(Circle((x,y+.24),.095,fc=color,lw=0))
            ax.add_patch(FancyBboxPatch((x-.075,y-.31),.15,.36,boxstyle="round,pad=.03,rounding_size=.07",fc=color,lw=0))
        ax.text(3.2+n*.34+.05,y,str(n),va="center",fontsize=38,fontweight="bold")
    save(fig,"02_friday_agents")


def output(f):
    fig = plt.figure(figsize=(12,4.6)); ax = fig.add_axes([.02,.15,.96,.80])
    a = agents(f["+recent"],LOAD).astype(int)
    ax.bar(HOURS,a,width=.8,color=[BLUE if h==17 else LIGHT for h in HOURS],lw=0)
    for h in HOURS:
        ax.text(h,a[h]+.2,a[h],ha="center",fontsize=26 if h==17 else 20,fontweight="bold" if h==17 else "normal")
    ax.set(xlim=(5.4,20.6),ylim=(0,11.4),yticks=[],xticks=HOURS); ax.set_xticklabels([f"{h}:00" for h in HOURS],fontsize=15)
    ax.text(5.6,10.6,f"17:00 shift: {comma(f['+recent'][17])} rentals ÷ {LOAD} = {f['+recent'][17]/LOAD:.1f}, rounded up = {a[17]} agents",fontsize=19,va="center")
    clean(ax); save(fig,"05_output_15_shifts")


def misses(f):
    fig = plt.figure(figsize=(12,5)); ax = fig.add_axes([.08,.20,.56,.66])
    hours = [8,10,14,17]
    err = {c:[abs(round(f[c][h])-f.y[h]) for h in hours] for c in ["+recent","profile"]}
    for i,h in enumerate(hours):
        y, m, p = f.y[h], f["+recent"][h], f.profile[h]
        ax.plot([y,p],[i,i],color="#fbd0b5",lw=7,solid_capstyle="butt",zorder=1)
        ax.plot([y,m],[i,i],color=LIGHT,lw=7,solid_capstyle="butt",zorder=2)
        for v,c in [(p,ORANGE),(m,BLUE),(y,"#4d4d4d")]:
            ax.scatter(v,i,s=170,color=c,edgecolor="white",lw=2,zorder=3)
    ax.set(xlim=(0,4400),ylim=(3.6,-.6),yticks=range(4),xticks=[0,1000,2000,3000,4000])
    ax.set_yticklabels([f"{h:02d}:00" for h in hours],fontsize=20,color=INK); ax.set_xticklabels(["0","1,000","2,000","3,000","4,000"],fontsize=15)
    ax.set_xlabel("Rentals in the shift",fontsize=16); clean(ax,"x")
    for x,t,c in [(.08,"Really happened","#4d4d4d"),(.28,"Our model",BLUE),(.42,"Usual pattern",ORANGE)]:
        fig.text(x,.93,"●",fontsize=20,color=c,va="center"); fig.text(x+.022,.93,t,fontsize=17,va="center")
    box = ax.get_position(); at = lambda i: box.y1-(i+.6)/4.2*box.height
    for x,c,t in [(.775,"+recent","We miss by"),(.92,"profile","Usual misses by")]:
        fig.text(x,.93,t,ha="center",va="center",fontsize=15,color=SOFT)
        for i,e in enumerate(err[c]):
            fig.text(x,at(i),comma(e),ha="center",va="center",fontsize=21)
        fig.text(x,.10,comma(np.mean(err[c])),ha="center",va="center",fontsize=27,fontweight="bold",color=INK)
    fig.add_artist(plt.Line2D([.66,.99],[.19,.19],color=RULE,lw=1.5)); fig.text(.66,.10,"Average",ha="left",va="center",fontsize=17,fontweight="bold")
    print("average misses",{c:np.mean(e) for c,e in err.items()}); save(fig,"06_average_miss")


def scale(answer):
    s = read("test/summary").set_index("method").mae_mean
    ours, goal = s["+recent"], .85*s.Profile
    fig, ax = canvas(12,3.7); X = lambda v: 11.2-10.3*v/800
    ax.plot([X(800),X(0)],[1.7,1.7],color=RULE,lw=8,solid_capstyle="round",zorder=1)
    if answer:
        ax.plot([X(s.Profile),X(ours)],[1.7,1.7],color=BLUE,lw=8,zorder=2)
    for v,name,c in [(s["Day type"],"Long-run\naverage","#6f6f6f"),(s["Last week"],"Copy\nlast week","#6f6f6f"),(s.Profile,"Usual\npattern",ORANGE),(0,"Perfect","#6f6f6f")]:
        ax.scatter(X(v),1.7,s=420,color=c,edgecolor="white",lw=2.5,zorder=4)
        ax.text(X(v),2.08,f"{v:.0f}",ha="center",fontsize=26,fontweight="bold"); ax.text(X(v),1.3,name,ha="center",va="top",fontsize=16)
    ax.plot([X(goal)]*2,[1.38,2.62],color=INK,lw=2.5,zorder=3)
    ax.text(X(goal),2.72,f"our bar: {goal:.0f}",ha="center",fontsize=17,color=SOFT)
    ax.text(6.05,3.4,"Average miss, rentals per shift, test year. Further right is better.",ha="center",va="center",fontsize=17,color=SOFT)
    x = X(ours) if answer else X(175)
    if answer:
        ax.scatter(x,1.7,s=650,color=BLUE,edgecolor="white",lw=2.5,zorder=5)
        ax.text(x,2.13,f"{ours:.0f}",ha="center",fontsize=34,fontweight="bold",color=BLUE); ax.text(x,1.25,"Our model",ha="center",va="top",fontsize=19,fontweight="bold")
        ax.text(x+.65,2.2,f"−{100*(1-ours/s.Profile):.0f}%",fontsize=24,fontweight="bold")
    else:
        ax.text(x,2.0,"?",ha="center",fontsize=40,fontweight="bold",color=BLUE); ax.text(x,1.3,"Our model",ha="center",va="top",fontsize=17,color=BLUE)
    save(fig,"15_scale_with_answer" if answer else "07_scale_question")


def pipeline(f, d):
    x = d[(d.date==DAY)&(d.start==17)].iloc[0]; m = f["+recent"][17]
    fig, ax = canvas(12,4.1)
    stages = [("1  Raw data","Past trips\nWeather forecast\nCalendar",f"{comma(x.week)} rentals\nlast Friday,\n{x.f_p06:.0f}% rain forecast"),
              ("2  Prepare","Count rentals\nper shift, match\nthe forecast","Friday,\nshift 17:00–18:59"),
              ("3  Features","Usual pattern\nand how tomorrow\ndiffers from it",f"Usual: {comma(x.profile)}\nRain +{x.d_p06:.0f} points\nTemp. −{abs(x.d_tmp):.0f} °F"),
              ("4  Model","Boosted trees:\nwhat fraction of\nthe usual pattern?",f"× {m/x.profile:.2f}"),
              ("5  Output","Rentals ÷ 200,\nrounded up",f"{comma(m)} rentals\n{agents(m,LOAD):.0f} agents")]
    for i,(head,body,case) in enumerate(stages):
        a, hot = .1+i*2.4, i in [2,3]
        ax.add_patch(Rectangle((a,2.05),2.12,1.9,fc=TINT if hot else "white",ec=BLUE if hot else "#b5b5b5",lw=2))
        ax.text(a+.13,3.65,head,fontsize=20,fontweight="bold",va="center"); ax.text(a+.13,3.32,body,fontsize=15.5,va="top",linespacing=1.35)
        ax.text(a+.13,1.35,case,fontsize=30 if i==3 else 17,va="top",linespacing=1.3,fontweight="bold" if i>2 else "normal",color=INK)
        if i:
            ax.annotate("",(a-.02,3.0),(a-.27,3.0),arrowprops=dict(arrowstyle="-|>",color=SOFT,lw=2,shrinkA=0,shrinkB=0,mutation_scale=16))
    ax.plot([.1,11.82],[1.86,1.86],color=RULE,lw=1.5); ax.text(.23,1.62,"Our Friday, 22 May 2026",fontsize=15,color=SOFT,va="center")
    save(fig,"08_pipeline_friday")


def rain_and_change():
    d, _, _ = frame(["dev"]); d["part"] = 100*d.y/d.profile.clip(lower=FLOOR)
    fig, axes = plt.subplots(1,2,figsize=(12,5),sharey=True); fig.subplots_adjust(left=.075,right=.985,top=.89,bottom=.17,wspace=.08)
    for ax,c,edges,names,label,title in [
            (axes[0],"f_p06",[-1,5,20,40,60,80,100],["0–5","5–20","20–40","40–60","60–80","80–100"],"Forecast chance of rain (%)","Chance of rain"),
            (axes[1],"d_tmp",[-99,-15,-10,-5,0,5,10,15,99],["15+\ncolder","","5–10","","0–5","","","15+\nwarmer"],"Forecast temperature against recent days (°F)","Change in temperature")]:
        g = d.groupby([pd.cut(d[c],edges),"workingday"],observed=True).part.mean().unstack(); x = np.arange(len(g))
        if c == "d_tmp":
            names = ["−15 or\nless","","−5 to\n−10","","0 to\n+5","","","+15 or\nmore"]
        ax.axhline(100,color="#a8a8a8",lw=2); ax.text(len(g)-1 if c=="f_p06" else 0,104,"usual day",ha="right" if c=="f_p06" else "left",fontsize=15,color=SOFT)
        ax.plot(x,g[1],color=INK,lw=3.5,marker="o",ms=9); ax.plot(x,g[0],color=REAL,lw=3.5,marker="s",ms=9,ls="--")
        ax.set(ylim=(0,162),yticks=[0,50,100,150],xticks=x); ax.set_xticklabels(names,fontsize=14)
        ax.set_yticklabels(["0%","50%","100%","150%"],fontsize=15); ax.set_xlabel(label,fontsize=16)
        ax.set_title(title,fontsize=20,fontweight="bold",loc="left"); clean(ax,"y")
        if c == "f_p06":
            ax.annotate("our Friday:\n88%",(5,g[1].iloc[5]+3),(4.35,g[1].iloc[5]-39),fontsize=17,fontweight="bold",color=BLUE,ha="center",
                        arrowprops=dict(arrowstyle="-|>",color=BLUE,lw=2))
            ax.plot([.1,.55],[30,30],color=INK,lw=3.5); ax.text(.7,30,"Workday",fontsize=16,va="center")
            ax.plot([.1,.55],[14,14],color=REAL,lw=3.5,ls=(0,(2,1))); ax.text(.7,14,"Day off",fontsize=16,va="center")
    axes[0].set_ylabel("Rentals, % of the usual pattern",fontsize=16); save(fig,"09_rain_and_change")


def usual(d):
    g = d[d.date==DAY].set_index("start"); x = g.loc[17]
    fig = plt.figure(figsize=(12,4.6)); ax = fig.add_axes([.02,.16,.42,.66])
    ax.bar(HOURS,100*g.share,width=.78,color=[ORANGE if h==17 else "#fbd0b5" for h in HOURS],lw=0)
    ax.text(17,100*x.share+.7,f"{100*x.share:.1f}%",ha="center",fontsize=25,fontweight="bold")
    ax.set(ylim=(0,27),yticks=[],xticks=[6,9,12,15,17,20]); ax.set_xticklabels([f"{h}:00" for h in [6,9,12,15,17,20]],fontsize=14); clean(ax)
    fig.text(.02,.93,"Usual share of the day",fontsize=19,fontweight="bold"); fig.text(.02,.865,"Workdays of the last 4 weeks",fontsize=15,color=SOFT)
    for a,t,s,c in [(.485,"×",44,SOFT),(.60,comma(x.scale),36,INK),(.725,"=",44,SOFT),(.87,comma(x.profile),48,ORANGE)]:
        fig.text(a,.47,t,ha="center",va="center",fontsize=s,fontweight="bold",color=c)
    fig.text(.60,.93,"Usual size of a day",ha="center",fontsize=19,fontweight="bold"); fig.text(.60,.865,"Workdays of the last 2 weeks",ha="center",fontsize=15,color=SOFT)
    fig.text(.60,.33,"rentals a day",ha="center",fontsize=16); fig.text(.87,.93,"Usual pattern",ha="center",fontsize=19,fontweight="bold")
    fig.text(.87,.31,f"rentals at 17:00\n= {agents(x.profile,LOAD):.0f} agents",ha="center",va="center",fontsize=18,linespacing=1.3); save(fig,"10_usual_pattern")


def fraction(f):
    fig, ax = canvas(12,4.6); p, m, y = f.profile[17], f["+recent"][17], f.y[17]
    ax.add_patch(Rectangle((.1,1.35),2.0,2.2,fc="white",ec="#b5b5b5",lw=2)); ax.text(1.1,2.95,"36 inputs",ha="center",va="center",fontsize=21,fontweight="bold")
    ax.text(1.1,2.1,"rain 88%\n15 °F colder\nFriday, 17:00",ha="center",va="center",fontsize=15.5,linespacing=1.35)
    ax.add_patch(Rectangle((2.6,1.35),2.0,2.2,fc=TINT,ec=BLUE,lw=2)); ax.text(3.6,2.95,"400 trees",ha="center",va="center",fontsize=21,fontweight="bold")
    ax.text(3.6,2.1,"each corrects\nthe ones\nbefore it",ha="center",va="center",fontsize=15.5,linespacing=1.35)
    for a in (2.13,4.63):
        ax.annotate("",(a+.42,2.45),(a,2.45),arrowprops=dict(arrowstyle="-|>",color=SOFT,lw=2.5,shrinkA=0,shrinkB=0,mutation_scale=20))
    ax.text(5.85,2.45,f"{m/p:.2f}",ha="center",va="center",fontsize=46,fontweight="bold",color=BLUE); ax.text(5.85,1.85,"of the usual",ha="center",va="center",fontsize=15,color=SOFT)
    W = 2.6
    for i,(v,n,c) in enumerate([(p,"Usual pattern",ORANGE),(m,"Our model",BLUE),(y,"Really happened",REAL)]):
        b = 3.35-1.25*i
        ax.add_patch(Rectangle((7.0,b),W*v/p,.5,fc=c,lw=0)); ax.text(7.0,b+.66,n,fontsize=16,va="center",color=SOFT)
        ax.text(7.12+W*v/p,b+.25,f"{comma(v)}",va="center",fontsize=23,fontweight="bold")
        ax.text(8.3+W*v/p,b+.25,f"{agents(v,LOAD):.0f} agents",va="center",fontsize=17)
    save(fig,"12_model_fraction")


def timeline():
    """Dates of the split, as in SEASONS of src/recent.py."""
    fig, ax = canvas(12,4.3); X = lambda t: .35+11.3*((pd.Timestamp(t)-pd.Timestamp("2022-01-01")).days/1795)
    ax.add_patch(Rectangle((X("2022-01-01"),1.75),X("2023-12-01")-X("2022-01-01")-.04,.95,fc="#e4e4e4",lw=0))
    ax.text((X("2022-01-01")+X("2023-12-01"))/2,2.22,"first training data",ha="center",va="center",fontsize=18)
    for kind,first,n,c in [("dev","2023-12-01",8,LIGHT),("test","2025-12-01",4,BLUE)]:
        e = pd.date_range(first,periods=n+1,freq="3MS")
        for i in range(n):
            ax.add_patch(Rectangle((X(e[i]),1.75),X(e[i+1])-X(e[i])-.04,.95,fc=c,lw=0))
            ax.text((X(e[i])+X(e[i+1]))/2-.02,2.22,i+1,ha="center",va="center",fontsize=18,color="white" if kind=="test" else INK,fontweight="bold")
        ax.text((X(e[0])+X(e[-1]))/2,1.42,"8 seasons to choose the model" if kind=="dev" else "4 test seasons",ha="center",va="center",fontsize=18,fontweight="bold" if kind=="test" else "normal")
    ax.text((X("2023-12-01")+X("2025-12-01"))/2,1.05,"each predicted from the days before it",ha="center",va="center",fontsize=15,color=SOFT)
    ax.text((X("2025-12-01")+X("2026-12-01"))/2,1.05,"never seen before",ha="center",va="center",fontsize=15,color=SOFT)
    c = X("2025-12-01")-.02; ax.plot([c,c],[1.6,3.25],color=INK,lw=2.5)
    ax.text(c,3.75,"Rules written down first.\nOnly then the test year was downloaded.",ha="center",va="center",fontsize=18,fontweight="bold",linespacing=1.35)
    for y in range(2022,2027):
        ax.plot([X(f"{y}-01-01")]*2,[.5,.62],color=SOFT,lw=1.5); ax.text(X(f"{y}-01-01")+.08,.45,y,fontsize=16,color=SOFT,va="center")
    ax.plot([X("2022-01-01"),X("2026-12-01")],[.62,.62],color=RULE,lw=2); save(fig,"14_timeline")


def decisions():
    s, g = read("test/summary").set_index("method").mae_mean, read("checks/one_shift").query("period=='test'").set_index("method").share
    fig = plt.figure(figsize=(12,4.5)); names = ["Fixed rule","Usual pattern","Our model"]; colors = [PALE,ORANGE,BLUE]
    v = [s["Day type"],s.Profile,s["+recent"]]; bars(fig.add_axes([.15,.05,.34,.68]),names,v,colors,[f"{x:.0f}" for x in v],900)
    v = [g["Fixed rule"],g.Profile,g.Final]; bars(fig.add_axes([.56,.05,.42,.68]),["","",""],v,colors,[f"{x:.1f}%" for x in v],122)
    for x,t,u in [(.15,"Staff all 15 shifts","Average miss in rentals. Shorter is better."),(.56,"Add one extra shift","Share of the best possible. Longer is better.")]:
        fig.text(x,.91,t,fontsize=23,fontweight="bold"); fig.text(x,.81,u,fontsize=15.5,color=SOFT)
    save(fig,"16_two_decisions")


def information():
    s = read("test/summary").set_index("method").mae_mean
    steps = [("Usual pattern","Profile"),("+ trees and calendar","C-ratio"),("+ chance of rain","+rain"),("+ temperature, wind, clouds","+forecast"),
             ("+ change from recent days","+anomaly"),("+ recent surprises","+recent")]
    fig = plt.figure(figsize=(12,5)); ax = fig.add_axes([.31,.03,.67,.94],xlim=(0,440),ylim=(6.5,-.5),xticks=[],yticks=[],frameon=False)
    last = s.Profile
    for i,(n,m) in enumerate(steps+[("Our model","+recent")]):
        v, strong = s[m], m in ["+rain","+forecast"] and i<6
        if i in (0,6):
            bar(ax,0,v,i,.62,BLUE if i else ORANGE,False,True,r=.06); ax.text(v-8,i,f"{v:.0f}",ha="right",va="center",fontsize=24,fontweight="bold",color="white" if i else INK)
        else:
            bar(ax,v,last,i,.62,BLUE if strong else PALE,True,True,r=.05)
            ax.text(v-6,i,f"−{last-v:.0f}",ha="right",va="center",fontsize=24 if strong else 18,fontweight="bold" if strong else "normal",color=INK if strong else SOFT)
        if i<5:
            ax.plot([v,v],[i+.31,i+.69],color="#a8a8a8",lw=1.2)
        ax.text(-8,i,n,ha="right",va="center",fontsize=18,fontweight="bold" if i==6 or strong else "normal",color=INK if i in (0,6) or strong else SOFT)
        last = v
    ax.plot([0,0],[-.4,6.4],color=RULE,lw=1.5); ax.text(s["+recent"]+10,6,f"−{100*(1-s['+recent']/s.Profile):.0f}%",fontsize=28,fontweight="bold",va="center")
    save(fig,"17_information")


def rivals():
    s = read("test/summary").set_index("method").mae_mean
    fam = read("checks/family_test").groupby("method").mae.mean(); raw = read("ablation/test/raw").mae.mean()
    v = [s.Linear,raw,fam.Forest,s["+recent"]]
    fig = plt.figure(figsize=(12,4)); bars(fig.add_axes([.36,.03,.62,.80]),["Linear model with weather","Boosted trees, 18 raw inputs","Random forest, our 36 inputs","Boosted trees, our 36 inputs"],v,[PALE]*3+[BLUE],[f"{x:.0f}" for x in v],390)
    fig.text(.36,.92,"Average miss in rentals, test year. Shorter is better.",fontsize=16,color=SOFT); save(fig,"18_rivals")


def scrambled():
    g = read("test/importance").set_index("feature")["mean"]
    names = [("All weather forecasts","Weather forecasts"),("Calendar and shift","Calendar and hour"),("Recent demand and rider mix","Last days' surprises"),
             ("Rental history","Rental history"),("Last evening's weather","Tonight's weather")]
    v = [g[a] for a,_ in names]
    fig = plt.figure(figsize=(12,4.6)); ax = fig.add_axes([.25,.02,.73,.82]); bars(ax,[b for _,b in names],v,[BLUE]+[PALE]*4,[f"+{x:.0f}" for x in v],215)
    ax.plot([LOAD]*2,[-.5,4.4],color=INK,lw=2,ls=(0,(4,3))); ax.text(LOAD-2,3.9,"one agent",ha="right",fontsize=16)
    fig.text(.25,.92,"Extra rentals missed per shift when we scramble one group of inputs",fontsize=16,color=SOFT); save(fig,"19_scrambled_inputs")


def friday(f):
    fig = plt.figure(figsize=(12,5.2)); ax = fig.add_axes([.065,.13,.92,.82]); need, pro, mod = (agents(f[c],LOAD) for c in ["y","profile","+recent"])
    ax.axvspan(16.5,17.5,color="#f4f4f4",lw=0,zorder=0); ax.bar(HOURS,need,width=.74,color="#cfcfcf",lw=0,zorder=2); x = np.linspace(6,20,800)
    for v,c in [(pro,ORANGE),(mod,BLUE)]:
        ax.plot(x,PchipInterpolator(HOURS,v)(x),color="white",lw=8,zorder=3); ax.plot(x,PchipInterpolator(HOURS,v)(x),color=c,lw=5,zorder=4)
        ax.scatter(17,v[17],s=170,color=c,edgecolor="white",lw=2.5,zorder=5)
    for y,t in [(pro[17]+.9,f"{pro[17]:.0f}"),(mod[17]+.9,f"{mod[17]:.0f}"),(need[17]-1.7,f"{need[17]:.0f}")]:
        ax.text(17,y,t,ha="center",fontsize=25,fontweight="bold",zorder=6)
    off = lambda v: int(np.abs(v-need).sum())
    for y,c,w,t in [(22.6,"#cfcfcf",15,"Agents really needed"),(20.2,ORANGE,5,f"Usual pattern: {off(pro)} off over the day"),(17.8,BLUE,5,f"Our model: {off(mod)} off over the day")]:
        ax.plot([5.7,6.35],[y,y],color=c,lw=w,solid_capstyle="butt"); ax.text(6.55,y,t,va="center",fontsize=19)
    ax.set(xlim=(5.5,20.5),ylim=(0,24.5),yticks=[0,10,20],xticks=[6,9,12,15,17,20]); ax.set_xticklabels([f"{h}:00" for h in [6,9,12,15,17,20]],fontsize=17)
    ax.set_yticklabels([0,10,20],fontsize=17); ax.set_ylabel("Agents per shift",fontsize=17); clean(ax,"y"); save(fig,"20_friday_all_day")


def failures():
    e = read("test/errors").drop_duplicates("date").head(3).reset_index(drop=True)
    fig = plt.figure(figsize=(12,4.6)); ax = fig.add_axes([.39,.13,.59,.72])
    why = ["Hot and dry, then a storm","Rain all day","Rain, and colder"]
    for i,r in e.iterrows():
        ax.plot([r.y,r["+recent"]],[i,i],color=LIGHT,lw=9,solid_capstyle="butt",zorder=1)
        ax.scatter(r["+recent"],i,s=330,color=BLUE,edgecolor="white",lw=2,zorder=3); ax.scatter(r.y,i,s=330,color="#4d4d4d",edgecolor="white",lw=2,zorder=3)
        ax.text(r["+recent"]+110,i,comma(r["+recent"]),va="center",fontsize=20,fontweight="bold"); ax.text(r.y-110,i,comma(r.y),ha="right",va="center",fontsize=20,fontweight="bold")
        t = pd.Timestamp(r.date); ax.text(-.64,1-(i+.36)/3.1,f"{t:%a} {t.day} {t:%b}, {r.start}:00",transform=ax.transAxes,fontsize=19,fontweight="bold",va="center")
        ax.text(-.64,1-(i+.64)/3.1,f"{r.f_p06+1e-6:.0f}% rain forecast. {why[i]}",transform=ax.transAxes,fontsize=15,color=SOFT,va="center")
    ax.set(xlim=(0,4500),ylim=(2.6,-.5),yticks=[],xticks=[0,1000,2000,3000,4000]); ax.set_xticklabels(["0","1,000","2,000","3,000","4,000"],fontsize=15); clean(ax,"x")
    for x,t,c in [(.39,"Really happened","#4d4d4d"),(.62,"We expected",BLUE)]:
        fig.text(x,.93,"●",fontsize=22,color=c,va="center"); fig.text(x+.024,.93,t,fontsize=18,va="center")
    save(fig,"21_worst_days")


def limits():
    """Left: days of 80 on which the Seoul rule came within 10% of the peak (paper, Section 9)."""
    c = read("checks/load_cost").groupby("load").percent.agg(["min","max"])
    fig = plt.figure(figsize=(12,4.6)); bars(fig.add_axes([.15,.10,.29,.60]),["Rentals","Fault reports"],[70,48],["#8f8f8f",PALE],["70","48"],96,h=.5)
    ax = fig.add_axes([.58,.17,.40,.55]); x = np.arange(len(c))
    ax.bar(x,c["max"]-c["min"],bottom=c["min"],width=.55,color=BLUE,lw=0)
    for i,(a,b) in enumerate(c.to_numpy()):
        ax.text(i,b+1.6,f"{a:.0f}–{b:.0f}%",ha="center",fontsize=16,fontweight="bold")
    ax.set(ylim=(0,50),yticks=[0,25,50],xticks=x); ax.set_xticklabels(c.index,fontsize=16); ax.set_yticklabels(["0%","25%","50%"],fontsize=15)
    ax.set_xlabel("Rentals per agent (we assumed 200)",fontsize=16); clean(ax,"y")
    for a,t,u in [(.02,"Rentals are not calls","Seoul: days of 80 when a rule found the peak"),(.53,"The saving survives our assumptions","Roster cost saved, cost ratios 1:1 to 10:1")]:
        fig.text(a,.91,t,fontsize=21,fontweight="bold"); fig.text(a,.81,u,fontsize=15.5,color=SOFT)
    save(fig,"23_limits")


if __name__ == "__main__":
    plt.rcParams.update({"font.family":["Liberation Sans","DejaVu Sans"],"text.color":INK,"axes.edgecolor":RULE,"axes.linewidth":1.5,
                         "xtick.color":SOFT,"ytick.color":SOFT,"axes.labelcolor":SOFT})
    OUT.mkdir(parents=True,exist_ok=True)
    d, _, _ = frame(["dev","test"])
    f = read("test/predictions").query("date==@DAY").set_index("start")
    friday_agents(f); output(f); misses(f); scale(False); pipeline(f,d); rain_and_change(); usual(d); fraction(f); timeline()
    scale(True); decisions(); information(); rivals(); scrambled(); friday(f); failures(); limits()
