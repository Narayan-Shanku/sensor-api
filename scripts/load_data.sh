#!/usr/bin/env bash
set -euo pipefail
file="${1:-../data/readings.csv}"
tail -n +2 "$file" | while IFS=, read -r ts sensor temp vib; do
  curl -s -o /dev/null -X POST localhost:8000/reading \
    -H "Content-Type: application/json" \
    -d "{\"sensor_id\":\"$sensor\",\"temp_c\":$temp,\"vibration\":$vib}"
done
echo "Loaded $(( $(wc -l < "$file") - 1 )) readings"
