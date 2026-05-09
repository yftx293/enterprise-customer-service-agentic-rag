"""
Initialize a demo SQLite order database for the enterprise customer support agent.
"""

import sqlite3
from pathlib import Path


DB_PATH = Path("data") / "orders.db"


def init_orders_db() -> None:
    """Create demo orders table and insert sample data."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            user_name TEXT,
            product_name TEXT,
            order_status TEXT,
            payment_status TEXT,
            logistics_status TEXT,
            tracking_no TEXT,
            amount REAL,
            created_at TEXT,
            updated_at TEXT
        )
        """
    )

    demo_orders = [
        (
            "ORD10001",
            "张三",
            "企业协作平台专业版",
            "已付款，待发货",
            "paid",
            "仓库处理中，超过48小时未发货",
            "",
            1299.00,
            "2026-05-01 10:30:00",
            "2026-05-05 09:20:00",
        ),
        (
            "ORD10002",
            "李四",
            "智能客服系统标准版",
            "已发货",
            "paid",
            "运输中，物流正常更新",
            "SF1234567890",
            899.00,
            "2026-05-02 15:10:00",
            "2026-05-05 11:00:00",
        ),
        (
            "ORD10003",
            "王五",
            "数据分析平台会员",
            "已完成",
            "paid",
            "已签收",
            "YT9876543210",
            399.00,
            "2026-04-28 08:45:00",
            "2026-05-03 18:30:00",
        ),
        (
            "ORD10004",
            "赵六",
            "企业数据库连接插件",
            "售后处理中",
            "paid",
            "无需物流，技术支持处理中",
            "",
            199.00,
            "2026-05-03 13:20:00",
            "2026-05-05 12:00:00",
        ),
    ]

    cursor.executemany(
        """
        INSERT OR REPLACE INTO orders (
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
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        demo_orders,
    )

    conn.commit()
    conn.close()

    print(f"Initialized demo order database at {DB_PATH}")


if __name__ == "__main__":
    init_orders_db()