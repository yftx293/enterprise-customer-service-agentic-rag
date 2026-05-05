"""
Preprocess the dataset and create a FAISS index.
"""

import os

import polars as pl
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from loguru import logger

from src.config import settings


def download_and_preprocess_dataset() -> pl.DataFrame:
    """Load and preprocess the customer support dataset."""

    customer_care_df = pl.read_csv(settings.DATA_URL)
    logger.info(f"Loaded dataset with {len(customer_care_df)} records.")

    selected_columns = ["instruction", "response"]

    if "source_type" in customer_care_df.columns:
        selected_columns.append("source_type")

    customer_care_df = customer_care_df.select(selected_columns)
    customer_care_df = customer_care_df.rename(
        {
            "instruction": "question",
            "response": "answer",
        }
    )

    if "source_type" not in customer_care_df.columns:
        customer_care_df = customer_care_df.with_columns(
            pl.lit("faq").alias("source_type")
        )

    customer_care_df = customer_care_df.drop_nulls()
    logger.info(f"Preprocessed dataset with {customer_care_df.height} records.")

    return customer_care_df


def generate_documents(customer_care_df: pl.DataFrame) -> list[Document]:
    """Generate documents from a Polars DataFrame."""

    documents = []

    for idx, row in enumerate(customer_care_df.to_dicts()):
        source_type = row.get("source_type", "faq")
        question = row.get("question", "")
        answer = row.get("answer", "")

        page_content = (
            f"Source type: {source_type}\n"
            f"Question: {question}\n"
            f"Answer: {answer}"
        )

        documents.append(
            Document(
                page_content=page_content,
                metadata={
                    "question": question,
                    "answer": answer,
                    "source_type": source_type,
                },
                id=str(idx),
            )
        )

    logger.info(f"Generated {len(documents)} documents.")
    return documents


def create_faiss_index(documents: list[Document]) -> None:
    """Create or update FAISS index, avoiding duplicates."""

    embeddings = HuggingFaceEmbeddings(model_name=settings.EMBEDDINGS_MODEL_NAME)
    index_path = settings.FAISS_INDEX_PATH

    if os.path.exists(index_path):
        logger.info("Loading existing FAISS index...")
        faiss_index = FAISS.load_local(
            index_path,
            embeddings,
            allow_dangerous_deserialization=True,
        )

        existing_ids = set(faiss_index.index_to_docstore_id.values())
        new_docs = [doc for doc in documents if doc.id not in existing_ids]

        if new_docs:
            logger.info(f"Adding {len(new_docs)} new documents.")
            faiss_index.add_documents(new_docs)
            faiss_index.save_local(index_path)
            logger.info(f"Updated index saved to {index_path}")
        else:
            logger.info("No new documents to add.")

    else:
        logger.info("Creating new FAISS index...")
        faiss_index = FAISS.from_documents(documents, embeddings)
        faiss_index.save_local(index_path)
        logger.info(f"New index saved to {index_path}")


def embed_and_index() -> None:
    """Embed and index the dataset."""

    customer_care_df = download_and_preprocess_dataset()
    documents = generate_documents(customer_care_df)
    create_faiss_index(documents)


if __name__ == "__main__":
    embed_and_index()