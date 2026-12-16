# Data provenance - `posts.csv`

**Status: REAL (collected).** The file contains 104 public short videos collected through
TikTok and Instagram hashtag collection exports and manual topic review: 80 TikTok posts and
24 Instagram posts. Metrics were captured on 2026-12-15.

## Collection

- Sources: hashtag-export data from TikTok and Instagram collection/scraper exports.
- Selection: posts associated with `#hypergamy` or related hashtag searches and topic-checked
  for relevance. Thirteen posts are marked `Needs Content Review`.
- Public posts only. No caption or creator columns are exported. Retained post URLs may include public usernames.
- Every row is a snapshot for one collection date. Engagement counts may change over time.

## Schema

`post_id`, `platform`, `url`, `published_date`, `collected_at`, `age_days`, `views`, `likes`,
`comments`, `shares`, `hashtags`, `topic`, and `search_query`.

`ER_view = (likes + comments) / views`

`log_er_view = log(ER_view + 1e-5)`

## Limitations

1. YouTube was not collected. The real-data comparison is TikTok versus Instagram only.
2. The hashtag-based export is a non-random sample of surfaced posts.
3. The primary complete-case sample is unbalanced: 78 TikTok and 21 Instagram posts.
4. Metrics are one-day snapshots; young posts may not have reached mature engagement.
5. Large social-platform counts can be rounded.
6. Three Instagram posts lack required metrics (likes or views) and are excluded. Completeness is 97.1%, above the 95% guardrail.
