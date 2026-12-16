
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ttest_ind


ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data" / "real" / "posts.csv"
OUTPUT = (
    ROOT / "data" / "processed" / "real_er_sensitivity.csv"
)

OFFSETS = (1e-6, 1e-5, 1e-4, 1e-3)
ALPHA = 0.05


def load_data(path=INPUT):
    df = pd.read_csv(path)

    required = ["views", "likes", "comments"]

    for column in required:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df = df.dropna(subset=required).copy()
    df = df[df["views"] >= 100].copy()

    if not np.isfinite(df[required].to_numpy()).all():
        raise ValueError("Non-finite engagement values")

    if (df[required] < 0).any().any():
        raise ValueError("Negative engagement values")

    expected = {"TikTok", "Instagram", "YouTube"}

    if set(df["platform"]) != expected:
        raise ValueError("Unexpected platform categories")

    return df


def compare_platforms(df, values, platform):
    group = values[df["platform"] == platform]
    youtube = values[df["platform"] == "YouTube"]

    if len(group) < 2 or len(youtube) < 2:
        raise ValueError("Insufficient sample size")

    result = ttest_ind(
        group,
        youtube,
        equal_var=False,
        alternative="greater",
    )

    difference = float(group.mean() - youtube.mean())
    p_value = float(result.pvalue)

    if not np.isfinite(p_value):
        raise ValueError("Invalid Welch test result")

    adjusted_p = min(p_value * 2, 1.0)

    return difference, adjusted_p


def analyze(df):
    metrics = {
        "likes+comments": (
            df["likes"] + df["comments"]
        ) / df["views"],
        "likes only": df["likes"] / df["views"],
        "comments only": df["comments"] / df["views"],
    }

    rows = []

    for metric, er in metrics.items():
        for offset in OFFSETS:
            log_er = np.log(er + offset)

            tt_diff, tt_p = compare_platforms(
                df, log_er, "TikTok"
            )

            ig_diff, ig_p = compare_platforms(
                df, log_er, "Instagram"
            )

            rows.append({
                "metric": metric,
                "offset": offset,
                "tiktok_diff": tt_diff,
                "tiktok_adjusted_p": tt_p,
                "instagram_diff": ig_diff,
                "instagram_adjusted_p": ig_p,
                "h1_supported": (
                    tt_diff > 0
                    and ig_diff > 0
                    and tt_p < ALPHA
                    and ig_p < ALPHA
                ),
            })

    return pd.DataFrame(rows)


def main():
    df = load_data()
    results = analyze(df)

    OUTPUT.parent.mkdir(
        parents=True, exist_ok=True
    )

    results.to_csv(OUTPUT, index=False)

    print("=== ER Sensitivity Analysis ===")
    print(df.groupby("platform").size())
    print(f"\nTotal publications: {len(df)}")
    print(f"Total scenarios: {len(results)}")

    print("\nResults:")
    print(results.to_string(index=False))

    print(
        "\nH1 supported:",
        int(results["h1_supported"].sum()),
        "of",
        len(results),
        "scenarios",
    )

    print(f"\nSaved: {OUTPUT}")


if __name__ == "__main__":
    main()
