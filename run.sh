#!/bin/sh
set -eu
cd "$(dirname "$0")"
python src/main.py
python src/process_data.py
python src/visualize.py
