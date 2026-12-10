from django.test import SimpleTestCase
from .optimizer import plan_fuel


def station(mile, price):
    return {"mile": mile, "price": price}


class PlanFuelTests(SimpleTestCase):
    def test_buys_only_enough_to_reach_cheaper_station(self):
        _, cost = plan_fuel([station(0, 4), station(200, 3)], 600)
        self.assertEqual(cost, 200 / 10 * 4 + 400 / 10 * 3)

    def test_fills_up_when_nothing_cheaper(self):
        stops, cost = plan_fuel([station(0, 3), station(400, 4)], 800)
        self.assertEqual([s["gallons"] for s in stops], [50, 30])
        self.assertEqual(cost, 270)

    def test_gap_too_large(self):
        with self.assertRaises(ValueError):
            plan_fuel([station(0, 3)], 900)