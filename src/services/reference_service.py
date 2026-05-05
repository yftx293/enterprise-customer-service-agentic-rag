"""
Reference service for formatting retrieved knowledge-base documents.
"""


def sort_documents_by_preferred_source(
    documents: list,
    preferred_source_type: str | None,
) -> list:
    """Put documents with the preferred source_type first."""

    if preferred_source_type is None:
        return documents

    return sorted(
        documents,
        key=lambda doc: 0 if doc.get("source_type") == preferred_source_type else 1,
    )


def build_references(
    documents: list,
    preferred_source_type: str | None = None,
) -> list:
    """Convert retrieved documents into frontend-friendly references."""

    sorted_documents = sort_documents_by_preferred_source(
        documents=documents,
        preferred_source_type=preferred_source_type,
    )

    references = []

    for index, doc in enumerate(sorted_documents, start=1):
        references.append(
            {
                "source_id": f"kb-{index}",
                "source_type": doc.get("source_type", "unknown"),
                "matched_question": doc.get("question", ""),
                "confidence": "high" if index == 1 else "medium",
            }
        )

    return references