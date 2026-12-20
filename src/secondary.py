"""Paired, exploratory intervals and diagnostics. Do not select or refit a test policy."""
from experiment import SEED, FULL, OUT, CUT, features, load, train, PLAN
from audit import blocks, interval
import numpy as np
import pandas as pd

DRAWS = 100_000


def read(stem):
    return pd.read_csv(OUT/(stem+".csv"), float_precision="round_trip")


def wide(df, name):
    return df.pivot(index="date", columns="method", values=name).sort_index()


class Panel:
    """Store daily numerators and denominators so resampling keeps every comparison paired."""
    def __init__(self, dates, strata=1):
        self.dates = dates
        self.strata = strata
        assert dates.is_unique and dates.is_monotonic_increasing and len(dates) % strata == 0
        self.columns, self.expressions = [], {}

    def add(self, name, *terms):
        # Each term is (coefficient, daily numerator, daily denominator).
        self.expressions[name] = []
        for coeff, num, den in terms:
            for col in (num, den):
                if isinstance(col, pd.Series):
                    assert col.index.equals(self.dates)
                vals = np.broadcast_to(np.asarray(col, float), (len(self.dates),))
                assert np.isfinite(vals).all()
                self.columns.append(vals)
            self.expressions[name].append((coeff, len(self.columns)-2))

    def mean(self, name, series):
        self.add(name, (1, series, 1))

    def estimates(self, totals):
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.column_stack([sum(c*totals[:,i]/totals[:,i+1] for c,i in terms)
                                    for terms in self.expressions.values()])

    def simulate(self, multiplicity, rng, draws=DRAWS):
        n = len(self.dates)
        matrix = np.column_stack(self.columns)
        point = self.estimates(matrix.sum(axis=0, keepdims=True))[0]
        samples = []
        size = n // self.strata
        for offset in range(0, draws, 1000):
            k = min(1000, draws-offset)
            # Independent circular blocks inside each validation fold, preserving its size.
            indices = np.hstack([blocks(size, 7, k, rng)+j*size for j in range(self.strata)])
            ids = indices+n*np.arange(k)[:,None]
            weights = np.bincount(ids.ravel(), minlength=k*n).reshape(k,n)
            samples.append(self.estimates(weights @ matrix))
        samples = np.vstack(samples)
        q = .025 / multiplicity
        for i, name in enumerate(self.expressions):
            a = samples[:,i]
            a = a[np.isfinite(a)]  # omit only draws lacking a required subgroup
            assert len(a) >= .99*draws
            lo, hi = np.quantile(a,[q,1-q])
            raw_lo, raw_hi = np.quantile(a,[.025,.975])
            yield dict(contrast=name, days=n, strata=self.strata, mean=point[i], low=lo,
                       high=hi, raw_low=raw_lo, raw_high=raw_hi, valid=len(a), draws=draws, family=multiplicity, tail=q)


def effects(panel):
    """Replay the locked estimator and the original shuffle stream to recover daily changes."""
    frame = features(load(final=True))
    fit, test = frame[frame.date < CUT], frame[frame.date >= CUT]
    assert len(fit)==516*15 and len(test)==182*15
    assert np.array_equal(test.date.dt.strftime("%Y-%m-%d").unique(),panel.dates)
    model = train(fit,FULL,4)
    pred = read("predictions").C.to_numpy()
    x, y = test[FULL].copy(), test.y.to_numpy()
    np.testing.assert_allclose(model.predict(x), pred, atol=1e-7)
    ref = np.abs(pred-y)
    rng = np.random.default_rng(SEED)
    ix = blocks(182,7,PLAN["draws"],rng)
    blocks(182,14,PLAN["draws"],rng)
    old = read("importance").set_index("feature")
    groups = {f:[f] for f in FULL}
    groups["All history"] = ["week","scale","share","profile"]
    groups["Matched history"] = ["scale","share","profile"]
    for name, fields in groups.items():
        delta = []
        for _ in range(PLAN["permutations"]):
            alt = x.copy()
            alt[fields] = x[fields].to_numpy()[rng.permutation(len(x))]
            delta.append(np.abs(model.predict(alt)-y)-ref)
        day = np.mean(delta,axis=0).reshape(-1,15).mean(axis=1)
        for k,v in interval(day,ix).items():
            np.testing.assert_allclose(v, old.loc[name,k], atol=1e-7)
        panel.mean("perm."+name,day)


def dc_test():
    d = read("daily")
    r, m = wide(d,"regret"), wide(d,"mae")
    p = Panel(r.index)
    for key in sorted(set(r.columns)-{"C","Day type"}):
        p.mean("gain."+key, r["Day type"]-r[key])
    for key in ["A","B","Profile","C-week"]:
        p.mean("test.regret."+key, r[key]-r.C)
    for key in ["Day type","A+week","B","C-week","Profile"]:
        p.mean("test.mae."+key, m[key]-m.C)
    wet = read("context").set_index("date").wet
    p.add("wet.minus.dry", (1,wet*r.C,wet),(-1,(~wet)*r.C,~wet))
    a = read("margin_days").set_index("date")
    close = a.percent<=1
    terms = []
    for typ in [0,1]:
        group = a.off==typ
        for sign, mask in [(1,close),(-1,~close)]:
            use = group & mask
            terms.append((sign*group.mean(),use*r.C,use))
    p.add("close.standardized", *terms)
    effects(p)
    return p


def development():
    val = read("development_daily")
    r, m = wide(val,"regret"), wide(val,"mae")
    assert np.array_equal(wide(val,"fold").C, np.repeat(np.arange(1,6),70))
    p = Panel(r.index,5)
    p.mean("cv.gain.XGB",r["Day type"]-r.XGB)
    for outcome, values in [("regret",r),("mae",m)]:
        for key in ["Day type","A","B","A+week","XGB"]:
            p.mean("cv."+outcome+"."+key,values[key]-values.C)
        w = wide(read("weather_daily"),outcome)
        np.testing.assert_allclose(w.C,values.C,atol=1e-7)
        p.mean("cv.weather."+outcome,w.C-w["C+P06"])
    return p


def seoul():
    s = read("seoul_tie_days").set_index("date")
    m = wide(read("seoul_extended"),"mae")
    p = Panel(s.index)
    p.mean("seoul.starts",s.starts_loss)
    p.mean("seoul.mae",m["Day type"]-m.C)
    p.mean("seoul.reports",s.reports_loss)
    p.mean("seoul.report.fraction",(s.reports_rule>=.9*s.reports_peak).astype(int))
    a = read("fault_alignment")
    a["date"],a["h"] = a.hour.str[:10],a.hour.str[11:13].astype(int)
    z = a.join(s[["rule","original"]],on="date")
    rule = (z.h-z.rule).isin([0,1])
    c = (z.h-z.original).isin([0,1])
    parts = []
    for weight, mask in [(1000,rule&~c),(-1000,c&~rule)]:
        assert mask.sum()==55
        daily = z.loc[mask].groupby("date")[["tickets","starts"]].sum().reindex(s.index,fill_value=0)
        parts.append((weight,daily.tickets,daily.starts))
    p.add("seoul.rate",*parts)
    return p


def later():
    d = pd.concat([read("dc13_extended"),read("dc13_h2_daily")])
    r = wide(d, "regret")
    assert len(r)==365
    p = Panel(r.index)
    p.mean("dc13.gain",r["Day type"]-r.C)
    p.mean("dc13.weather",r.C-r["C+P06"])
    h = wide(read("dc13_h2_daily"),"mae")
    last = Panel(h.index)
    last.mean("dc13h2.weather.mae",h.C-h["C+P06"])
    return [p,last]


def diagnostics():
    d = read("daily")
    c = d[d.method=="C"].merge(read("context"),on="date",validate="1:1")
    x = read("predictions")
    selected = c.nlargest(3,"regret").copy()
    selected["oracle_forecast"] = x.set_index(["date","start"]).C.reindex(
        pd.MultiIndex.from_frame(selected[["date","oracle"]])).to_numpy()
    selected["forecast_gap"] = selected.forecast-selected.oracle_forecast
    selected.to_csv(OUT/"worst_choices.csv",index=False)
    print(selected[["date","choice","oracle","actual","peak","regret","forecast_gap","wet"]])
    print(c.groupby("wet").regret.agg(["size","sum","mean"]))
    count = wide(d,"actual").sum()
    picks = wide(d,"choice")
    changed = (picks.C!=picks["Day type"]).sum()
    premium = count.C/count["Day type"]-1
    costs = []
    for rate in [0,.01]:
        extra = rate*changed/len(picks)
        costs.append(dict(changed=changed, base_starts=count["Day type"], starts=count.C,
                          total_break_even=premium, changed_premium=rate, payroll_increase=extra,
                          relative_efficiency=(1+premium)/(1+extra)-1))
    pd.DataFrame(costs).to_csv(OUT/"wages.csv",index=False)
    # Check a fixed majority-probability alert without changing the booked shift.
    cases = []
    for label, data, forecasts in [("Validation",read("weather_daily"),read("forecast_join")),
                                   ("2013 H2",read("dc13_h2_daily"),read("dc13_h2_windows"))]:
        a = data[data.method=="C"].merge(forecasts[["date","start","p06"]],left_on=["date","choice"],
                                          right_on=["date","start"],validate="1:1",how="left")
        assert a.p06.notna().all()
        flag = a.p06>=50
        cases.append(dict(period=label,days=len(a),misses=(a.hit==0).sum(),flags=flag.sum(),
                          caught=(flag & (a.hit==0)).sum(),false_alarms=(flag & (a.hit==1)).sum(),
                          minutes_per_day=30*flag.mean()))
    print(pd.DataFrame(cases))
    pd.DataFrame(cases).to_csv(OUT/"forecast_alert.csv",index=False)


if __name__=="__main__":
    diagnostics()
    panels = [development(), dc_test(), seoul(), *later()]
    family = sum(len(p.expressions) for p in panels)
    rng = np.random.default_rng(SEED)
    df = pd.DataFrame(row for panel in panels for row in panel.simulate(family,rng))
    assert df.contrast.nunique()==len(df)==family
    df.to_csv(OUT/"secondary_intervals.csv",index=False)
    print(df[["contrast","mean","low","high","valid"]].round(3).to_string(index=False))
