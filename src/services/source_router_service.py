"""
Source router service for Multi-RAG source preference.

This module provides lightweight rule-based source routing. Later, it can be
upgraded to an LLM router or a LangGraph router node.
"""


def route_source_type(question: str) -> str | None:
    """Route question to a preferred knowledge source type."""

    historical_keywords = [
        "应该怎么处理",
        "如何处理",
        "历史处理",
        "处理方案",
        "客服人员",
        "运营人员",
        "投诉客服",
        "投诉处理",
    ]

    product_keywords = [
        "部署",
        "数据库",
        "连接超时",
        "技术支持",
        "报错",
        "运行环境",
    ]

    policy_keywords = [
        "退款多久",
        "多久到账",
        "会员",
        "取消",
        "退货",
        "售后政策",
        "协议",
    ]

    faq_keywords = [
        "发票",
        "物流",
        "签收",
        "没收到",
        "发货",
        "订单",
    ]

    if any(keyword in question for keyword in historical_keywords):
        return "historical_ticket"

    if any(keyword in question for keyword in product_keywords):
        return "product_doc"

    if any(keyword in question for keyword in policy_keywords):
        return "policy"

    if any(keyword in question for keyword in faq_keywords):
        return "faq"

    return None