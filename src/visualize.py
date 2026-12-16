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
    print(f"Saved {DEST}.pdf and .png")


if __name__ == "__main__":
    main()
