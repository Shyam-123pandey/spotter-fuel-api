import numpy as np
import requests
from django.conf import settings
from scipy.spatial import cKDTree

from . import data

METERS_PER_MILE = 1609.344
session = requests.Session()


class RouteError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def locate(text):
    """Accepts 'City, ST' or 'lat,lon' without calling any API."""
    parts = [p.strip() for p in text.split(",")]
    if len(parts) != 2:
        raise RouteError(f"Use 'City, ST' or 'lat,lon', got '{text}'")
    try:
        point = float(parts[0]), float(parts[1])
    except ValueError:
        point = data.cities().get(data.city_key(*parts))
        if not point:
            raise RouteError(f"Unknown US location: '{text}'")
        return point
    valid = -90 <= point[0] <= 90 and -180 <= point[1] <= 180
    if not valid or data.city_tree().query(data.to_xyz([point]))[0][0] > data.chord(50):
        raise RouteError(f"Coordinates are not in the USA: '{text}'")
    return point


def fetch_route(start, finish):
    """The only external API call."""
    url = (f"{settings.OSRM_URL}/{start[1]},{start[0]};{finish[1]},{finish[0]}")
    try:
        response = session.get(
            url, params={"overview": "full", "geometries": "geojson"},
            headers={"User-Agent": "spotter-fuel-api"}, timeout=15)
        body = response.json()
    except (requests.RequestException, ValueError):
        raise RouteError("Routing service unavailable", 502)
    if body.get("code") != "Ok":
        raise RouteError("No drivable route found", 422)
    route = body["routes"][0]
    latlon = np.array(route["geometry"]["coordinates"])[:, ::-1]
    return latlon, route["distance"] / METERS_PER_MILE


def stations_along(latlon, total_miles, corridor=10):
    # cumulative miles at each route vertex (haversine)
    lat, lon = np.radians(latlon).T
    a = (np.sin(np.diff(lat) / 2) ** 2
         + np.cos(lat[:-1]) * np.cos(lat[1:]) * np.sin(np.diff(lon) / 2) ** 2)
    miles = np.r_[0, np.cumsum(2 * data.EARTH_MILES * np.arcsin(np.sqrt(a)))]
    miles *= total_miles / max(miles[-1], 1e-9)

    # resample every ~1 mile so long straight segments have no holes
    marks = np.linspace(0, total_miles, int(total_miles) + 2)
    points = np.column_stack([np.interp(marks, miles, latlon[:, i]) for i in (0, 1)])

    items, xyz = data.stations()
    dist, idx = cKDTree(data.to_xyz(points)).query(
        xyz, distance_upper_bound=data.chord(corridor))
    found = [{**items[i], "mile": float(marks[idx[i]])}
             for i in np.flatnonzero(np.isfinite(dist))]
    return sorted(found, key=lambda s: (s["mile"], s["price"]))