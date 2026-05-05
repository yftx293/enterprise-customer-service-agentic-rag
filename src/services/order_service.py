"""
Order service for querying demo order data from SQLite.

This service simulates an enterprise order system. Later, it can be upgraded
to PostgreSQL, MySQL, CRM, ERP, or MCP tool integration.
"""

import os
import re
import sqlite3
from typing import Any


ORDER_DB_PATH = os.path.join("data", "orders.db")


def get_order_by_id(order_id: str) -> dict[str, Any] | None:
    """Get one order by order_id."""

    if not os.path.exists(ORDER_DB_PATH):
        return None

    conn = sqlite3.connect(ORDER_DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            order_id,
            user_name,
            product_name,
            order_status,
            payment_status,
            logistics_status,
            tracking_no,
            amount,
            created_at,
            updated_at
        FROM orders
        WHERE order_id = ?
        """,
        (order_id,),
    )

    row = cursor.fetchone()
    conn.close()

    if row is None:
        return None

    return dict(row)


def extract_order_id(text: str) -> str | None:
    """Extract an order id from user question.

    Current demo order ids use the format ORD10001.
    This regex supports Chinese sentences like:
    我的订单ORD10001三天没有发货怎么办？
    """

    match = re.search(r"ORD\d{5,}", text, flags=re.IGNORECASE)

    if match is None:
        return None

    return match.group(0).upper()

def get_order_from_question(question: str) -> dict[str, Any] | None:
    """Extract order id from question and query order data."""

    order_id = extract_order_id(question)

    if order_id is None:
        return None

    return get_order_by_id(order_id)