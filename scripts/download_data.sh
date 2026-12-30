#!/bin/sh
# Madison BCycle history from CityBikes (ODbL). Skips files already present. Run from the project root.
# Bike-share data by CityBikes contributors and available from https://data.citybik.es
mkdir -p data/raw
{ echo 202411; echo 202412; for y in 2025 2026; do for m in 01 02 03 04 05 06 07 08 09 10 11 12; do echo $y$m; done; done; } | grep -v 202612 |
xargs -P 5 -I{} sh -c 'f=data/raw/{}-madison-stats.parquet; [ -s "$f" ] && exit 0; y=$(echo {} | cut -c1-4); curl -sSf -m 60 -o "$f.part" "https://data.citybik.es/dumps/by-network/$y/{}-madison-stats.parquet" && mv "$f.part" "$f"'
