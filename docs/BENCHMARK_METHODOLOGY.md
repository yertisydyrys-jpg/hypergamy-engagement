\# Controlled Mock API Benchmark



\## 1. Objective



This experiment evaluates the performance of three HTTP data collection strategies under a controlled and reproducible workload. It replaces the previous synthetic benchmark, in which method-specific performance parameters were predefined.



The benchmark is independent of the observational hypergamy engagement study.



\## 2. Experimental Environment



\- Operating system: Windows

\- Python: 3.11.9

\- HTTP client: requests 2.34.2

\- Asynchronous HTTP client: aiohttp 3.14.5

\- Random seed: 42

\- Request timeout: 10 seconds

\- Server: local Python ThreadingHTTPServer

\- Network: localhost



\## 3. Experimental Design



Three collection strategies were evaluated:



\- Sequential HTTP requests.

\- Concurrent requests using ThreadPoolExecutor.

\- Asynchronous requests using asyncio and aiohttp.



Concurrency levels were 4, 8, and 16 for both concurrent strategies. The sequential baseline used one worker.



Batch sizes were 100, 300, and 500 requests. Each configuration included three warm-up runs and ten evaluation runs.



The experiment produced:



\- 273 total runs.

\- 63 warm-up runs.

\- 210 evaluation runs.

\- 81,900 total HTTP requests.

\- 63,000 evaluation requests.



Warm-up observations were excluded from statistical analysis.



\## 4. Workload Control



The mock server assigns deterministic response delays between 30 and 120 milliseconds using a fixed random seed and request identifiers.



A nominal 2% probability of HTTP 503 responses is included in the workload.



All methods receive identical request identifiers and server response profiles within each matched repetition. Execution order is randomized to reduce systematic ordering effects.



Execution times are measured using time.perf\_counter() rather than generated from predefined method-specific performance distributions.



\## 5. Evaluation Metrics



The following metrics are reported:



\- Median batch completion time.

\- Request throughput in requests per second.

\- Median individual request latency.

\- 95th and 99th percentile request latency.

\- HTTP error counts and error rates.

\- Descriptive 95% Wilson intervals for error proportions.

\- Paired percentage reduction in batch completion time.

\- Paired speedup.



Throughput includes all attempted requests. Individual request latency excludes client-side waiting before a request begins execution, whereas batch completion time includes the complete workload.



\## 6. Statistical Analysis



Comparisons are paired by batch size and repetition.



Uncertainty is estimated using 10,000 bootstrap resamples with random seed 42.



Two-sided exact sign tests are used to compare asynchronous execution against the sequential and matched-concurrency thread-pool baselines.



Bonferroni correction is applied across all 18 comparisons at a significance level of 0.05.



Bootstrap confidence intervals are pointwise and are not adjusted for multiple comparisons.



\## 7. Results



Asynchronous execution reduced median paired batch completion time by approximately 75.0–93.7% compared with sequential execution.



All nine comparisons against the sequential baseline remained statistically significant after Bonferroni correction.



Compared with the thread-pool baseline, median paired reductions ranged from approximately 1.2% to 3.6%. Only four of nine comparisons remained statistically significant after correction.



For a batch of 500 requests with 16 concurrent workers:



| Metric | Sequential | Thread Pool | Async I/O |

|---|---:|---:|---:|

| Median batch time (s) | 39.804 | 2.567 | 2.532 |

| Median throughput (requests/s) | 12.561 | 194.753 | 197.490 |

| Median request latency (ms) | 79.335 | 79.673 | 77.404 |

| P95 latency (ms) | 119.589 | 120.134 | 117.902 |

| P99 latency (ms) | 123.434 | 124.152 | 121.786 |

| Error rate | 1.7% | 1.7% | 1.7% |



The results indicate that concurrency provides the dominant performance improvement. The additional advantage of asynchronous execution over thread-based concurrency is comparatively small and configuration-dependent.



\## 8. Reproducibility



Install dependencies:



```bash

pip install -r requirements.txt pytest

```



Run automated tests:



```bash

python -m pytest -q

```



Reproduce statistical results from archived measurements:



```bash

python src/benchmark\_analysis.py

python src/benchmark\_visualize.py

```



Reproduce the complete research analysis using Docker:



```bash

docker build -t hypergamy-benchmark .

docker run --rm hypergamy-benchmark

```



To repeat the measurement experiment, start the mock server in a separate terminal:



```bash

python src/mock\_api\_server.py

```



Then execute:



```bash

python src/benchmark.py --sizes 100 300 500 --workers 4 8 16 --repeats 10 --warmup 3 --output benchmark\_repeat.jsonl

```



New measurements may differ depending on hardware, operating system, and system load.



\## 9. Threats to Validity



The experiment uses a local mock API rather than production social media APIs. Response delays and error profiles are simulated, although execution times are measured directly.



The benchmark does not reproduce external network variability, platform-specific rate limits, authentication overhead, or production server behavior.



Different HTTP client libraries may contribute to observed differences between thread-based and asynchronous execution.



Only one experimental machine and ten evaluation repetitions per configuration were used.



Error responses are deterministically assigned and shared across methods. Consequently, equal error rates reflect workload control rather than evidence of equal production reliability.



The results characterize performance under the specified experimental conditions and should not be generalized directly to production social media APIs.



\## 10. Data Availability



Raw measurements and experimental metadata are stored in data/benchmark/raw/.



Processed statistical results are stored in data/benchmark/processed/.



Benchmark figures are stored in reports/figures/.



Implementation and analysis scripts are available in src/.



No API credentials or personal user information are required to reproduce this benchmark.
