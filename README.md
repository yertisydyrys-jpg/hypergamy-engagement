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

## Optional YouTube collection (outside the analysis)

Read the [prospective protocol](data/real/DATA_PROVENANCE.md). Enable YouTube Data
API v3 and use a restricted API key. Never paste a credential into a command,
file, chat or commit. Choose one collection route per snapshot.

### GitHub Actions with a private local review

In repository Settings → Secrets and variables → Actions, set the repository
secret `YOUTUBE_API_KEY`. Only the collection step in the manually dispatched
workflow receives it. Regular CI tests run offline with no API credentials.
Use a GitHub CLI session with permission to run Actions and read artifacts.
Start the workflow from the repository root on the computer used for review.

```sh
python -m pip install -r requirements-actions.txt
python src/youtube_actions.py collect
```

Keep the terminal open. The client creates a one-time key pair in memory.
GitHub receives the public part, encrypts the records with a libsodium sealed
box and uploads only ciphertext for one day. The client downloads the result,
decrypts it locally and writes the ignored CSV files. Closing the client loses
the decryption key and requires a fresh run. If automatic download fails, keep
the client open. Within 15 minutes download the `youtube-encrypted` ZIP from
the displayed run and place it in the repository root under the exact name
printed by the client (`youtube-<run_id>.zip`). The client reads it without
extracting files to disk. Do not rerun the job from the Actions website. No commit is created. For additional candidates after review
use `python src/youtube_actions.py refill`. This sends only the retained counts
and ordered fingerprints of previous video IDs for rank and duplicate checks.

### Local API access

Configure `YOUTUBE_API_KEY` in the local process environment. Install the optional
packages only in the environment used to collect videos.

```sh
python -m pip install -r requirements-collect.txt
python check_youtube_api.py
python src/collect_youtube_api.py collect
```

The standalone check uses `videos.list` and writes no files. Collection uses
`search.list` and `videos.list` and prints a summary. Both read the key from
the process environment and send it in the Google API header over HTTPS.
If the variable is missing, they stop before contacting Google. The optional
PySocks dependency enables proxy support for httplib2. Where a custom CA is
required, set `SSL_CERT_FILE` to the trusted CA bundle and keep TLS verification
enabled.

### Review and export (both routes)

1. Inspect the ignored `youtube_review_LOCAL.csv` at the project root. Keep
   UTF-8 CSV with its original header. Do not edit IDs, URLs or titles. Open each
   link, delete off-topic rows and set `topic` to exactly one of the following.
   The collector leaves it blank, with no automatic guess.
   - `Female Perspectives on Hypergamy`
   - `Male Perspectives on Hypergamy`
   - `Neutral/Analytical`
2. Run `python src/collect_youtube_api.py report`. This is offline. Removed rows
   count as off-topic. After labelling all retained rows use the refill command
   for the chosen route (`python src/collect_youtube_api.py refill` for local API
   access). Review the new blank
   rows and repeat as needed. The search stops on a changed prefix. If there
   are too few eligible videos, report the actual shortfall.
3. Only after the reviewer confirms the selection, run
   `python src/collect_youtube_api.py finalize --confirm-review`. The script
   refuses blank or unknown labels and never updates `posts.csv`. Inspect
   `data/real/youtube_posts.csv` before any separate decision to merge.

The candidate and skipped-position logs (`data/real/youtube_candidates.csv`
and `data/real/youtube_skipped.csv`) and the separate final export are ignored
by Git. Back up your local review before editing. Do not rerun `collect` over
existing files. No review sheet or API credentials enter the Docker image.

## License

[MIT](LICENSE)
