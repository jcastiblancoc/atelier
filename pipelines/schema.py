"""Definiciones del esquema de retail para el warehouse local."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
)

metadata = MetaData()

products = Table(
    "products",
    metadata,
    Column("product_id", String, primary_key=True),
    Column("category", String, nullable=False),
    Column("price", Numeric(10, 2), nullable=False),
    CheckConstraint("price >= 0", name="products_price_nonnegative"),
)

transactions = Table(
    "transactions",
    metadata,
    Column("transaction_line_id", String, primary_key=True),
    Column("receipt_id", String, nullable=False),
    Column("event_ts", DateTime, nullable=False),
    Column("user_id", String, nullable=False),
    Column("store_id", String, nullable=False),
    Column("product_id", String, ForeignKey("products.product_id"), nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("unit_price", Numeric(10, 2), nullable=False),
    CheckConstraint("quantity > 0", name="transactions_quantity_positive"),
    CheckConstraint("unit_price >= 0", name="transactions_price_nonnegative"),
)

inventory = Table(
    "inventory",
    metadata,
    Column("snapshot_date", Date, primary_key=True),
    Column("store_id", String, primary_key=True),
    Column(
        "product_id", String, ForeignKey("products.product_id"), primary_key=True
    ),
    Column("on_hand", Integer, nullable=False),
    CheckConstraint("on_hand >= 0", name="inventory_on_hand_nonnegative"),
)

store_traffic = Table(
    "store_traffic",
    metadata,
    Column("store_id", String, primary_key=True),
    Column("sale_date", Date, primary_key=True),
    Column("traffic_7d", Integer, nullable=False),
    CheckConstraint("traffic_7d >= 0", name="store_traffic_nonnegative"),
)
