"""
Conversation log service for the enterprise customer support agent.

This module stores customer-agent interactions in a local JSONL file.
Later, it can be upgraded to SQLite/PostgreSQL or Langfuse/LangSmith tracing.
"""

import json
import os
import uuid
from datetime import datetime
from typing import Any


CONVERSATION_LOG_PATH = os.path.join("data", "conversation_logs.jsonl")


def save_conversation_log(
    question: str,
    answer: str,
    references: list,
    need_ticket: bool,
    ticket: dict[str, Any] | None,
    order_info: dict[str, Any] | None,
    debug: dict[str, Any],
) -> dict[str, Any]:
    """Save one customer-agent conversation log."""

    log = {
        "log_id": f"LOG-{uuid.uuid4().hex[:8].upper()}",
        "question": question,
        "answer": answer,
        "references": references,
        "need_ticket": need_ticket,
        "ticket_id": ticket.get("ticket_id") if ticket else None,
        "ticket_category": ticket.get("category") if ticket else None,
        "ticket_priority": ticket.get("priority") if ticket else None,
        "order_id": order_info.get("order_id") if order_info else None,
        "order_status": order_info.get("order_status") if order_info else None,
        "source_types": [ref.get("source_type") for ref in references],
        "debug": debug,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    os.makedirs(os.path.dirname(CONVERSATION_LOG_PATH), exist_ok=True)

    with open(CONVERSATION_LOG_PATH, "a", encoding="utf-8") as file:
        file.write(json.dumps(log, ensure_ascii=False) + "\n")

    return log


def load_conversation_logs() -> list[dict[str, Any]]:
    """Load all saved conversation logs."""

    if not os.path.exists(CONVERSATION_LOG_PATH):
        return []

    logs = []

    with open(CONVERSATION_LOG_PATH, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue

            logs.append(json.loads(line))

    return logs