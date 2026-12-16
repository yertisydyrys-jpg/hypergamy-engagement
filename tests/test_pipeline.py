"""Regression checks on the public snapshot. Run pytest -q from the repository root."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import main as analysis  # noqa: E402
from process_data import audit  # noqa: E402


@pytest.fixture(scope="module")
def raw():
    return pd.read_csv(ROOT / "data/real/posts.csv")


@pytest.fixture(scope="module")
def primary(raw):
    return analysis.calculate_metrics(analysis.select(raw, min_views=100))


@pytest.fixture(scope="module")
def groups(primary):
    return [primary.loc[primary.platform == p, "log_er_view"].to_numpy()
            for p in ("TikTok", "Instagram")]


def test_input(raw):
    assert raw.url.is_unique and raw.post_id.is_unique
    assert raw.platform.value_counts().to_dict() == {"TikTok": 80, "Instagram": 24, "YouTube": 50}
    assert set(raw.collected_at) == {"2026-12-15", "2026-12-16"}
    assert analysis.completeness(raw) >= .95


def test_sample_flow(raw):
    flow = audit(raw, analysis.load_config()).set_index("platform")
    assert (flow.posts == flow.incomplete + flow.below_threshold_complete + flow.primary).all()
    assert flow.incomplete.to_dict() == {"TikTok": 0, "Instagram": 3, "YouTube": 1}
    assert flow.primary.to_dict() == {"TikTok": 78, "Instagram": 21, "YouTube": 47}


def test_primary_filter(raw, primary):
    valid = raw[["views", "likes", "comments"]].notna().all(axis=1)
    assert set(primary.post_id) == set(raw.loc[valid & (raw.views >= 100), "post_id"])


def test_er_formula(primary):
    rates = (primary.likes + primary.comments) / primary.views
    np.testing.assert_allclose(primary.er_view, rates)
    np.testing.assert_allclose(primary.log_er_view, np.log(rates + 1e-5))


def test_welch(groups):
    f, p, df1, df2 = analysis.welch_anova(groups)
    test = stats.ttest_ind(*groups, equal_var=False)
    np.testing.assert_allclose([f, p, df1, df2], [test.statistic**2, test.pvalue, 1, test.df])


def test_effect_size(primary, groups):
    result = analysis.run_hypothesis_test(primary, ["TikTok", "Instagram"])
    within = sum(((x - x.mean())**2).sum() for x in groups)
    assert result["eta_squared"] == pytest.approx(1 - within / np.sum(
        (primary.loc[primary.platform != "YouTube", "log_er_view"] - primary.loc[primary.platform != "YouTube", "log_er_view"].mean())**2))
    assert not result["hypothesis_rejected"]
    assert not result["dunn"]


def test_bootstrap(groups):
    interval = analysis.bootstrap_diff_ci(*groups)
    assert interval == analysis.bootstrap_diff_ci(*groups, n_boot=10000, seed=42)
    assert interval == pytest.approx((-.2777, .2377), abs=.00005)


def test_rank_and_spread(primary, groups):
    res = analysis.run_hypothesis_test(primary, ["TikTok", "Instagram"])
    assert res["bf_p"] == pytest.approx(stats.levene(*groups, center="median").pvalue)
    assert res["mwu_p"] == pytest.approx(stats.mannwhitneyu(*groups, alternative="two-sided").pvalue)
    assert res["kruskal"]["p_value"] == pytest.approx(stats.kruskal(*groups).pvalue)


@pytest.mark.parametrize("filters, expected", [
    ({}, .4406),
    ({"min_views": 100, "min_age_days": 7}, .4436),
    ({"min_views": 100, "drop_unreviewed": True}, .8246),
])
def test_sensitivity(raw, filters, expected):
    sample = analysis.calculate_metrics(analysis.select(raw[raw.platform != "YouTube"], **filters))
    groups = [g.log_er_view.to_numpy() for _, g in sample.groupby("platform")]
    assert analysis.welch_anova(groups)[1] == pytest.approx(expected, abs=.00005)


def test_three_platform(primary):
    from three_platform import directed
    ps=['TikTok','Instagram','YouTube']
    r=analysis.run_hypothesis_test(primary,ps)
    assert r['n']==[78,21,47]
    assert len(r['dunn'])==3
    assert r['p_value']==pytest.approx(1.1274914e-9,rel=1e-6)
    for x in directed(primary,ps):
        a=primary.loc[primary.platform==x['platform_a'],'log_er_view']; b=primary.loc[primary.platform=='YouTube','log_er_view']
        assert x['adjusted_p']==pytest.approx(2*stats.ttest_ind(a,b,equal_var=False,alternative='greater').pvalue)
        assert x['supported']
