MAX_RANGE = 500
MPG = 10


def plan_fuel(stations, total_miles):
    """
    Greedy, optimal for the gas station problem:
    - if a cheaper station is in range, buy just enough to reach it;
    - otherwise fill up and drive to the cheapest station in range.
    The vehicle starts empty and first fills at the cheapest station
    within 50 miles of the start (priced as mile 0).
    """
    if not stations or stations[0]["mile"] > MAX_RANGE:
        raise ValueError("No fuel station within range of the start")
    near = [s for s in stations if s["mile"] <= 50]
    first = min(near, key=lambda s: s["price"]) if near else stations[0]
    points = [{**first, "mile": 0.0}]
    points += [s for s in stations if s is not first and s["mile"] < total_miles]
    points.append({"mile": total_miles, "price": 0})  # destination

    i, fuel, cost, stops = 0, 0.0, 0.0, []  # fuel is measured in miles
    while i < len(points) - 1:
        here = points[i]
        reach = []
        target = None
        for j in range(i + 1, len(points)):
            if points[j]["mile"] - here["mile"] > MAX_RANGE:
                break
            if points[j]["price"] <= here["price"]:
                target = j
                break
            reach.append(j)

        if target is not None:
            buy = max(0.0, points[target]["mile"] - here["mile"] - fuel)
        elif reach:
            target = min(reach, key=lambda j: points[j]["price"])
            buy = MAX_RANGE - fuel
        else:
            raise ValueError(f"No station within range after mile {here['mile']:.0f}")

        if buy > 1e-6:
            gallons = buy / MPG
            cost += gallons * here["price"]
            stops.append({**here, "mile": round(here["mile"], 1),
                          "gallons": round(gallons, 2),
                          "cost": round(gallons * here["price"], 2)})
        fuel += buy - (points[target]["mile"] - here["mile"])
        i = target
    return stops, round(cost, 2)