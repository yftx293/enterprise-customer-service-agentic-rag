"""
Knowledge base service for source-aware fallback retrieval.

This module provides a lightweight fallback retrieval method from the original
CSV knowledge base. It is used when the vector retriever returns no document
from the preferred source_type.

Later, this can be upgraded to separate vector stores for faq, policy,
product_doc, and historical_ticket.
"""

import csv
from functools import lru_cache
from typing import Any

from src.config import settings


@lru_cache(maxsize=1)
def load_knowledge_base_rows() -> list[dict[str, str]]:
    """Load knowledge base rows from the CSV file configured by DATA_URL."""

    rows = []

    with open(settings.DATA_URL, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            rows.append(
                {
                    "source_type": row.get("source_type", "faq"),
                    "question": row.get("instruction", ""),
                    "answer": row.get("response", ""),
                }
            )

    return rows


def _score_text_match(question: str, candidate_question: str, candidate_answer: str) -> int:
    """Score a simple lexical match between user question and KB row."""

    score = 0

    if not candidate_question:
        return score

    if candidate_question in question or question in candidate_question:
        score += 100

    question_chars = set(question)
    candidate_chars = set(candidate_question + candidate_answer)

    score += len(question_chars & candidate_chars)

    return score


def find_best_document_by_source_type(
    question: str,
    source_type: str,
) -> dict[str, Any] | None:
    """Find the best matching document from a preferred source_type."""

    candidates = [
        row for row in load_knowledge_base_rows()
        if row.get("source_type") == source_type
    ]

    if not candidates:
        return None

    best_candidate = None
    best_score = -1

    for candidate in candidates:
        score = _score_text_match(
            question=question,
            candidate_question=candidate.get("question", ""),
            candidate_answer=candidate.get("answer", ""),
        )

        if score > best_score:
            best_candidate = candidate
            best_score = score

    if best_candidate is None:
        return None

    return {
        "question": best_candidate.get("question", ""),
        "answer": best_candidate.get("answer", ""),
        "source_type": best_candidate.get("source_type", source_type),
        "retrieval_strategy": "source_aware_fallback",
    }


def ensure_preferred_source_document(
    documents: list,
    question: str,
    preferred_source_type: str | None,
) -> list:
    """Ensure at least one document from the preferred source_type exists."""

    if preferred_source_type is None:
        return documents

    for document in documents:
        if document.get("source_type") == preferred_source_type:
            return documents

    fallback_document = find_best_document_by_source_type(
        question=question,
        source_type=preferred_source_type,
    )

    if fallback_document is None:
        return documents

    return [fallback_document] + documents