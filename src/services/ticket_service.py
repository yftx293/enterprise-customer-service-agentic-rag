"""
Ticket service for enterprise customer support scenarios.

This module contains simple rule-based ticket generation and local ticket
persistence logic. Later, it can be upgraded to an LLM-based ticket agent,
SQLite/PostgreSQL storage, or an external CRM/ticketing tool.
"""

import json
import os
import uuid
from datetime import datetime
from typing import Any


TICKET_FILE_PATH = os.path.join("data", "tickets.jsonl")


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

    ticket = {
        "ticket_id": f"TKT-{uuid.uuid4().hex[:8].upper()}",
        "title": f"{matched_category}：{question_text[:30]}",
        "category": matched_category,
        "priority": matched_priority,
        "summary": f"用户反馈：{question_text}",
        "suggested_action": "请客服人员结合订单信息、用户身份信息和历史沟通记录进一步核查处理。",
        "status": "open",
        "source": "agent_generated",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    return {
        "need_ticket": True,
        "ticket": ticket,
    }


def save_ticket(ticket: dict[str, Any] | None) -> dict[str, Any] | None:
    """Save ticket to a local JSONL file."""

    if ticket is None:
        return None

    os.makedirs(os.path.dirname(TICKET_FILE_PATH), exist_ok=True)

    with open(TICKET_FILE_PATH, "a", encoding="utf-8") as file:
        file.write(json.dumps(ticket, ensure_ascii=False) + "\n")

    return ticket
def load_tickets() -> list[dict[str, Any]]:
    """Load all saved tickets from the local JSONL file."""

    if not os.path.exists(TICKET_FILE_PATH):
        return []

    tickets = []

    with open(TICKET_FILE_PATH, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue

            tickets.append(json.loads(line))

    return tickets
def get_ticket_by_id(ticket_id: str) -> dict[str, Any] | None:
    """Get one ticket by ticket_id."""

    tickets = load_tickets()

    for ticket in tickets:
        if ticket.get("ticket_id") == ticket_id:
            return ticket

    return None


def update_ticket_status(ticket_id: str, status: str) -> dict[str, Any] | None:
    """Update ticket status and rewrite the JSONL file."""

    allowed_status = {"open", "processing", "resolved", "closed"}

    if status not in allowed_status:
        raise ValueError(
            f"Invalid status: {status}. Allowed values: {sorted(allowed_status)}"
        )

    tickets = load_tickets()
    updated_ticket = None

    for ticket in tickets:
        if ticket.get("ticket_id") == ticket_id:
            ticket["status"] = status
            ticket["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            updated_ticket = ticket
            break

    if updated_ticket is None:
        return None

    os.makedirs(os.path.dirname(TICKET_FILE_PATH), exist_ok=True)

    with open(TICKET_FILE_PATH, "w", encoding="utf-8") as file:
        for ticket in tickets:
            file.write(json.dumps(ticket, ensure_ascii=False) + "\n")

    return updated_ticket