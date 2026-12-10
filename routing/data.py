import csv
import re
from functools import lru_cache

import numpy as np
from django.conf import settings
from scipy.spatial import cKDTree

EARTH_MILES = 3958.8


def city_key(city, state):
    city = city.upper().replace(".", "")
    city = re.sub(r"\bSAINT\b", "ST", city)
    city = re.sub(r"\bFORT\b", "FT", city)
    return re.sub(r"[^A-Z]", "", city), state.strip().upper()


def to_xyz(latlon):
    """Lat/lon to points on a unit sphere, so a KD-tree measures true distance."""
    lat, lon = np.radians(np.asarray(latlon, dtype=float)).T
    return np.column_stack(
        (np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)))


def chord(miles):
    return 2 * np.sin(miles / (2 * EARTH_MILES))


@lru_cache(maxsize=1)
def cities():
    result = {}
    with open(settings.BASE_DIR / "data/us_cities.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            result.setdefault(city_key(r["CITY"], r["STATE_CODE"]),
                              (float(r["LATITUDE"]), float(r["LONGITUDE"])))
    return result


@lru_cache(maxsize=1)
def city_tree():
    return cKDTree(to_xyz(list(cities().values())))


@lru_cache(maxsize=1)
def stations():
    """Geocoded once per process. Duplicate station IDs keep the lowest price."""
    best = {}
    path = settings.BASE_DIR / "data/fuel-prices-for-be-assessment.csv"
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            position = cities().get(city_key(r["City"], r["State"]))
            if not position:  # Canadian or unmatched city
                continue
            sid, price = r["OPIS Truckstop ID"], float(r["Retail Price"])
            if sid not in best or price < best[sid]["price"]:
                best[sid] = {
                    "name": r["Truckstop Name"].strip(),
                    "address": r["Address"].strip(),
                    "city": r["City"].strip(), "state": r["State"],
                    "price": price, "lat": position[0], "lon": position[1],
                }
    items = list(best.values())
    return items, to_xyz([(s["lat"], s["lon"]) for s in items])