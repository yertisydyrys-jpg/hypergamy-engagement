# Current three-platform protocol

See [README](../README.md) and [provenance](../data/real/DATA_PROVENANCE.md) for current methods and results. Schema adds optional duration_sec and note; YouTube topic is blank. The following historical documentation is retained for audit only and does not describe the current sample.

---

# Engagement and exposure

The unit of analysis is a public video at one observation time. Platform is a
grouping variable. The exports contain engagement counters, not assignment to a
feed, impressions by rank, or individual viewing histories.

For each complete post with positive views, compute
`ER_view = (likes + comments) / views` and `ln(ER_view + 1e-5)`.
Shares are excluded. Each retained post receives equal weight regardless of reach.
A difference in mean log rates is distinct from a difference in median raw rates.

`posts.csv` → complete cases and minimum views → log rates → Welch and
robustness checks → summaries, log and post-level figure.
The sample flow records missing data before applying the view threshold.

RQ2 measures an association within the selected posts. RQ1 would require
independent narrative annotations, an agreement check and held-out evaluation.
No text classifier is trained here.
