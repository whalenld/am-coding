from __future__ import annotations

import random
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta


ORDER_TIME_BY_BURGER_COUNT_SECONDS = {
    1: 30,
    2: 60,
    3: 120,
    4: 240,
    5: 480,
    6: 960,
}


TOPPING_OPTIONS = ("lettuce", "tomato", "pickles", "onions")
CONDIMENT_OPTIONS = ("muster", "ketchup", "relish")
BUN_OPTIONS = ("regular bun", "sesame bun", "gluten free bun")


@dataclass
class BurgerTicket:
    patties: int
    toppings: tuple[str, ...]
    condiments: tuple[str, ...]
    bun: str


@dataclass
class CustomerOrder:
    burgers: list[BurgerTicket]
    arrival_second: int


def calculate_hourly_profit(burgers_served: int, target_burgers: int = 20, base_profit: int = 60) -> int:
    missed_target = max(0, target_burgers - burgers_served)
    return base_profit - (missed_target * 5)


class HamburgerStandSimulator:
    open_hours = 12
    target_burgers_per_hour = 20
    max_thawed_patties = 30
    freezer_capacity = 240
    cook_capacity_patties = 10
    cook_time_seconds = 5 * 60
    storage_thaw_seconds = 60 * 60
    microwave_thaw_seconds = 10 * 60
    max_toppings_stock = 50
    max_condiment_stock = 100
    waste_window_seconds = 2 * 60 * 60

    def __init__(self, seed: int | None = None):
        self.random = random.Random(seed)

        self.freezer_patties = self.freezer_capacity
        self.thawed_patties = self.max_thawed_patties

        self.storage_thaw_queue: list[int] = []
        self.microwave_thaw_queue: list[int] = []
        self.cooking_queue: list[tuple[int, BurgerTicket]] = []

        self.pending_customers: deque[CustomerOrder] = deque()
        self.pending_burgers_to_cook: deque[BurgerTicket] = deque()
        self.ready_burgers: deque[BurgerTicket] = deque()

        self.prep_task_end_at = 0
        self.prep_task: tuple[str, object] | None = None
        self.current_ordering_seconds = 0

        self.topping_stock_lots: deque[tuple[int, int]] = deque()
        self.condiment_stock_lots: deque[tuple[int, int]] = deque()

        self.total_wasted_topping_units = 0
        self.total_wasted_condiment_units = 0

    def _random_burger_ticket(self) -> BurgerTicket:
        topping_count = self.random.randint(0, len(TOPPING_OPTIONS))
        condiment_count = self.random.randint(0, len(CONDIMENT_OPTIONS))
        toppings = tuple(self.random.sample(TOPPING_OPTIONS, k=topping_count))
        condiments = tuple(self.random.sample(CONDIMENT_OPTIONS, k=condiment_count))
        return BurgerTicket(
            patties=self.random.randint(1, 3),
            toppings=toppings,
            condiments=condiments,
            bun=self.random.choice(BUN_OPTIONS),
        )

    def generate_hourly_orders(self, hour_index: int) -> list[CustomerOrder]:
        raw_count = int(self.random.expovariate(1 / 5.0))
        order_count = max(2, raw_count)
        orders: list[CustomerOrder] = []
        for _ in range(order_count):
            burger_count = self.random.randint(1, 6)
            burgers = [self._random_burger_ticket() for _ in range(burger_count)]
            arrival_second = (hour_index * 60 * 60) + self.random.randint(0, (60 * 60) - 1)
            orders.append(CustomerOrder(burgers=burgers, arrival_second=arrival_second))
        return sorted(orders, key=lambda order: order.arrival_second)

    def _consume_lot_units(self, lots: deque[tuple[int, int]], amount: int) -> None:
        remaining = amount
        while remaining > 0 and lots:
            created_at, lot_amount = lots[0]
            if lot_amount <= remaining:
                remaining -= lot_amount
                lots.popleft()
            else:
                lots[0] = (created_at, lot_amount - remaining)
                remaining = 0

    def _lot_total(self, lots: deque[tuple[int, int]]) -> int:
        return sum(amount for _, amount in lots)

    def _purge_expired_lots(self, now_second: int) -> None:
        expiry = now_second - self.waste_window_seconds

        while self.topping_stock_lots and self.topping_stock_lots[0][0] <= expiry:
            _, amount = self.topping_stock_lots.popleft()
            self.total_wasted_topping_units += amount
        while self.condiment_stock_lots and self.condiment_stock_lots[0][0] <= expiry:
            _, amount = self.condiment_stock_lots.popleft()
            self.total_wasted_condiment_units += amount

    def _top_up_stock_just_in_time(self, now_second: int) -> None:
        topping_total = self._lot_total(self.topping_stock_lots)
        condiment_total = self._lot_total(self.condiment_stock_lots)

        if topping_total < 1 and topping_total < self.max_toppings_stock:
            self.topping_stock_lots.append((now_second, 1))
        if condiment_total < 1 and condiment_total < self.max_condiment_stock:
            self.condiment_stock_lots.append((now_second, 1))

    def _collect_thawed_patties(self, now_second: int) -> None:
        while self.storage_thaw_queue and self.storage_thaw_queue[0] <= now_second:
            self.storage_thaw_queue.pop(0)
            self.thawed_patties = min(self.max_thawed_patties, self.thawed_patties + 1)

        while self.microwave_thaw_queue and self.microwave_thaw_queue[0] <= now_second:
            self.microwave_thaw_queue.pop(0)
            self.thawed_patties = min(self.max_thawed_patties, self.thawed_patties + 1)

    def _thaw_capacity_remaining(self) -> int:
        thaw_pipeline = self.thawed_patties + len(self.storage_thaw_queue) + len(self.microwave_thaw_queue)
        return max(0, self.max_thawed_patties - thaw_pipeline)

    def _request_thawing(self, now_second: int) -> None:
        if self.freezer_patties <= 0:
            return

        needed_patties = sum(burger.patties for burger in self.pending_burgers_to_cook)
        queued_patties = sum(burger.patties for _, burger in self.cooking_queue)
        immediate_deficit = max(0, needed_patties - (self.thawed_patties + queued_patties))
        thaw_slots = self._thaw_capacity_remaining()

        if needed_patties and thaw_slots and self.freezer_patties:
            storage_batch = min(immediate_deficit, thaw_slots, self.freezer_patties)
            for _ in range(storage_batch):
                self.storage_thaw_queue.append(now_second + self.storage_thaw_seconds)
                self.freezer_patties -= 1
            thaw_slots -= storage_batch

        if (
            immediate_deficit > 0
            and self.thawed_patties == 0
            and thaw_slots
            and self.freezer_patties
            and not self.microwave_thaw_queue
        ):
            microwave_batch = min(immediate_deficit, thaw_slots, self.freezer_patties, self.cook_capacity_patties)
            for _ in range(microwave_batch):
                self.microwave_thaw_queue.append(now_second + self.microwave_thaw_seconds)
                self.freezer_patties -= 1

    def _start_cooking(self, now_second: int) -> None:
        patties_in_use = sum(burger.patties for _, burger in self.cooking_queue)
        capacity = self.cook_capacity_patties - patties_in_use

        while self.pending_burgers_to_cook and capacity > 0:
            burger = self.pending_burgers_to_cook[0]
            if burger.patties > self.thawed_patties or burger.patties > capacity:
                break
            self.pending_burgers_to_cook.popleft()
            self.thawed_patties -= burger.patties
            capacity -= burger.patties
            self.cooking_queue.append((now_second + self.cook_time_seconds, burger))

    def _finish_cooking(self, now_second: int) -> None:
        finished = [entry for entry in self.cooking_queue if entry[0] <= now_second]
        if not finished:
            return
        self.cooking_queue = [entry for entry in self.cooking_queue if entry[0] > now_second]
        for _, burger in finished:
            self.ready_burgers.append(burger)

    def _start_prep_work(self, now_second: int) -> None:
        if self.prep_task and now_second < self.prep_task_end_at:
            return

        if self.prep_task and now_second >= self.prep_task_end_at:
            kind, payload = self.prep_task
            if kind == "order":
                order = payload
                for burger in order.burgers:
                    self.pending_burgers_to_cook.append(burger)
            self.prep_task = None

        if self.prep_task:
            return

        if self.pending_customers:
            next_order = self.pending_customers.popleft()
            seconds = ORDER_TIME_BY_BURGER_COUNT_SECONDS[len(next_order.burgers)]
            self.prep_task = ("order", next_order)
            self.current_ordering_seconds = seconds
            self.prep_task_end_at = now_second + seconds
            return

        if self.ready_burgers:
            burger = self.ready_burgers[0]
            self._top_up_stock_just_in_time(now_second)
            if self._lot_total(self.topping_stock_lots) < 1 or self._lot_total(self.condiment_stock_lots) < 1:
                return
            self.ready_burgers.popleft()
            prep_seconds = (len(burger.toppings) * 20) + (len(burger.condiments) * 10) + 30
            self.prep_task = ("assemble", burger)
            self.prep_task_end_at = now_second + prep_seconds
            self._consume_lot_units(self.topping_stock_lots, 1)
            self._consume_lot_units(self.condiment_stock_lots, 1)

    def _finish_prep_work(self, now_second: int, burgers_served_by_hour: list[int]) -> None:
        if not self.prep_task or now_second < self.prep_task_end_at:
            return

        kind, _ = self.prep_task
        if kind == "assemble":
            hour_index = min((now_second // 3600), len(burgers_served_by_hour) - 1)
            burgers_served_by_hour[hour_index] += 1
        self.prep_task = None

    def run(self, second_duration: float = 1.0, display: bool = True) -> list[dict[str, object]]:
        total_seconds = self.open_hours * 3600
        start = datetime.now().replace(microsecond=0)
        burgers_served_by_hour = [0 for _ in range(self.open_hours)]
        hourly_results: list[dict[str, object]] = []

        orders = []
        for hour in range(self.open_hours):
            orders.extend(self.generate_hourly_orders(hour))
        orders_queue: deque[CustomerOrder] = deque(sorted(orders, key=lambda order: order.arrival_second))

        for now_second in range(total_seconds):
            timestamp = start + timedelta(seconds=now_second)

            while orders_queue and orders_queue[0].arrival_second <= now_second:
                self.pending_customers.append(orders_queue.popleft())

            self._purge_expired_lots(now_second)
            self._collect_thawed_patties(now_second)
            self._finish_cooking(now_second)
            self._finish_prep_work(now_second, burgers_served_by_hour)
            self._start_prep_work(now_second)
            self._request_thawing(now_second)
            self._start_cooking(now_second)

            current_hour = now_second // 3600
            if display:
                current_profit = calculate_hourly_profit(burgers_served_by_hour[current_hour])
                print(
                    f"\r[{timestamp.strftime('%Y-%m-%d %H:%M:%S')}] "
                    f"Hour {current_hour + 1}/12 | Served: {burgers_served_by_hour[current_hour]} "
                    f"| Hour Profit: ${current_profit:>4}",
                    end="",
                    flush=True,
                )

            if second_duration > 0:
                time.sleep(second_duration)

            next_second = now_second + 1
            if next_second % 3600 == 0:
                hour_index = (next_second // 3600) - 1
                hour_stamp = start + timedelta(seconds=next_second)
                served = burgers_served_by_hour[hour_index]
                profit = calculate_hourly_profit(served)
                hourly_results.append(
                    {
                        "hour": hour_index + 1,
                        "timestamp": hour_stamp.strftime("%Y-%m-%d %H:%M:%S"),
                        "burgers_served": served,
                        "profit": profit,
                    }
                )
                if display:
                    print(
                        f"\n[{hour_stamp.strftime('%Y-%m-%d %H:%M:%S')}] "
                        f"Hour {hour_index + 1} result: {served} burgers, "
                        f"{'profit' if profit >= 0 else 'loss'} ${abs(profit)}"
                    )

        if display:
            total_profit = sum(item["profit"] for item in hourly_results)
            print(
                f"\nDay complete: {sum(burgers_served_by_hour)} burgers served, "
                f"net {'profit' if total_profit >= 0 else 'loss'} ${abs(total_profit)}"
            )
            print(
                f"Waste report: {self.total_wasted_topping_units} topping units, "
                f"{self.total_wasted_condiment_units} condiment units."
            )

        return hourly_results
