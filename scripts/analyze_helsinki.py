"""Generate retrospective Helsinki figures and descriptive metrics from the integrated dataset."""
import os
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

root = Path(os.environ["AERO_ROOT"])
df = pd.read_parquet(root / "data/processed/helsinki_daily.parquet")
df["date"] = pd.to_datetime(df.date, utc=True).dt.tz_localize(None)
df = df.sort_values("date").set_index("date")
out = root / "results"
figdir = out / "figures"
figdir.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"figure.dpi": 120, "savefig.dpi": 180, "font.size": 11,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.labelcolor": "#25354a",
                     "text.color": "#17283c", "axes.edgecolor": "#9caaba"})
blue, teal, amber = "#215b93", "#008c83", "#cb7628"
target = "mean_departure_delay_min"
valid = df[target].notna() & df.FLT_DEP_IFR_2.gt(0)
d = df.loc[valid].copy()
if d.empty:
    raise ValueError("No valid delay observations")

def save(fig, name, note):
    fig.text(0.10, 0.015, note, fontsize=8, color="#526579")
    fig.tight_layout(rect=(0.02, 0.045, 0.99, 0.98))
    fig.savefig(figdir / (name + ".png"), bbox_inches="tight")
    fig.savefig(figdir / (name + ".svg"), bbox_inches="tight")
    plt.close(fig)

def weighted(g):
    return g.DLY_ALL_PRE_2.sum() / g.FLT_DEP_IFR_2.sum()

annual = d.groupby(d.index.year).agg(days=(target, "size"),
    covered_departures=("FLT_DEP_IFR_2", "sum"),
    total_delay_minutes=("DLY_ALL_PRE_2", "sum"),
    mean_daily_delay=(target, "mean"))
annual["weighted_delay_min"] = annual.total_delay_minutes / annual.covered_departures
annual.to_csv(out / "helsinki_annual_summary.csv", index_label="year")
fig, ax = plt.subplots(figsize=(10.5, 4.8))
bars = ax.bar(annual.index.astype(str), annual.weighted_delay_min,
              color=[amber if y == 2026 else blue for y in annual.index])
ax.bar_label(bars, fmt="%.1f", padding=4)
ax.set_ylim(0, annual.weighted_delay_min.max()*1.20)
ax.set(title="Helsinki Airport | Annual departure delay",
       ylabel="Minutes per covered departure", xlabel="Calendar year")
ax.grid(axis="y", alpha=.18)
save(fig, "annual_departure_delay", "Source: EUROCONTROL. 2026 covers January–October; weighted by reported departures.")

fig, ax = plt.subplots(figsize=(12, 4.8))
ax.plot(d.index, d[target], color=blue, alpha=.30, lw=.7, label="Daily mean")
rolling = d.DLY_ALL_PRE_2.rolling("30D", min_periods=20).sum() / d.FLT_DEP_IFR_2.rolling("30D", min_periods=20).sum()
ax.plot(rolling.index, rolling, color=teal, lw=2, label="30-day weighted average")
ax.set(title="Helsinki Airport | Delay dynamics over time", ylabel="Minutes per covered departure")
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.legend(frameon=False)
ax.grid(alpha=.15)
save(fig, "delay_time_series", "Source: EUROCONTROL. Retrospective observations; not predictions.")

monthly = d.groupby(d.index.to_period("M")).agg(total_delay=("DLY_ALL_PRE_2", "sum"), covered_departures=("FLT_DEP_IFR_2", "sum"))
monthly["delay"] = monthly.total_delay / monthly.covered_departures
monthly["year"] = monthly.index.year
monthly["month"] = monthly.index.month
heat = monthly.pivot(index="year", columns="month", values="delay").reindex(columns=range(1,13))
fig, ax = plt.subplots(figsize=(11,4.9))
im = ax.imshow(heat.values, cmap="YlOrRd", aspect="auto")
ax.set_xticks(range(12), ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"])
ax.set_yticks(range(len(heat)), heat.index)
for i in range(len(heat)):
    for j in range(12):
        v = heat.iloc[i,j]
        if pd.notna(v):
            ax.text(j,i,f"{v:.1f}",ha="center",va="center",fontsize=9,
                    color="white" if v > .68*np.nanmax(heat.values) else "#17283c")
fig.colorbar(im, ax=ax, label="Minutes per covered departure")
ax.set_title("Helsinki Airport | Monthly delay seasonality")
save(fig, "monthly_delay_heatmap", "Source: EUROCONTROL. Blank cells indicate unavailable months, not zero delay.")

fig, axes = plt.subplots(1,3,figsize=(13,4.6),sharey=True)
for ax, col, label in zip(axes, ["temperature_mean_c","wind_max_ms","visibility_min_km"],
                         ["Mean temperature (°C)","Maximum wind (m/s)","Minimum visibility (km)"]):
    subset = d[[col,target]].dropna()
    rho = subset[col].corr(subset[target],method="spearman")
    ax.scatter(subset[col],subset[target],s=9,alpha=.25,color=blue,edgecolors="none")
    ax.set(xlabel=label,title=f"Spearman ρ = {rho:.2f}")
    ax.grid(alpha=.12)
axes[0].set_ylabel("Daily mean departure delay (min)")
fig.suptitle("Observed weather and departure delays",fontweight="bold")
save(fig, "weather_delay_associations", "Sources: EUROCONTROL and IEM. Same-day associations are descriptive, not causal or forecast results.")

cols = [target,"FLT_DEP_1","FLT_ARR_1","temperature_mean_c","wind_mean_ms","wind_max_ms","visibility_min_km"]
corr = d[cols].corr(method="spearman")
corr.to_csv(out / "helsinki_spearman_correlations.csv")
summary = {"rows":len(df),"valid_target_days":len(d),"weighted_mean_delay_min":float(weighted(d)),
           "daily_delay_median_min":float(d[target].median()),
           "daily_delay_p90_min":float(d[target].quantile(.90)),
           "daily_delay_max_min":float(d[target].max()),
           "max_delay_date":str(d[target].idxmax().date()),
           "covered_departures":int(d.FLT_DEP_IFR_2.sum()),
           "total_delay_minutes":float(d.DLY_ALL_PRE_2.sum()),
           "weather_spearman":{c:float(corr.loc[target,c]) for c in cols[3:]}}
(out / "helsinki_eda_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(annual.round(3).to_string())
print(json.dumps(summary,indent=2))
print("Figures saved:",figdir)
