"""Descriptive checks on saved decisions. No estimation or selection of a new policy."""
from math import ceil
from statistics import NormalDist

import numpy as np
import pandas as pd

from audit import blocks, interval
from features import OUT, load

SEED = 1312


def read(name):
    return pd.read_csv(OUT / (name + ".csv"))


def save(data, name):
    data.to_csv(OUT / (name + ".csv"), index=False)


def draws(n):
    return blocks(n, 7, 5000, np.random.default_rng(SEED))


def precision_and_cost():
    d = read("daily")
    regret = d.pivot(index="date", columns="method", values="regret")
    times = d.pivot(index="date", columns="method", values="choice")
    changed = (times.C != times["Day type"]).to_numpy()
    gain = (regret["Day type"] - regret.C).to_numpy()
    n = len(gain)
    assert n == 182 and changed.sum() == 54
    ix = draws(n)
    cv = read("cv").pivot(index="fold", columns="method", values="regret")
    paired = cv["Day type"] - cv.C
    # Scale estimate for a two-sided normal planning approximation. The paper's
    # actual primary test uses the original percentile interval, not this model.
    se = gain[ix].mean(axis=1).std(ddof=1)
    z = NormalDist().inv_cdf
    mde = (z(.975) + z(.80)) * se
    t = load()
    service = t.loc[t.hr.between(6, 21), "cnt"].sum()
    save(pd.DataFrame([dict(days=n, changes=changed.sum(), total_gain=gain.sum(),
                            break_even=gain.sum()/changed.sum(), bootstrap_se=se,
                            normal_mde80=mde, validation_gain=paired.mean(),
                            validation_sd=paired.std(), training_starts=t.cnt.sum(),
                            daytime_starts=service, daytime_fraction=service/t.cnt.sum())]),
         "decision_scale")
    save(pd.DataFrame([dict(cost_per_change=k, **interval(gain-k*changed, ix))
                       for k in (0, 1, 2, 3, 4, 5)]), "decision_cost")
    # Integer arithmetic avoids moving a boundary through floating point rounding.
    thresholds = []
    for sample, n in [("DC 2012", 182), ("Seoul", 80), ("DC 2013 H1", 181), ("DC 2013 H2", 184)]:
        for target in ([80, 90] if sample == "DC 2012" else [80]):
            thresholds.append(dict(sample=sample, days=n, daily_percent=90, target_percent=target,
                                   minimum_hits=ceil(target*n/100)))
    save(pd.DataFrame(thresholds), "hit_minima")


def margins():
    p = read("predictions")
    forecasts = p.pivot(index="date", columns="start", values="C").sort_index(axis=1)
    actual = p.pivot(index="date", columns="start", values="y").sort_index(axis=1)
    assert forecasts.shape == actual.shape == (182, 15)
    # Stable ranking keeps the earliest tied hour first. Do not round forecasts.
    top = np.argsort(-forecasts.to_numpy(), axis=1, kind="stable")[:, :2]
    a, b = np.take_along_axis(forecasts.to_numpy(), top, axis=1).T
    first, second = np.take_along_axis(actual.to_numpy(), top, axis=1).T
    d = read("daily").query("method == 'C'").set_index("date").sort_index()
    assert forecasts.index.equals(d.index) and (a > 0).all()
    np.testing.assert_array_equal(forecasts.columns.to_numpy()[top[:, 0]], d.choice)
    np.testing.assert_array_equal(first, d.actual)
    lead = 100*(a-b)/a
    close = lead <= 1
    off = 1-p.groupby("date").workingday.first()
    r = d.regret.to_numpy()
    band = np.select([lead == 0, close, lead <= 5], ["tie", "0-1", "1-5"], default="over 5")
    panel = pd.DataFrame(dict(date=d.index, off=off.values, choice=d.choice.to_numpy(),
                              runner_up=forecasts.columns.to_numpy()[top[:, 1]],
                              top_forecast=a, second_forecast=b, gap=a-b, percent=lead,
                              band=band, chosen_starts=first, runner_up_starts=second,
                              peak=d.peak.to_numpy(), regret=r, missed=(d.hit == 0).to_numpy()))
    save(panel, "margin_days")
    save(panel.groupby("band", sort=False).agg(
        days=("date", "size"), off=("off", "sum"), misses=("missed", "sum"),
        regret=("regret", "mean"), total=("regret", "sum"), worst=("regret", "max")
    ).reindex(["tie", "0-1", "1-5", "over 5"]).reset_index(), "margin_bands")
    ix = draws(len(r))

    def contrast(mask, keep):
        def mean(m):
            den = m[ix].sum(axis=1)
            return np.divide((r*m)[ix].sum(axis=1), den,
                             out=np.full(len(ix), np.nan), where=den > 0)
        lhs, rhs = mask & keep, ~mask & keep
        values = mean(lhs) - mean(rhs)
        low, high = np.nanquantile(values, [.025, .975])
        return dict(close_days=lhs.sum(), other_days=rhs.sum(), close_regret=r[lhs].mean(),
                    other_regret=r[rhs].mean(), share=r[lhs].sum()/r[keep].sum(),
                    gap=r[lhs].mean()-r[rhs].mean(), low=low, high=high,
                    valid_draws=np.isfinite(values).sum()), values

    all_days = np.ones(len(d), dtype=bool)
    checks = []
    for bound in (.5, 1., 2.):
        row, _ = contrast(lead <= bound, all_days)
        checks.append(dict(sample="all", cutoff_percent=bound, **row))
    for label, mask in [("without Aug 25", np.asarray(d.index != "2012-08-25")),
                        ("positive leads", lead > 0)]:
        row, _ = contrast(close, mask)
        checks.append(dict(sample=label, cutoff_percent=1., **row))
    # Standardize both groups to the same original work/off proportions.
    adjusted, samples = 0., np.zeros(len(ix))
    for status, label in [(0, "work"), (1, "off")]:
        keep = (panel.off == status).to_numpy()
        row, values = contrast(close, keep)
        checks.append(dict(sample=label, cutoff_percent=1., **row))
        adjusted += keep.mean()*row["gap"]
        samples += keep.mean()*values
    save(pd.DataFrame(checks), "margin_checks")
    lo, hi = np.nanquantile(samples, [.025, .975])
    save(pd.DataFrame([dict(spearman=panel.percent.corr(panel.regret, method="spearman"),
                            standardized_gap=adjusted, low=lo, high=hi,
                            valid_draws=np.isfinite(samples).sum())]), "margin_adjusted")


def seoul():
    """Change only exact workday ties with the saved 18:00 day-type choice."""
    x = read("seoul_windows")
    pred = x.pivot(index="date", columns="start", values="C")
    d = read("seoul_extended")
    t = d.pivot(index="date", columns="method", values="choice")
    f = read("fault_alignment")
    h = pd.to_datetime(f.hour)
    assert t.index.equals(pred.index) and len(t) == 80
    np.testing.assert_array_equal(pred.idxmax(axis=1), t.C)
    eq = (t.C.eq(17) & t["Day type"].eq(18) & pred[17].eq(pred[18]))
    assert eq.sum() == 31
    later = t.C.mask(eq, 18)
    tags = np.select([eq, t.C.eq(t["Day type"]), t.C.eq(19) & t["Day type"].eq(18),
                      t["Day type"].eq(18)],
                     ["17-18 tie", "same", "19 vs 18", "other work"], default="other off")
    out = pd.DataFrame(dict(date=t.index, original=t.C.values, rule=t["Day type"].values,
                            replay=later.values, group=tags))
    summary, deltas = [], []
    ix = draws(len(t))
    for unit, col in [("starts", "starts"), ("reports", "tickets")]:
        y = f.assign(date=h.dt.strftime("%Y-%m-%d"), clock=h.dt.hour).pivot(
            index="date", columns="clock", values=col)
        assert y.index.equals(t.index) and list(y.columns) == list(range(6, 22))
        counts = y.to_numpy()
        windows = counts[:, 1:] + counts[:, :-1]
        peak = windows.max(1)
        out[unit+"_peak"] = peak
        for hour in [17, 18, 19, 20]:
            out[f"{unit}_{hour}"] = y[hour].to_numpy()
        for key, pick in [("rule", t["Day type"]), ("profile", t.Profile), ("C", t.C), ("replay", later)]:
            selected = windows[np.arange(len(t)), pick.to_numpy()-6]
            out[unit+"_"+key] = selected
            hits = (10*selected >= 9*peak)
            if key != "replay":
                name = {"rule":"Day type", "profile":"Profile", "C":"C"}[key]
                reference = (d[d.method == name].set_index("date").actual if unit == "starts" else
                             read("fault_daily").query("unit=='tickets' and method==@name").set_index("date").covered)
                np.testing.assert_array_equal(selected, reference.reindex(t.index).values)
            summary.append(dict(unit=unit, method=key, days=len(t), hits=hits.sum(),
                                covered=selected.mean(), regret=(peak-selected).mean(),
                                tie_total=selected[eq].sum(), tie_hits=hits[eq].sum()))
        out[unit+"_loss"] = out[unit+"_rule"]-out[unit+"_C"]
        for a, b in [("rule","C"), ("replay","C"), ("rule","replay")]:
            z = out[unit+"_"+a] - out[unit+"_"+b]
            deltas.append(dict(unit=unit, first=a, second=b, **interval(z, ix)))
    save(out, "seoul_tie_days")
    save(pd.DataFrame(summary), "seoul_tie_levels")
    save(pd.DataFrame(deltas), "seoul_tie_deltas")
    save(out.groupby("group").agg(days=("date", "size"), missed_starts=("starts_loss", "sum"),
                                  missed_reports=("reports_loss", "sum")).reset_index(),
         "seoul_loss_sources")


if __name__ == "__main__":
    precision_and_cost()
    margins()
    seoul()
    for file in ("decision_scale", "hit_minima", "margin_bands", "margin_checks",
                 "margin_adjusted", "seoul_tie_levels", "seoul_tie_deltas", "seoul_loss_sources"):
        print(file)
        print(read(file).round(4).to_string(index=False))
