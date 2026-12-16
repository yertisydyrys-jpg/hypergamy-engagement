# Current three-platform protocol

See [README](../README.md) and [provenance](../data/real/DATA_PROVENANCE.md) for current methods and results. Schema adds optional duration_sec and note; YouTube topic is blank. The following historical documentation is retained for audit only and does not describe the current sample.

---

# Guide: Preparing Real Engagement Data

The analysis input is `data/real/posts.csv`. A replacement or additional dataset must preserve
the following required fields:

| Column | Required | Meaning |
|---|---:|---|
| `post_id` | yes | Unique stable post identifier |
| `collected_at` | yes | Snapshot date |
| `url` | yes | Public post link |
| `platform` | yes | Platform label, for example `TikTok` or `Instagram` |
| `likes` | yes | Likes captured at collection time |
| `comments` | yes | Comments captured at collection time |
| `views` | yes | Views captured at collection time; must be positive |
| `age_days` | yes | Post age at collection |
| `topic` | yes | Topic or manual review label |

The current real dataset was collected from hashtag-based TikTok and Instagram exporter/scraper
exports with manual topic review. It does not contain YouTube records.

The derived outcome is:

```text
ER_view = (likes + comments) / views
log(ER_view + 1e-5)
```

Platform names should match `configs/config.yaml`. For two platforms the pipeline reports Welch
treatment, Mann-Whitney, bootstrap difference, and spread tests. For three or more platforms it
reports Kruskal-Wallis and Dunn-Bonferroni pairwise comparisons instead of a pairwise bootstrap.

The pipeline rejects datasets below 95% required-field completeness. Retain the exact source,
export date, query terms, inclusion rules, limitations, and collection limitations in
`data/real/DATA_PROVENANCE.md`.
