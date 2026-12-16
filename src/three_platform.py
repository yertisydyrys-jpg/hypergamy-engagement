from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from main import (
    load_config,
    select,
    calculate_metrics,
    run_hypothesis_test,
    describe,
    bootstrap_diff_ci,
    completeness,
)


def directed(d, platforms, n_boot=10000, seed=42):
    rows = []

    for p in platforms[:2]:
        a = d.loc[
            d.platform == p, "log_er_view"
        ].to_numpy()

        b = d.loc[
            d.platform == "YouTube", "log_er_view"
        ].to_numpy()

        t = stats.ttest_ind(
            a,
            b,
            equal_var=False,
            alternative="greater",
        )

        diff = a.mean() - b.mean()

        se = np.sqrt(
            a.var(ddof=1) / len(a)
            + b.var(ddof=1) / len(b)
        )

        lo, hi = bootstrap_diff_ci(
            a, b, n_boot, seed
        )

        pooled = np.sqrt(
            (
                (len(a) - 1) * a.var(ddof=1)
                + (len(b) - 1) * b.var(ddof=1)
            )
            / (len(a) + len(b) - 2)
        )

        g = (
            diff / pooled
            * (1 - 3 / (4 * (len(a) + len(b)) - 9))
        )

        rows.append(
            dict(
                platform_a=p,
                platform_b="YouTube",
                t=t.statistic,
                df=t.df,
                mean_diff=diff,
                hedges_g=g,
                bootstrap_low=lo,
                bootstrap_high=hi,
                simultaneous_lower=(
                    diff - stats.t.ppf(0.975, t.df) * se
                ),
                p=t.pvalue,
                adjusted_p=min(1, 2 * t.pvalue),
                supported=bool(
                    diff > 0 and 2 * t.pvalue < 0.05
                ),
            )
        )

    return rows


def run():
    # 1. Load configuration and real data
    c = load_config()

    raw = pd.read_csv(
        c["paths"]["real_data"]
    )

    ps = c["data_processing"]["platforms"]

    assert completeness(raw) >= 0.95

    # 2. Create output directories
    dest = Path("data/processed")
    dest.mkdir(parents=True, exist_ok=True)

    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)

    # 3. Define sensitivity analysis scenarios
    scenarios = {
        "primary": dict(min_views=100),
        "all_complete": {},
        "age_7": dict(
            min_views=100,
            min_age_days=7,
        ),
        "exclude_review": dict(
            min_views=100,
            drop_unreviewed=True,
        ),
    }

    sens = []
    ds = []
    hs = []
    cis = []
    summaries = []

    # 4. Run statistical analysis
    for name, kw in scenarios.items():

        d = calculate_metrics(
            select(raw, **kw)
        )

        r = run_hypothesis_test(d, ps)
        h = directed(d, ps)
        k = r["kruskal"]

        sens.append(
            dict(
                scenario=name,
                **dict(
                    zip(
                        [
                            "n_tiktok",
                            "n_instagram",
                            "n_youtube",
                        ],
                        r["n"],
                    )
                ),
                welch_F=r["f_statistic"],
                df1=r["df1"],
                df2=r["df2"],
                welch_p=r["p_value"],
                eta_squared=r["eta_squared"],
                kruskal_h=k["h_statistic"],
                kruskal_p=k["p_value"],
                epsilon_squared=k["epsilon_squared"],
                bf_F=r["bf_stat"],
                bf_p=r["bf_p"],
                h1_supported=all(
                    x["supported"] for x in h
                ),
            )
        )

        # 5. Dunn-Bonferroni comparisons
        for x in r["dunn"]:

            a = d.loc[
                d.platform == x["platform_a"],
                "log_er_view",
            ]

            b = d.loc[
                d.platform == x["platform_b"],
                "log_er_view",
            ]

            x["rank_biserial"] = (
                2 * stats.mannwhitneyu(a, b).statistic
                / (len(a) * len(b))
                - 1
            )

            ds.append(
                dict(scenario=name, **x)
            )

        # 6. Directional H1 comparisons
        hs.extend(
            dict(scenario=name, **x)
            for x in h
        )

        # 7. Bootstrap confidence intervals
        for p in ps:

            g = d[d.platform == p]

            rng = np.random.default_rng(42)

            idx = rng.integers(
                0,
                len(g),
                (10000, len(g)),
            )

            metrics = [
                (
                    "mean_log_er",
                    g.log_er_view.to_numpy(),
                    np.mean,
                ),
                (
                    "median_er_pct",
                    100 * g.er_view.to_numpy(),
                    np.median,
                ),
            ]

            for metric, values, func in metrics:

                lo, hi = np.percentile(
                    func(values[idx], axis=1),
                    [2.5, 97.5],
                )

                cis.append(
                    dict(
                        scenario=name,
                        platform=p,
                        metric=metric,
                        low=lo,
                        high=hi,
                    )
                )

        # 8. Descriptive statistics
        summaries.append(
            describe(d, ps).assign(
                scenario=name
            )
        )

    # 9. Reproduce legacy two-platform analysis
    legacy = calculate_metrics(
        select(
            raw[raw.platform != "YouTube"],
            min_views=100,
        )
    )

    l = run_hypothesis_test(
        legacy, ps[:2]
    )

    legacy_p_values = [
        round(x, 4)
        for x in [
            l["p_value"],
            l["mwu_p"],
            l["bf_p"],
            l["kruskal"]["p_value"],
        ]
    ]

    assert legacy_p_values == [
        0.8890,
        0.1541,
        0.0019,
        0.1529,
    ], "Legacy reproducibility check failed"

    # 10. Prepare output tables
    tables = {
        "real_engagement_summary": pd.concat(
            summaries,
            ignore_index=True,
        ),

        "real_sensitivity": pd.DataFrame(sens),

        "real_dunn_bonferroni": pd.DataFrame(ds),

        "real_h1_comparisons": pd.DataFrame(hs),

        "real_bootstrap_ci": pd.DataFrame(cis),

        "real_legacy": pd.DataFrame(
            [
                {
                    k: v
                    for k, v in l.items()
                    if k not in [
                        "kruskal",
                        "dunn",
                        "platforms",
                        "n",
                    ]
                }
                | {
                    "kruskal_p": l["kruskal"]["p_value"]
                }
            ]
        ),
    }

    # 11. Export CSV tables
    lines = [
        "Real data; alpha=.05; bootstrap=10000; "
        "seed=42; percentile 95% CI; "
        "H1 Bonferroni family of two."
    ]

    for name, t in tables.items():

        t.to_csv(
            dest / (name + ".csv"),
            index=False,
            float_format="%.10g",
        )

        lines.extend(
            [
                name,
                t.to_string(
                    index=False,
                    float_format=lambda x: f"{x:.8g}",
                ),
            ]
        )

    # 12. Save results log
    log_path = results_dir / "log.txt"

    log_path.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    # 13. Print results to terminal
    print("\n".join(lines))
