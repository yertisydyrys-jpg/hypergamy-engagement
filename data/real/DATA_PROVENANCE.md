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

## YouTube protocol recorded before collection

Status: planned. No YouTube observations have been added to the analysis.

- Source: YouTube Data API v3. Search for `hypergamy`, then `гипергамия`,
  with `type=video`, `order=relevance`, 50 results per page, no date filter.
  Process the returned positions from top to bottom. Stop at 25 eligible
  posts per query or exhaustion. Never sort by engagement.
- Request snippet, contentDetails, statistics and status in batches. Include
  only public videos longer than 240 seconds. Exclude unavailable or unverified
  records and duplicates by video ID within and across queries. No view threshold
  applies during collection. Keep the query, one-based rank and reason for skips.
- The initial topic field is blank. A human reviews each video locally, removes
  off-topic rows, and assigns one of `Female Perspectives on Hypergamy`,
  `Male Perspectives on Hypergamy`, or `Neutral/Analytical`. Refill vacancies
  in search order only after review. Preserve prior observations, check the
  previously processed search prefix on refill and stop if ranks have changed.
  Later batches cannot displace a video already selected for another query.
- Snapshot dates and ages use UTC. Keep hidden likes and disabled comments
  blank with flags `likes_hidden` and `comments_off`. These flags denote omitted
  API fields, whose cause cannot be independently verified. Shares stay blank.
  Hashtags are extracted in memory. Only the ignored local review sheet retains
  titles. Do not save descriptions, channels, captions or comment text.
- The review list, candidates and skip log are intermediate files. Only explicit
  confirmation allows writing a separate `youtube_posts.csv`. This does not
  alter `posts.csv`. Report actual counts, shortfalls, missing fields, excluded
  durations and off-topic exclusions. The later snapshot, ranked searches and
  human topic judgements limit comparisons with the earlier exports.

### Transport and review

The optional Actions route implements the same order and inclusion rules.
The runner encrypts candidates, exclusions and local review rows in memory.
Only the encrypted archive is uploaded. For refill the local client supplies
prior counts and ordered video ID fingerprints. The runner validates the
prefix before measuring any new candidates for that query. Previous counts
and review decisions remain on the reviewing machine.
