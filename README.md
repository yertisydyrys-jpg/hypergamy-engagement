# Algorithmic Amplification of Gender Discourses: Hypergamy Engagement Benchmark

Authors: Yertis Ydyrys and Tazhimuratov Shokhriyor.

## Research questions
RQ2: Does engagement with hypergamy-related content differ across social media platforms? H0: equal mean log ER. H1: both TikTok and Instagram exceed YouTube long-form. RQ1 and RoBERTa remain future work.

## Data and methods
[Provenance](data/real/DATA_PROVENANCE.md). 154 real posts; primary 146. ER=(likes+comments)/views; log ER=ln(ER+1e-5). Complete cases, views >=100; Welch ANOVA, Kruskal–Wallis, Brown–Forsythe, Dunn-Bonferroni, directional Welch tests (Bonferroni across two), percentile bootstrap 10,000, seed 42, alpha .05. Eta-squared is descriptive between/total SS; rank epsilon-squared is H/(N-1). Pairwise Hedges g uses pooled SD; rank-biserial from U. Bootstrap intervals are marginal; directional simultaneous lower bounds use Bonferroni. H1 supported in all four scenarios, not causal evidence.

## Reproduce
Install `pip install -r requirements.txt pytest`, then `sh run.sh`; tests: `pytest -q`. Docker: `docker build -t hypergamy-benchmark . && docker run --rm hypergamy-benchmark`.

## Results

### Summary
| platform | n | median_views | median_er_pct | mean_log_er | sd_log_er | median_log_er | scenario |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TikTok | 78 | 203300 | 9.033925 | -2.7236139 | 1.0361091 | -2.4040762 | primary |
| Instagram | 21 | 190891 | 6.7876565 | -2.7050555 | 0.2833426 | -2.6899171 | primary |
| YouTube | 47 | 12651 | 3.3621868 | -3.4308344 | 0.56756027 | -3.3922812 | primary |

### Sensitivity
| scenario | n_tiktok | n_instagram | n_youtube | welch_F | df1 | df2 | welch_p | eta_squared | kruskal_h | kruskal_p | epsilon_squared | bf_F | bf_p | h1_supported |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| primary | 78 | 21 | 47 | 26.265262 | 2 | 88.157236 | 1.1274914e-09 | 0.13995265 | 32.641317 | 8.1663503e-08 | 0.22511253 | 8.5445858 | 0.00031235377 | True |
| all_complete | 80 | 21 | 49 | 26.740717 | 2 | 92.880497 | 6.7279652e-10 | 0.07212495 | 32.845894 | 7.3723299e-08 | 0.22044224 | 5.9406543 | 0.0033034876 | True |
| age_7 | 64 | 19 | 46 | 24.103194 | 2 | 77.956954 | 7.0867211e-09 | 0.12821721 | 27.645604 | 9.9273508e-07 | 0.21598128 | 7.313664 | 0.00098844308 | True |
| exclude_review | 68 | 19 | 47 | 23.272356 | 2 | 81.238697 | 1.022601e-08 | 0.13068122 | 29.64576 | 3.6517838e-07 | 0.22290045 | 8.3393554 | 0.00038989522 | True |

### Dunn
| scenario | platform_a | platform_b | z_statistic | raw_p_value | bonferroni_p_value | significant | rank_biserial |
| --- | --- | --- | --- | --- | --- | --- | --- |
| primary | TikTok | Instagram | 0.46435234 | 0.64239533 | 1 | False | 0.2039072 |
| primary | TikTok | YouTube | 5.5936938 | 2.2228881e-08 | 6.6686644e-08 | True | 0.53682488 |
| primary | Instagram | YouTube | 3.5002296 | 0.0004648575 | 0.0013945725 | True | 0.76089159 |

### H1
| scenario | platform_a | platform_b | t | df | mean_diff | hedges_g | bootstrap_low | bootstrap_high | simultaneous_lower | p | adjusted_p | supported |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| primary | TikTok | YouTube | 4.9254288 | 122.09961 | 0.70722057 | 0.78956953 | 0.42393955 | 0.98204083 | 0.42298089 | 1.3359266e-06 | 2.6718531e-06 | True |
| primary | Instagram | YouTube | 7.0240157 | 65.066756 | 0.72577892 | 1.4383429 | 0.51982713 | 0.92634173 | 0.51942226 | 7.829548e-10 | 1.5659096e-09 | True |

### Bootstrap
| scenario | platform | metric | low | high |
| --- | --- | --- | --- | --- |
| primary | TikTok | mean_log_er | -2.9572514 | -2.5024845 |
| primary | TikTok | median_er_pct | 6.7020785 | 11.06106 |
| primary | Instagram | mean_log_er | -2.826629 | -2.5894874 |
| primary | Instagram | median_er_pct | 6.043956 | 7.9582032 |
| primary | YouTube | mean_log_er | -3.5892572 | -3.2709852 |
| primary | YouTube | median_er_pct | 2.8161237 | 3.746802 |

## Figures

![fig1_er_distribution](reports/figures/fig1_er_distribution.png) ([PDF](reports/figures/fig1_er_distribution.pdf))

![fig2_bootstrap_ci](reports/figures/fig2_bootstrap_ci.png) ([PDF](reports/figures/fig2_bootstrap_ci.pdf))

![fig3_real_engagement](reports/figures/fig3_real_engagement.png) ([PDF](reports/figures/fig3_real_engagement.pdf))

![fig4_sensitivity](reports/figures/fig4_sensitivity.png) ([PDF](reports/figures/fig4_sensitivity.pdf))

## Limitations
Nonrandom samples, platform/format confounding, different collection dates and view definitions, missing topic labels on YouTube, age and rounded counts, potential dependence between posts. No causal claims. Exclusion of Needs Content Review cannot assess missing YouTube topic labels.

## Evidence
[Log](results/log.txt), [sample flow](data/processed/real_sample_flow.csv), [legacy replication](data/processed/real_legacy.csv).

- [real_bootstrap_ci.csv](data/processed/real_bootstrap_ci.csv)
- [real_dunn_bonferroni.csv](data/processed/real_dunn_bonferroni.csv)
- [real_engagement_summary.csv](data/processed/real_engagement_summary.csv)
- [real_h1_comparisons.csv](data/processed/real_h1_comparisons.csv)
- [real_legacy.csv](data/processed/real_legacy.csv)
- [real_sample_flow.csv](data/processed/real_sample_flow.csv)
- [real_sensitivity.csv](data/processed/real_sensitivity.csv)
