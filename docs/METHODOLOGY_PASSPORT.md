# Current three-platform protocol

See [README](../README.md) and [provenance](../data/real/DATA_PROVENANCE.md) for current methods and results. Schema adds optional duration_sec and note; YouTube topic is blank. The following historical documentation is retained for audit only and does not describe the current sample.

---

# Methodology Passport Card

## 1. Project Information

- Project: Algorithmic Amplification of Gender and Relationship Discourses
- Authors: Yertis Ydyrys and Tazhimuratov Shokhriyor
- Year: 2026
- Repository: yertisydyrys-jpg/hypergamy-engagement

## 2. Data

The real RQ2 dataset contains 104 public short videos collected from hashtag-export sources:
80 TikTok posts and 24 Instagram posts, captured on 2026-12-15. YouTube was not collected.
The source is scraper/exporter data with manual topic review, not official API or random sampling.

The post hoc primary complete-case rule requires views of at least 100 and non-missing
views, likes, and comments. It retains 78 TikTok and 21 Instagram posts.

The outcome is:

```text
ER_view = (likes + comments) / views
log_er_view = log(ER_view + 1e-5)
```

## 3. Statistical Analysis

- Primary test: Welch one-way ANOVA on `log_er_view`. With two platforms this equals Welch's
  t-test and is the primary parametric location test.
- Effect size: eta-squared from between/total sums of squares.
- Robustness: Mann-Whitney U, percentile bootstrap CI of the mean difference, and
  Brown-Forsythe testing of spread.
- Bootstrap: 10,000 resamples, seed 42, percentile 95% interval.
- Sensitivity: no view threshold, age at least seven days, and exclusion of posts marked
  `Needs Content Review`.
- Kruskal-Wallis: applied automatically to all available configured platforms.
- Epsilon-squared: `H(n + 1)/(n^2 - 1)`.
- Dunn post-hoc: average-rank z-tests with ties correction and Bonferroni adjustment
  for `k >= 3`. For `k = 2`, one Mann-Whitney result is the pairwise comparison.

## 4. Amendments

The real-data run gives:

- Welch `F(1, 96.9) = 0.0196`
- Welch `p = 0.8890`
- Eta-squared `0.0001`
- Mann-Whitney `p = 0.1541`
- Mean difference (TikTok - Instagram): `-0.0186`
- Bootstrap 95% CI: `[-0.2777, 0.2377]`


## 5. Hypotheses and Interpretation

The null hypothesis is that mean log engagement is the same across compared platform groups.
The alternative is that at least one platform mean differs.

The original directional hypothesis that short-form platforms exceed YouTube long-form engagement
cannot be tested on the real dataset because YouTube is absent. The two-platform result is not evidence
that the platforms are globally equal and should not be generalized beyond the hashtag-selected sample.

## 6. Limitations and Guardrails

- The sample is selected from hashtag search exports and is not random.
- Groups are unbalanced: 78 TikTok versus 21 Instagram posts in the primary sample.
- Data are a snapshot from one collection day.
- Young posts may not have matured.
- Engagement counts may be rounded for large values.
- The 95% completeness guardrail uses views, likes, and comments.
- The qualitative/NLP RQ1 component is not implemented and is outside the real-data quantitative result.
