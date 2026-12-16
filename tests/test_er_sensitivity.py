
import numpy as np
import pandas as pd
import pytest

from src.er_sensitivity import (
    load_data,
    analyze,
    compare_platforms,
    OFFSETS,
)


@pytest.fixture(scope="module")
def dataset():
    return load_data()


@pytest.fixture(scope="module")
def results(dataset):
    return analyze(dataset)


def test_sample_size(dataset):
    assert len(dataset) == 146

    assert dataset.groupby("platform").size().to_dict() == {
        "TikTok": 78,
        "Instagram": 21,
        "YouTube": 47,
    }

    assert (dataset["views"] >= 100).all()

    assert not dataset[
        ["views", "likes", "comments"]
    ].isna().any().any()


def test_all_scenarios(results):
    assert len(results) == 12

    assert set(results["offset"]) == set(OFFSETS)

    assert set(results["metric"]) == {
        "likes+comments",
        "likes only",
        "comments only",
    }

    assert not results.duplicated(
        subset=["metric", "offset"]
    ).any()


def test_valid_statistics(results):
    columns = [
        "tiktok_diff",
        "instagram_diff",
        "tiktok_adjusted_p",
        "instagram_adjusted_p",
    ]

    assert np.isfinite(
        results[columns].to_numpy()
    ).all()

    for column in [
        "tiktok_adjusted_p",
        "instagram_adjusted_p",
    ]:
        assert results[column].between(0, 1).all()


def test_combined_metric_robustness(results):
    combined = results[
        results["metric"] == "likes+comments"
    ]

    assert len(combined) == 4
    assert combined["h1_supported"].all()


def test_likes_only_robustness(results):
    likes = results[
        results["metric"] == "likes only"
    ]

    assert len(likes) == 4
    assert likes["h1_supported"].all()


def test_comments_only_limitation(results):
    comments = results[
        results["metric"] == "comments only"
    ]

    assert len(comments) == 4
    assert not comments["h1_supported"].any()

    assert (comments["tiktok_diff"] < 0).all()
    assert (comments["instagram_diff"] < 0).all()


def test_primary_result(results):
    primary = results[
        (results["metric"] == "likes+comments")
        & np.isclose(results["offset"], 1e-5)
    ].iloc[0]

    assert primary["tiktok_diff"] == pytest.approx(
        0.7072205720323037
    )

    assert primary["instagram_diff"] == pytest.approx(
        0.7257789200156308
    )

    assert primary["tiktok_adjusted_p"] == pytest.approx(
        2.6718531310459025e-6,
        rel=1e-6,
        abs=1e-15,
    )

    assert primary["instagram_adjusted_p"] == pytest.approx(
        1.5659095934302217e-9,
        rel=1e-6,
        abs=1e-15,
    )


def test_directional_comparison():
    df = pd.DataFrame({
        "platform": [
            "TikTok", "TikTok", "TikTok",
            "YouTube", "YouTube", "YouTube",
        ]
    })

    values = pd.Series([
        3.0, 4.0, 5.0,
        1.0, 1.5, 2.0,
    ])

    diff, adjusted_p = compare_platforms(
        df, values, "TikTok"
    )

    assert diff > 0
    assert adjusted_p < 0.05
