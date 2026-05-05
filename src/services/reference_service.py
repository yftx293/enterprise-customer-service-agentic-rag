"""
Reference service for formatting retrieved knowledge-base documents.
"""


def build_references(documents: list) -> list:
    """Convert retrieved documents into frontend-friendly references."""

    references = []

    for index, doc in enumerate(documents, start=1):
        references.append(
            {
                "source_id": f"kb-{index}",
                "source_type": doc.get("source_type", "unknown"),
                "matched_question": doc.get("question", ""),
                "confidence": "high" if index == 1 else "medium",
            }
        )

    return references