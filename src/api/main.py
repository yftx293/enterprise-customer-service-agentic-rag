"""
This module contains the FastAPI application that serves the RAG Graph API.
"""

import os
import warnings
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel
from starlette.responses import FileResponse

from src.graph.graph import create_workflow
from src.graph.utils import load_faiss_index

warnings.filterwarnings("ignore")


class Question(BaseModel):
    question: str


api_context = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle FastAPI lifespan events."""
    try:
        # Load the FAISS index.
        faisss_index = load_faiss_index()

        # Create the LangGraph workflow.
        logger.info("Creating the workflow...")
        api_context["workflow"] = create_workflow(faisss_index)

        yield

    except Exception:
        logger.exception("Failed to load FAISS index and create the workflow.")
        raise HTTPException(
            status_code=500,
            detail="Failed to load FAISS index and create the workflow.",
        )

    finally:
        if "workflow" in api_context:
            del api_context["workflow"]
            logger.info("Workflow deleted.")


app = FastAPI(
    title="Enterprise Customer Service Agentic RAG API",
    version="0.1.0",
    lifespan=lifespan,
)


static_path = os.path.join(os.path.dirname(__file__), "static")
print(static_path)

app.mount("/static", StaticFiles(directory=static_path), name="static")


@app.get("/")
def read_root():
    """Return the frontend page."""
    return FileResponse(static_path + "/index.html")


@app.post("/answer")
async def answer(question: Question):
    """
    Original debug endpoint.

    This endpoint returns the full LangGraph state, which is useful for
    development and debugging.
    """
    try:
        graph = api_context["workflow"]
        state = graph.invoke({"question": question.question})
        logger.info(f"Response: {state}")
        return JSONResponse(content=state)

    except Exception:
        logger.exception("Failed to answer the question.")
        raise HTTPException(
            status_code=500,
            detail="Failed to answer the question.",
        )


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


def build_references(documents: list) -> list:
    """Convert retrieved documents into frontend-friendly references."""

    references = []

    for index, doc in enumerate(documents, start=1):
        references.append(
            {
                "source_id": f"kb-{index}",
                "source_type": "customer_support_faq",
                "matched_question": doc.get("question", ""),
                "confidence": "high" if index == 1 else "medium",
            }
        )

    return references


@app.post("/chat")
async def chat(question: Question):
    """
    Customer-facing chat endpoint.

    Compared with /answer, this endpoint returns a cleaner response:
    answer + ticket draft + formatted references + debug info.
    """
    try:
        graph = api_context["workflow"]
        state = graph.invoke({"question": question.question})
        logger.info(f"Chat response: {state}")

        answer_text = state.get("llm_output", "")
        documents = state.get("documents", [])

        ticket_result = build_ticket(
            question_text=question.question,
            answer_text=answer_text,
            documents=documents,
        )

        return JSONResponse(
            content={
                "question": question.question,
                "answer": answer_text,
                "need_ticket": ticket_result["need_ticket"],
                "ticket": ticket_result["ticket"],
                "references": build_references(documents),
                "debug": {
                    "question_valid": state.get("question_valid"),
                    "on_topic": state.get("on_topic"),
                    "question_status": state.get("question_status"),
                    "answer_status": state.get("answer_status"),
                },
            }
        )

    except Exception:
        logger.exception("Failed to chat with the customer support agent.")
        raise HTTPException(
            status_code=500,
            detail="Failed to chat with the customer support agent.",
        )


@app.get("/health")
def health():
    """Health check endpoint."""
    return JSONResponse(content={"status": "ok"})