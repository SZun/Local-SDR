"""Derive the on-demand city index from GeoNames (CC BY 4.0)."""

import json
from pathlib import Path

from geonamescache import GeonamesCache

cities = sorted(
    (
        row["name"],
        row["countrycode"],
        round(row["latitude"], 4),
        round(row["longitude"], 4),
    )
    for row in GeonamesCache().get_cities().values()
)
Path("web/static/cities.json").write_text(
    json.dumps(cities, ensure_ascii=False, separators=(",", ":")) + "\n"
)
