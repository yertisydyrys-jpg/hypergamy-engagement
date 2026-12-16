# Algorithmic Amplification of Gender Discourses: Hypergamy Engagement Benchmark

**Authors:** Yertis Ydyrys and Tazhimuratov Shokhriyor
**Repository:** `hypergamy-engagement`
**License:** MIT

## Real engagement data

`data/real/posts.csv` contains 104 public short videos collected for the hashtag `#hypergamy`
and captured on 2026-12-15: 80 TikTok posts and 24 Instagram posts. The primary complete-case
analysis keeps 78 TikTok and 21 Instagram posts with at least 100 views. YouTube is not present
in the collected dataset.

The primary outcome is `log((likes + comments) / views + 1e-5)`. The primary test is Welch's
one-way ANOVA, equivalent to Welch's t-test for two platforms. The robustness block reports
Mann-Whitney U, a percentile bootstrap confidence interval, Brown-Forsythe testing,
Kruskal-Wallis, and Dunn-Bonferroni pairwise comparisons when at least three platforms are present.

Primary real-data results:

| Platform | n | Median ER | Mean log(ER) | SD log(ER) |
| :--- | ---: | ---: | ---: | ---: |
| TikTok | 78 | 9.03% | -2.7236 | 1.0361 |
| Instagram | 21 | 6.79% | -2.7051 | 0.2833 |

- Welch `F(1, 96.9) = 0.0196`, `p = 0.8890`, `eta^2 = 0.0001`.
- Mann-Whitney `p = 0.1541`; rank-biserial `r = 0.204`.
- Mean difference (TikTok - Instagram): `-0.0186` log points, bootstrap 95% CI `[-0.2777, 0.2377]`.
- Kruskal-Wallis and the current two-platform Dunn block are supplementary; Dunn comparisons are
  not produced for `k = 2`.
- All sensitivity Welch p-values remain between 0.4406 and 0.8890.

These data cannot test the original short-form-versus-YouTube hypothesis because YouTube was not
collected. The hashtag-based scraper exports and manual topic selection are non-random, the groups
are unbalanced (78 versus 21), and the snapshot captures one day; the results must not be generalized
as representative of all hypergamy content or platform-level engagement.

## Synthetic benchmark

The latency benchmark remains synthetic and is generated with a fixed seed. It measures the
Baseline and Proposed collection pipelines and does not represent real platform infrastructure.
All benchmark outputs are reproducible through the scripts below.

## Repository structure

```text
hypergamy-engagement/
├── data/
│   ├── raw/                         # synthetic benchmark logs
│   ├── processed/                   # benchmark and real-data summaries
│   └── real/
│       ├── posts.csv                # 104 real public posts
│       └── DATA_PROVENANCE.md
├── docs/
│   ├── domain_model.md
│   └── METHODOLOGY_PASSPORT.md
├── reports/figures/
├── src/
│   ├── main.py                      # real engagement statistical analysis
│   ├── prepare_real_data.py
│   ├── process_data.py
│   └── visualize.py
├── tests/test_pipeline.py
├── configs/config.yaml
├── Dockerfile
└── requirements.txt
```

## Reproduce

```bash
pip install -r requirements.txt
pytest -q
python src/main.py
python src/process_data.py
python src/visualize.py
```

Docker:

```bash
docker build -t hypergamy-benchmark .
docker run --rm hypergamy-benchmark
```

## Statistical methods

- Welch ANOVA on `log(ER_view + 1e-5)` for the primary comparison.
- Bootstrap 95% CI of the mean log-engagement difference, 10,000 resamples, seed 42.
- Mann-Whitney U and Brown-Forsythe tests as robustness checks.
- Kruskal-Wallis for k platforms, with epsilon-squared
  `H(n + 1)/(n^2 - 1)`.
- Dunn pairwise comparisons with average ranks, tie correction, and Bonferroni adjustment
  for `k >= 3`. For `k = 2`, Mann-Whitney is the pairwise nonparametric result.

## Research questions

- **RQ1:** What dominant narrative triggers and sentiment patterns characterize viral hypergamy content?
- **RQ2:** How does engagement differ across available platform feeds for real hypergamy content?

## License

Distributed under the MIT License. See `LICENSE`.
