"""
Response service for enriching customer-service answers.

This module formats business data, such as order information, into the final
customer-facing response.
"""

from typing import Any


def enrich_answer_with_order_info(
    answer_text: str,
    order_info: dict[str, Any] | None,
) -> str:
    """Enrich the RAG answer with order information if an order is found."""

    if order_info is None:
        return answer_text

    order_id = order_info.get("order_id", "")
    product_name = order_info.get("product_name", "")
    order_status = order_info.get("order_status", "")
    logistics_status = order_info.get("logistics_status", "")
    tracking_no = order_info.get("tracking_no", "")

    order_summary_parts = [
        f"我查询到您的订单 {order_id} 当前状态为“{order_status}”。"
    ]

    if product_name:
        order_summary_parts.append(f"订单商品为“{product_name}”。")

    if logistics_status:
        order_summary_parts.append(f"当前物流状态为“{logistics_status}”。")

    if tracking_no:
        order_summary_parts.append(f"物流单号为 {tracking_no}。")

    order_summary = "".join(order_summary_parts)

    return f"{order_summary}{answer_text}"