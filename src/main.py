"""RQ2 engagement analysis for the real TikTok and Instagram data.

Primary test: Welch one-way ANOVA on log(ER_view + eps).
Robustness: Mann-Whitney U, percentile bootstrap CI, Brown-Forsythe,
Kruskal-Wallis, and Dunn-Bonferroni comparisons when k >= 3.
"""
import os
from itertools import combinations

import numpy as np
import pandas as pd
import yaml
from scipy import stats


def load_config(config_path="configs/config.yaml"):
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def calculate_metrics(df, epsilon=1e-5):
    df = df.copy()
    df["er_view"] = (df["likes"] + df["comments"]) / df["views"]
    df["log_er_view"] = np.log(df["er_view"] + epsilon)
    return df


def completeness(df, cols=("views", "likes", "comments")):
    return float(df[list(cols)].notna().all(axis=1).mean())


def select(df, min_views=0, min_age_days=0, drop_unreviewed=False):
    d = df.dropna(subset=["views", "likes", "comments"])
    d = d[(d["views"] >= max(min_views, 1)) & (d["age_days"] >= min_age_days)]
    if drop_unreviewed:
        d = d[d["topic"] != "Needs Content Review"]
    return d


def welch_anova(groups):
    """Welch heteroscedasticity-robust one-way ANOVA."""
    k = len(groups)
    n = np.array([len(g) for g in groups], dtype=float)
    m = np.array([np.mean(g) for g in groups])
    v = np.array([np.var(g, ddof=1) for g in groups])
    w = n / v
    w_sum = w.sum()
    m_w = np.sum(w * m) / w_sum
    a = np.sum(w * (m - m_w) ** 2) / (k - 1)
    lam = np.sum((1 - w / w_sum) ** 2 / (n - 1))
    b = 1 + 2 * (k - 2) / (k ** 2 - 1) * lam
    f_stat = a / b
    df1, df2 = k - 1, (k ** 2 - 1) / (3 * lam)
    return float(f_stat), float(stats.f.sf(f_stat, df1, df2)), float(df1), float(df2)


def kruskal_wallis(df, platforms, group_column="platform", value_column="log_er_view"):
    """Kruskal-Wallis and epsilon-squared for k >= 2."""
    groups = [df.loc[df[group_column] == p, value_column].to_numpy(dtype=float) for p in platforms]
    h_stat, p_val = stats.kruskal(*groups)
    n = sum(len(g) for g in groups)
    epsilon_sq = h_stat * (n + 1) / (n * n - 1) if n > 1 else 0.0
    return {
        "h_statistic": float(h_stat),
        "p_value": float(p_val),
        "epsilon_squared": float(epsilon_sq),
    }


def dunn_bonferroni(df, platforms, group_column="platform", value_column="log_er_view"):
    """Dunn pairwise tests with average ranks and Bonferroni correction."""
    ranks = stats.rankdata(df[value_column].to_numpy(dtype=float), method="average")
    rank_df = df[[group_column]].copy()
    rank_df["_rank"] = ranks
    rank_means = rank_df.groupby(group_column)["_rank"].mean()
    n = len(df)

    _, counts = np.unique(ranks, return_counts=True)
    tie_term = np.sum(counts ** 3 - counts)
    tie_correction = 1.0 - tie_term / (n ** 3 - n) if n > 1 else 1.0

    pairs = list(combinations(platforms, 2))
    rows = []
    for left, right in pairs:
        n_left = int((rank_df[group_column] == left).sum())
        n_right = int((rank_df[group_column] == right).sum())
        variance = (n * (n + 1) / 12.0) * tie_correction * (1.0 / n_left + 1.0 / n_right)
        z_stat = (rank_means[left] - rank_means[right]) / np.sqrt(variance)
        raw_p = float(2.0 * stats.norm.sf(abs(z_stat)))
        adjusted_p = float(min(1.0, raw_p * len(pairs)))
        rows.append({
            "platform_a": left,
            "platform_b": right,
            "z_statistic": float(z_stat),
            "raw_p_value": raw_p,
            "bonferroni_p_value": adjusted_p,
            "significant": bool(adjusted_p < 0.05),
        })
    return rows


def bootstrap_diff_ci(a, b, n_boot=10000, seed=42):
    rng = np.random.default_rng(seed)
    ia = rng.integers(0, len(a), (n_boot, len(a)))
    ib = rng.integers(0, len(b), (n_boot, len(b)))
    diffs = np.asarray(a)[ia].mean(axis=1) - np.asarray(b)[ib].mean(axis=1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return float(lo), float(hi)


def run_hypothesis_test(df, platforms, alpha=0.05, n_boot=10000, seed=42):
    groups = [df.loc[df["platform"] == p, "log_er_view"].values for p in platforms]
    f_stat, p_val, df1, df2 = welch_anova(groups)

    df = df[df.platform.isin(platforms)]
    all_data = df["log_er_view"].values
    grand = all_data.mean()
    ss_total = np.sum((all_data - grand) ** 2)
    ss_between = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    eta_sq = float(ss_between / ss_total) if ss_total > 0 else 0.0

    res = {
        "platforms": list(platforms), "n": [len(g) for g in groups],
        "f_statistic": f_stat, "df1": df1, "df2": df2,
        "p_value": p_val, "eta_squared": eta_sq,
        "hypothesis_rejected": bool(p_val < alpha),
    }
    if len(groups) == 2:
        u, p_mwu = stats.mannwhitneyu(groups[0], groups[1], alternative="two-sided")
        lo, hi = bootstrap_diff_ci(groups[0], groups[1], n_boot, seed)
        bf_stat, bf_p = stats.levene(groups[0], groups[1], center="median")
        res.update({
            "bf_stat": float(bf_stat), "bf_p": float(bf_p),
            "mwu_u": float(u), "mwu_p": float(p_mwu),
            "rank_biserial": float(2 * u / (len(groups[0]) * len(groups[1])) - 1),
            "mean_diff": float(groups[0].mean() - groups[1].mean()),
            "diff_ci_low": lo, "diff_ci_high": hi,
        })

    bf = stats.levene(*groups, center="median")
    res.update(bf_stat=float(bf.statistic), bf_p=float(bf.pvalue))
    res["kruskal"] = kruskal_wallis(df, platforms)
    res["dunn"] = dunn_bonferroni(df, platforms) if len(platforms) >= 3 else []
    return res


def describe(df, platforms):
    rows = []
    for p in platforms:
        g = df[df["platform"] == p]
        x = g["log_er_view"].values
        rows.append({
            "platform": p, "n": len(g),
            "median_views": float(g["views"].median()),
            "median_er_pct": float(100 * g["er_view"].median()),
            "mean_log_er": float(x.mean()),
            "sd_log_er": float(x.std(ddof=1)),
            "median_log_er": float(np.median(x)),
        })
    return pd.DataFrame(rows)


def main():
    from three_platform import run
    run()


if __name__ == "__main__":
    main()
