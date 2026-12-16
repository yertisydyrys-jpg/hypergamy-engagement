"""Document how observed posts enter the analysis, without exporting identifiers."""
from pathlib import Path

import pandas as pd

from main import calculate_metrics, load_config, select


def audit(raw, config):
    dp = config["data_processing"]
    exp = config["experiment"]
    rows = []
    for platform in dp["platforms"]:
        posts = raw[raw["platform"] == platform]
        complete = posts.dropna(subset=["views", "likes", "comments"])
        kept = calculate_metrics(select(posts, dp["min_views"]), dp["epsilon"])
        rows.append({
            "platform": platform,
            "collected_at": ", ".join(sorted(posts["collected_at"].unique())),
            "posts": len(posts),
            "incomplete": len(posts) - len(complete),
            "below_threshold_complete": int((complete.views < dp["min_views"]).sum()),
            "primary": len(kept),
            "pending_review": int((kept.topic == "Needs Content Review").sum()),
            "min_log_er": kept.log_er_view.min(),
            "max_log_er": kept.log_er_view.max(),
            "min_views": dp["min_views"],
            "epsilon": dp["epsilon"],
            "min_age_sensitivity": dp["min_age_days"],
            "alpha": exp["alpha"],
            "bootstrap_resamples": exp["n_bootstrap"],
            "seed": exp["random_seed"],
        })
    return pd.DataFrame(rows)


def main():
    config = load_config()
    raw = pd.read_csv(config["paths"]["real_data"])
    summary = audit(raw, config)
    path = Path(config["paths"]["summary_output"]).with_name("real_sample_flow.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(path, index=False, float_format="%.10g")
    print(f"Sample flow by platform saved to {path}")


if __name__ == "__main__":
    main()
