"""Perturb target-day and subsequent observations without scoring or fitting."""
from features import load, features, FULL, OUT
import numpy as np
import pandas as pd


def run():
    raw = load(final=True)
    reference = features(raw)
    old = reference[FULL].to_numpy()
    rows = []
    for i, day in enumerate(reference.date.unique(),1):
        changed = raw.copy()
        post = changed.dteday >= day
        changed.loc[post,"cnt"] += 10000
        changed.loc[post,["weathersit","temp","hum","windspeed"]] = 0
        after = features(changed)
        assert reference[["date","start"]].equals(after[["date","start"]])
        end = i*15
        assert (reference.date <= day).sum() == end
        different = int(np.count_nonzero(old[:end] != after[FULL].to_numpy()[:end]))
        updated = int((after.y.iloc[end-15:end] - reference.y.iloc[end-15:end] == 20000).sum())
        assert different == 0 and updated == 15
        rows.append((day,end,different,updated))
        if i % 100 == 0:
            print(i, "cutoffs passed",flush=True)
    assert len(rows)==698
    pd.DataFrame(rows,columns=["cutoff","prefix_windows","changed_features","altered_targets"]).to_csv(
        OUT/"cutoff_checks.csv",index=False)
    print("All 698 cutoffs passed.")


if __name__ == "__main__":
    run()
