import hashlib

from django.core.cache import cache
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .optimizer import MPG, plan_fuel
from .services import RouteError, fetch_route, locate, stations_along


@require_GET
def route(request):
    start = request.GET.get("start", "").strip()
    finish = request.GET.get("finish", "").strip()
    if not start or not finish:
        return JsonResponse({"error": "start and finish are required"}, status=400)

    key = hashlib.sha256(f"{start}|{finish}".lower().encode()).hexdigest()[:16]
    result = cache.get(key)
    if result is None:
        try:
            latlon, miles = fetch_route(locate(start), locate(finish))
            stops, cost = plan_fuel(stations_along(latlon, miles), miles)
        except RouteError as e:
            return JsonResponse({"error": str(e)}, status=e.status)
        except ValueError as e:
            return JsonResponse({"error": str(e)}, status=422)
        step = max(1, len(latlon) // 1500)  # keep the payload small
        line = latlon[::step].tolist() + [latlon[-1].tolist()]
        result = {
            "start": start, "finish": finish,
            "distance_miles": round(miles, 1),
            "total_gallons": round(miles / MPG, 2),
            "total_fuel_cost_usd": cost,
            "fuel_stops": stops,
            "route": {"type": "LineString",
                      "coordinates": [[lon, lat] for lat, lon in line]},
        }
        cache.set(key, result, 3600)

    url = request.build_absolute_uri(reverse("route-map", args=[key]))
    return JsonResponse({"map_url": url, **result})


def route_map(request, key):
    result = cache.get(key)
    if result is None:
        raise Http404("Map expired, call /api/route/ again")
    return render(request, "routing/map.html", {"result": result})