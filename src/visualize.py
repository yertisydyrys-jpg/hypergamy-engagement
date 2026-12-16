"""Plot the observed primary sample. Each dot represents one post."""
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from main import calculate_metrics, load_config, select

DEST = Path("reports/figures/fig3_real_engagement")
COLORS = ("#106F79", "#C05127", "#6051A1")


def plot(posts, platforms, epsilon):
    mpl.rcParams.update({"pdf.fonttype": 42, "font.size": 11})
    fig, ax = plt.subplots(figsize=(6.2, 2.8))
    labels = []
    for i, platform in enumerate(platforms):
        x = np.sort(posts.loc[posts.platform == platform, "log_er_view"].to_numpy())
        # Spread the points vertically in a deterministic pattern, preserving every x.
        offsets = ((np.arange(len(x)) * 0.61803398875) % 1 - .5) * .52
        ax.scatter(x, i + offsets, s=22, c=COLORS[i], alpha=.82, linewidth=0)
        ax.scatter(x.mean(), i, s=70, marker="D", color="#152334",
                   edgecolors="white", linewidths=1, zorder=4)
        labels.append(f"{platform}\n(n = {len(x)})")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - .45, -.55)
    power = int(np.floor(np.log10(epsilon)))
    coefficient = epsilon / 10**power
    scale = "" if coefficient == 1 else rf"{coefficient:g}\times "
    ax.set_xlabel(rf"$\ln(\mathrm{{ER}}_{{\mathrm{{view}}}} + {scale}10^{{{power}}})$")
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#DCE3EA", linewidth=.7)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors="#22334A")
    ax.scatter([], [], color="#536273", label="Post", s=22)
    ax.scatter([], [], color="#152334", marker="D", label="Mean", s=45)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2, frameon=False,
              borderaxespad=0, handletextpad=.15, columnspacing=1)
    fig.tight_layout(pad=.45)
    return fig


def main():
    config = load_config()
    dp = config["data_processing"]
    raw = pd.read_csv(config["paths"]["real_data"])
    posts = calculate_metrics(select(raw, dp["min_views"]), dp["epsilon"])
    fig = plot(posts, dp["platforms"], dp["epsilon"])
    DEST.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(DEST.with_suffix(".pdf"), metadata={"CreationDate": None})
    fig.savefig(DEST.with_suffix(".png"), dpi=300)
    plt.close(fig)
    labels=[f"{p} (n={sum(posts.platform==p)})" for p in dp["platforms"]]
    def save(fig,name):
        fig.tight_layout(); fig.savefig(DEST.parent/(name+".pdf"),metadata={"CreationDate":None}); fig.savefig(DEST.parent/(name+".png"),dpi=300); plt.close(fig)
    fig,ax=plt.subplots(figsize=(6.2,3)); ax.boxplot([100*posts.loc[posts.platform==p,"er_view"] for p in dp["platforms"]],labels=labels); ax.set_ylabel("Engagement rate (%)"); save(fig,"fig1_er_distribution")
    summary=pd.read_csv("data/processed/real_engagement_summary.csv").query("scenario == 'primary'"); ci=pd.read_csv("data/processed/real_bootstrap_ci.csv").query("scenario == 'primary' and metric == 'mean_log_er'").set_index("platform").loc[dp["platforms"]]; m=summary.mean_log_er.to_numpy()
    fig,ax=plt.subplots(figsize=(6.2,3)); ax.errorbar(range(3),m,yerr=[m-ci.low.to_numpy(),ci.high.to_numpy()-m],fmt="o",capsize=4); ax.set_xticks(range(3),labels); ax.set_ylabel("Mean log ER (95% bootstrap CI)"); save(fig,"fig2_bootstrap_ci")
    h=pd.read_csv("data/processed/real_h1_comparisons.csv"); fig,ax=plt.subplots(figsize=(6.2,3.4));
    for i,p in enumerate(dp["platforms"][:2]):
        g=h[h.platform_a==p]; y=np.arange(len(g))+(i-.5)*.18; m=g.mean_diff.to_numpy(); ax.errorbar(m,y,xerr=[m-g.bootstrap_low.to_numpy(),g.bootstrap_high.to_numpy()-m],fmt="o",capsize=3,label=p+" vs YouTube")
    ax.set_yticks(range(4),["Primary (78/21/47)","All complete (80/21/49)","Age ≥7 (64/19/46)","Exclude review (68/19/47)"]); ax.axvline(0,color="gray",linestyle="--"); ax.set_xlabel("Mean log ER difference (95% bootstrap CI)"); ax.legend(fontsize=8); save(fig,"fig4_sensitivity")
    print(f"Saved {DEST}.pdf and .png")


if __name__ == "__main__":
    main()
