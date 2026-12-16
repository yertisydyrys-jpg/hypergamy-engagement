\# Engagement Rate Sensitivity Analysis



\## 1. Objective



This analysis addresses peer-review concerns regarding the robustness of the engagement rate definition and the logarithmic offset.



\## 2. Dataset



The analysis uses the primary observational sample of 146 publications:



| Platform | Raw sample | Analytical sample |

|---|---:|---:|

| TikTok | 80 | 78 |

| Instagram | 24 | 21 |

| YouTube | 50 | 47 |

| Total | 154 | 146 |



Publications must have complete views, likes, and comments, with at least 100 views.



\## 3. Engagement Metrics



Three alternative engagement metrics are evaluated:



\- Combined ER = (Likes + Comments) / Views

\- Likes-only ER = Likes / Views

\- Comments-only ER = Comments / Views



Each metric is transformed using the natural logarithm:



log\_ER = ln(ER + epsilon)



Four offsets are evaluated: 0.000001, 0.00001, 0.0001, and 0.001.



The offset prevents undefined logarithms when engagement is zero. The primary analysis uses 0.00001.



\## 4. Statistical Methodology



The experimental design includes 12 sensitivity scenarios and 24 directional comparisons.



For each scenario, two one-sided Welch independent-sample t-tests compare:



\- TikTok against YouTube.

\- Instagram against YouTube.



Bonferroni correction is applied to the two comparisons within each scenario.



The significance level is alpha = 0.05.



H1 is supported within a scenario when both mean differences are positive and both adjusted p-values are below 0.05.



The sensitivity scenarios reuse the same observations and are not independent hypothesis confirmations. No global correction across all 24 comparisons is applied.



\## 5. Results



| Metric | Scenarios supporting H1 |

|---|---:|

| Combined ER | 4/4 |

| Likes-only ER | 4/4 |

| Comments-only ER | 0/4 |

| Total | 8/12 |



At the primary offset of 0.00001:



| Metric | TikTok mean difference | Instagram mean difference |

|---|---:|---:|

| Combined ER | 0.707221 | 0.725779 |

| Likes-only ER | 1.010886 | 1.059035 |

| Comments-only ER | -1.630743 | -2.287343 |



For the combined metric, the adjusted p-values are 2.67e-6 and 1.57e-9, respectively.



\## 6. Interpretation



The primary directional result is robust across the four tested logarithmic offsets.



The result also persists when engagement is defined using likes alone. However, the comments-only metric produces negative mean differences relative to YouTube.



Therefore, the observed cross-platform engagement advantage depends on the interaction metric and should not be generalized to every form of user engagement.



The statistical significance of the reverse comments-only direction was not separately tested.



\## 7. Limitations



\- The study is observational and does not establish causality.

\- Platform-specific definitions of views may differ.

\- Shares and saves are not consistently available across platforms.

\- Creator-level dependence is not explicitly modeled.

\- The sample is not necessarily representative of all hypergamy-related content.

\- Sensitivity scenarios are correlated because they reuse the same publications.



\## 8. Reproducibility



Source dataset: `data/real/posts.csv`



Analysis script: `src/er\_sensitivity.py`



Output: `data/processed/real\_er\_sensitivity.csv`



Automated tests: `tests/test\_er\_sensitivity.py`



Run the analysis:



`python src/er\_sensitivity.py`



Run the dedicated tests:



`python -m pytest tests/test\_er\_sensitivity.py -v`



Validation completed locally with 8 dedicated tests and 36 total project tests passing.



The analysis is integrated into run.sh and has been successfully reproduced inside Docker with exit code 0.
