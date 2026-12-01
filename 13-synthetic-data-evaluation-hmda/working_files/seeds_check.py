"""Extra checks: seed-to-seed variation, and whether thin-group synthetic rows look more like the group or the pool."""
import numpy as np, pandas as pd, synth_lab10 as s
real23 = s.prep(pd.read_csv(s.PILOT / "outputs" / "curated_subset_fort_bend_2023.csv", low_memory=False))
rows = []
for seed in range(1, 11):
    syn = s.synthesize(real23, {g: 300 for g in s.THIN + s.CONTROL}, np.random.default_rng(seed))
    for g, x in syn.groupby("derived_race"):
        rows.append({"seed": seed, "group": g, "denial_rate_pct": round(100 * x.denied.mean(), 1)})
sd = pd.DataFrame(rows).groupby("group").denial_rate_pct.agg(["min", "mean", "max"]).round(1)
sd.to_csv(s.OUT / "seed_variation.csv"); print(sd)
syn = pd.read_csv(s.OUT / "synthetic_full.csv", dtype={"loan_type": str, "preapproval": str})
out = []
for g in s.THIN:
    r, x = real23[real23.derived_race == g], syn[syn.derived_race == g]
    for c in ["derived_ethnicity", "derived_sex", "age_group", "loan_type", "dti_band"]:
        out.append({"group": g, "column": c, "tvd_syn_vs_real_group": s.tvd(r[c], x[c]),
                    "tvd_syn_vs_all_applicants": s.tvd(real23[c], x[c]),
                    "tvd_real_group_vs_all_applicants": s.tvd(real23[c], r[c])})
pool = pd.DataFrame(out); pool.to_csv(s.OUT / "group_vs_pool.csv", index=False); print(pool.to_string(index=False))
print("overall 2023 denial", round(100 * real23.denied.mean(), 1))
