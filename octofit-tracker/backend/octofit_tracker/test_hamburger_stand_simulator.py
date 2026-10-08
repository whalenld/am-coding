import unittest

from octofit_tracker.hamburger_stand_simulator import (
    HamburgerStandSimulator,
    ORDER_TIME_BY_BURGER_COUNT_SECONDS,
    calculate_hourly_profit,
)


class HamburgerStandSimulatorTests(unittest.TestCase):
    def test_profit_calculation(self):
        self.assertEqual(calculate_hourly_profit(20), 60)
        self.assertEqual(calculate_hourly_profit(19), 55)
        self.assertEqual(calculate_hourly_profit(0), -40)

    def test_order_timing_scale(self):
        self.assertEqual(ORDER_TIME_BY_BURGER_COUNT_SECONDS[1], 30)
        self.assertEqual(ORDER_TIME_BY_BURGER_COUNT_SECONDS[2], 60)
        self.assertEqual(ORDER_TIME_BY_BURGER_COUNT_SECONDS[3], 120)
        self.assertEqual(ORDER_TIME_BY_BURGER_COUNT_SECONDS[4], 240)
        self.assertEqual(ORDER_TIME_BY_BURGER_COUNT_SECONDS[5], 480)
        self.assertEqual(ORDER_TIME_BY_BURGER_COUNT_SECONDS[6], 960)

    def test_hourly_orders_have_minimum_and_valid_sizes(self):
        simulator = HamburgerStandSimulator(seed=7)
        orders = simulator.generate_hourly_orders(hour_index=0)
        self.assertGreaterEqual(len(orders), 2)

        for order in orders:
            self.assertGreaterEqual(len(order.burgers), 1)
            self.assertLessEqual(len(order.burgers), 6)

    def test_simulation_generates_hourly_results(self):
        simulator = HamburgerStandSimulator(seed=11)
        simulator.open_hours = 1
        results = simulator.run(second_duration=0, display=False)

        self.assertEqual(len(results), 1)
        self.assertIn("timestamp", results[0])
        self.assertIn("profit", results[0])
        self.assertIn("burgers_served", results[0])


if __name__ == "__main__":
    unittest.main()
