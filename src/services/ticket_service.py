"""
Ticket service for enterprise customer support scenarios.

This module contains simple rule-based ticket generation logic.
Later, it can be upgraded to an LLM-based ticket agent or database-backed
ticket creation tool.
"""


def build_ticket(question_text: str, answer_text: str, documents: list) -> dict:
    """Generate a simple customer-service ticket draft."""

    ticket_keywords = {
        "退款": ("售后退款", "中"),
        "退货": ("售后退款", "中"),
        "签收": ("物流异常", "中"),
        "没收到": ("物流异常", "中"),
        "发货": ("物流催发", "低"),
        "投诉": ("客户投诉", "高"),
        "损坏": ("商品损坏", "中"),
        "数据库": ("技术支持", "高"),
        "部署": ("技术支持", "高"),
        "账号": ("账号安全", "中"),
        "冻结": ("账号安全", "高"),
    }

    matched_category = None
    matched_priority = "低"

    for keyword, value in ticket_keywords.items():
        category, priority = value
        if keyword in question_text or keyword in answer_text:
            matched_category = category
            matched_priority = priority
            break

    if matched_category is None:
        return {
            "need_ticket": False,
            "ticket": None,
        }

    return {
        "need_ticket": True,
        "ticket": {
            "title": f"{matched_category}：{question_text[:30]}",
            "category": matched_category,
            "priority": matched_priority,
            "summary": f"用户反馈：{question_text}",
            "suggested_action": "请客服人员结合订单信息、用户身份信息和历史沟通记录进一步核查处理。",
            "source": "agent_generated",
        },
    }