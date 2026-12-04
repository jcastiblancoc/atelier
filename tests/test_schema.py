import unittest
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError

from pipelines.schema import inventory, metadata, products, store_traffic, transactions


class RetailSchemaTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("duckdb:///:memory:")
        metadata.create_all(self.engine)
        with self.engine.begin() as connection:
            connection.execute(
                products.insert(),
                {"product_id": "p1", "category": "camisas", "price": Decimal("12.50")},
            )

    def tearDown(self):
        self.engine.dispose()

    def transaction(self, **overrides):
        return {
            "transaction_line_id": "line1",
            "receipt_id": "receipt1",
            "event_ts": datetime(2026, 12, 2, 12, 0),
            "user_id": "user1",
            "store_id": "store1",
            "product_id": "p1",
            "quantity": 2,
            "unit_price": Decimal("10.50"),
            **overrides,
        }

    def test_receipt_can_contain_multiple_lines_and_preserve_paid_price(self):
        with self.engine.begin() as connection:
            connection.execute(
                transactions.insert(),
                [self.transaction(), self.transaction(transaction_line_id="line2")],
            )
            rows = connection.execute(
                select(transactions.c.receipt_id, transactions.c.unit_price)
            ).all()
        self.assertEqual(rows, [("receipt1", Decimal("10.50"))] * 2)

    def test_invalid_sales_are_rejected(self):
        for overrides in (
            {"product_id": "missing"},
            {"quantity": 0},
            {"unit_price": Decimal("-0.01")},
        ):
            with self.subTest(overrides=overrides):
                with self.assertRaises(IntegrityError):
                    with self.engine.begin() as connection:
                        connection.execute(transactions.insert(), self.transaction(**overrides))

    def test_negative_catalog_price_is_rejected(self):
        with self.assertRaises(IntegrityError):
            with self.engine.begin() as connection:
                connection.execute(
                    products.insert(),
                    {"product_id": "p2", "category": "camisas", "price": Decimal("-1")},
                )

    def test_inventory_snapshot_identifies_product_store_and_date(self):
        snapshot = {
            "snapshot_date": date(2026, 12, 2),
            "store_id": "store1",
            "product_id": "p1",
            "on_hand": 0,
        }
        with self.engine.begin() as connection:
            connection.execute(inventory.insert(), snapshot)
            connection.execute(
                inventory.insert(), {**snapshot, "snapshot_date": date(2026, 12, 3)}
            )
        for invalid in (
            snapshot,
            {**snapshot, "product_id": "missing"},
            {**snapshot, "snapshot_date": date(2026, 12, 4), "on_hand": -1},
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(IntegrityError):
                    with self.engine.begin() as connection:
                        connection.execute(inventory.insert(), invalid)

    def test_traffic_is_unique_per_store_and_day_and_nonnegative(self):
        traffic = {"store_id": "store1", "sale_date": date(2026, 12, 2), "traffic_7d": 0}
        with self.engine.begin() as connection:
            connection.execute(store_traffic.insert(), traffic)
            connection.execute(
                store_traffic.insert(), {**traffic, "store_id": "store2"}
            )
        for invalid in (
            traffic,
            {**traffic, "sale_date": date(2026, 12, 3), "traffic_7d": -1},
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(IntegrityError):
                    with self.engine.begin() as connection:
                        connection.execute(store_traffic.insert(), invalid)


if __name__ == "__main__":
    unittest.main()
