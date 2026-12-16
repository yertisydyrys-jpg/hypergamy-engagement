#!/bin/sh
set -eu

cd "$(dirname "$0")"

echo "=== Real-world engagement analysis ==="
python src/main.py
python src/process_data.py
python src/visualize.py

echo "=== ER sensitivity analysis ==="
python src/er_sensitivity.py

echo "=== Mock API benchmark analysis ==="
python src/benchmark_analysis.py

echo "=== Benchmark visualization ==="
python src/benchmark_visualize.py

echo "=== Pipeline completed successfully ==="