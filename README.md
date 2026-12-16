# Algorithmic Amplification of Gender Discourses: Hypergamy Engagement Benchmark

**Authors:** Yertis Ydyrys and Tazhimuratov Shokhriyor
**Repository:** `hypergamy-engagement`
**License:** MIT

## Research question and data

RQ2 asks whether mean log engagement differs between platforms for posts about
hypergamy. The unit is a public video. TikTok and Instagram hashtag collector
exports for `#hypergamy` underwent manual topic review. The snapshot on 2026-12-15
contains 80 TikTok and 24 Instagram posts. We treat Instagram videos as Reels.
Some posts still need review. [Source and schema](data/real/DATA_PROVENANCE.md).

The outcome is `ln((likes + comments) / views + 1e-5)`. We exclude three Instagram
posts with missing metrics and two TikTok posts below the post hoc minimum of
100 views. All retained posts have equal weight. No text classifier was trained
(RQ1). **H1, higher engagement on short formats than long-form YouTube, remains
untested** because the snapshot contains no YouTube observations.

## Reproduce from the repository root

Use Python 3.11.9. Activate a fresh virtual environment, then run the last line
again whenever you want to regenerate the log, tables and figure.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt pytest
pytest -q
sh run.sh
```

On Windows, use Git Bash with `source .venv/Scripts/activate`. Docker runs the
same analysis without local Python. The first command prints results. The second
also writes outputs to the host (POSIX shell).

```sh
docker build -t hypergamy-benchmark . && docker run --rm hypergamy-benchmark
docker run --rm -v "$PWD/data/processed:/app/data/processed" -v "$PWD/results:/app/results" -v "$PWD/reports/figures:/app/reports/figures" hypergamy-benchmark
```

No API credentials or private spreadsheets are needed. Check reproducibility
with `git diff --exit-code -- data/processed results/log.txt`.

## Results

| Platform | n | Median ER | Mean log(ER) | SD log(ER) |
| :--- | ---: | ---: | ---: | ---: |
| TikTok | 78 | 9.03% | -2.7236 | 1.0361 |
| Instagram | 21 | 6.79% | -2.7051 | 0.2833 |

- Welch `F(1, 96.9) = 0.0196`, `p = 0.8890`, `eta^2 = 0.0001`.
- Mann-Whitney `p = 0.1541`; rank-biserial `r = 0.204`.
- Mean difference (TikTok - Instagram): `-0.0186` log points, bootstrap 95% CI `[-0.2777, 0.2377]`.
- Kruskal–Wallis H = 2.0432, p = 0.1529. No Dunn comparisons with two groups.
- Brown–Forsythe p = 0.0019. Log rates vary more in the TikTok sample.

![Each dot is an observed post and each diamond a platform mean](reports/figures/fig3_real_engagement.png)

Welch's test does not reject equal means. The interval spans differences in both
directions. These data do not establish equivalence. The rank tests compare
distributions and should not be interpreted as simple median tests under unequal spread.

### Sensitivity to inclusion rules

| Rule | TikTok / Instagram | Welch p |
| --- | ---: | ---: |
| primary (complete cases, views >= 100) | 78 / 21 | 0.8890 |
| all complete cases (no view threshold) | 80 / 21 | 0.4406 |
| views >= 100 and age >= 7 days | 64 / 19 | 0.4436 |
| views >= 100, drop 'Needs Content Review' | 68 / 19 | 0.8246 |

## Evidence map

| Paper component | Reproducible source |
| --- | --- |
| Data and exclusions | [Sample flow](data/processed/real_sample_flow.csv), [selection rules](configs/config.yaml) |
| Descriptive statistics | [Platform summary](data/processed/real_engagement_summary.csv) |
| Hypothesis tests and percentile bootstrap (10,000 resamples, seed 42) | [Analysis](src/main.py), [log](results/log.txt) |
| Sensitivity | [Scenario estimates and intervals](data/processed/real_sensitivity.csv) |
| Engagement figure | [Plot code](src/visualize.py), [PDF](reports/figures/fig3_real_engagement.pdf) |

## Limits and privacy

Hashtag search selects a non-random subset. Sample sizes differ, counts can be
rounded, and posts have different ages at the single snapshot. Repeated creators
may violate independence. Neither exposure nor ranking was observed, so platform
differences cannot identify causal amplification by a recommendation system.

The file retains public post URLs, which can contain usernames. Do not treat
it as anonymous. Keep source spreadsheets and review files private. No captions,
comment text or creator columns are exported.

## License

[MIT](LICENSE)
