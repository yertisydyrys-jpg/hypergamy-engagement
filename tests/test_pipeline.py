"""Smoke and correctness tests. Run: pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import main as engagement  # noqa: E402
import process_data as pdata  # noqa: E402


def test_welch_matches_classic_anova_up_to_welch_correction():
    """With equal n and equal variances, Welch F = classic F / b (b > 1 is Welch's correction)."""
    rng = np.random.default_rng(0)
    base = rng.normal(0, 1, 30)
    groups = [base + 0.0, base + 0.5, base + 1.0]  # identical variance and n
    k, n = 3, 30
    lam = k * (1 - 1 / k) ** 2 / (n - 1)
    b = 1 + 2 * (k - 2) / (k ** 2 - 1) * lam
    f_welch, _, df1, df2 = engagement.welch_anova(groups)
    f_classic, _ = stats.f_oneway(*groups)
    assert np.isclose(f_welch, f_classic / b, rtol=1e-9)
    assert df1 == 2 and np.isclose(df2, (k ** 2 - 1) / (3 * lam))


def test_welch_detects_shift_and_not_noise():
    rng = np.random.default_rng(1)
    same = [rng.normal(0, 1, 50) for _ in range(3)]
    shifted = [rng.normal(m, 1, 50) for m in (0, 0, 2)]
    assert engagement.welch_anova(same)[1] > 0.01
    assert engagement.welch_anova(shifted)[1] < 1e-6


def _real():
    return pd.read_csv(ROOT / "data" / "real" / "posts.csv")


def test_real_data_schema_and_no_duplicates():
    df = _real()
    assert {"post_id", "platform", "url", "views", "likes", "comments", "age_days"} <= set(df.columns)
    assert df["url"].is_unique and df["post_id"].is_unique
    assert set(df["platform"]) == {"TikTok", "Instagram"}
    assert engagement.completeness(df) >= 0.95


def test_er_formula_and_log_transform():
    d = engagement.calculate_metrics(pd.DataFrame(
        {"likes": [90], "comments": [10], "views": [1000]}), epsilon=1e-5)
    assert np.isclose(d["er_view"][0], 0.1) and np.isclose(d["log_er_view"][0], np.log(0.1 + 1e-5))


def test_primary_analysis_on_real_data():
    df = engagement.calculate_metrics(engagement.select(_real(), min_views=100))
    res = engagement.run_hypothesis_test(df, ["TikTok", "Instagram"])
    assert res["n"] == [78, 21]
    assert 0.0 <= res["eta_squared"] <= 1.0 and 0.0 <= res["p_value"] <= 1.0
    assert res["diff_ci_low"] < res["mean_diff"] < res["diff_ci_high"]
    # for k = 2 Welch's ANOVA must equal Welch's t-test (F = t^2, same p)
    g = [df.loc[df["platform"] == p, "log_er_view"] for p in ("TikTok", "Instagram")]
    t, p = stats.ttest_ind(g[0], g[1], equal_var=False)
    assert np.isclose(res["f_statistic"], t ** 2) and np.isclose(res["p_value"], p)


def test_kruskal_wallis_matches_scipy_and_epsilon_squared():
    df = pd.DataFrame({
        "platform": ["A"] * 4 + ["B"] * 4 + ["C"] * 4,
        "log_er_view": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
    })
    h, p = stats.kruskal(
        df[df["platform"] == "A"]["log_er_view"],
        df[df["platform"] == "B"]["log_er_view"],
        df[df["platform"] == "C"]["log_er_view"],
    )
    res = engagement.kruskal_wallis(df, ["A", "B", "C"])
    n = len(df)
    expected_eps = h * (n + 1) / (n ** 2 - 1)
    assert np.isclose(res["h_statistic"], h)
    assert np.isclose(res["p_value"], p)
    assert np.isclose(res["epsilon_squared"], expected_eps)


def test_dunn_bonferroni_known_synthetic_answer():
    df = pd.DataFrame({
        "platform": ["A", "B", "C"],
        "log_er_view": [1.0, 2.0, 3.0],
    })
    rows = engagement.dunn_bonferroni(df, ["A", "B", "C"])
    assert len(rows) == 3
    for row in rows:
        assert np.isclose(row["bonferroni_p_value"], min(1.0, row["raw_p_value"] * 3))
        assert set(row) >= {"platform_a", "platform_b", "raw_p_value", "bonferroni_p_value"}


def test_raw_logs_pass_completeness_guardrail():
    raw = pdata.load_jsonl()
    assert pdata.validate_raw(raw) >= 0.95


def test_warmup_filter_keeps_only_eval_runs():
    raw = pdata.load_jsonl()
    ev = pdata.filter_warmup(raw)
    assert set(ev["phase"]) == {"eval"} and len(ev) < len(raw)


def test_bootstrap_ci_is_deterministic_and_brackets_mean():
    x = np.random.default_rng(2).normal(100, 10, 200)
    lo1, hi1 = pdata.bootstrap_ci(x)
    lo2, hi2 = pdata.bootstrap_ci(x)
    assert (lo1, hi1) == (lo2, hi2) and lo1 < x.mean() < hi1


def test_wilson_ci_bounds():
    lo, hi = pdata.wilson_ci(3, 150)
    assert 0.0 <= lo < 3 / 150 < hi <= 1.0
