#!/bin/sh
# Made-up list sizes and rates, for illustration only.
set -e
cd "$(dirname "$0")/.."
python3 enrich_budget.py --records 12000 --match-rate 0.7 --mobile-share 0.2
python3 enrich_budget.py --records 3000 --match-rate 0.6 --billing monthly --free-credits-left 1000
