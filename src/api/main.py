"""
This module contains the FastAPI application that serves the RAG Graph API.
"""

import os
import warnings
from contextlib import asynccontextmanager
from src.services.response_service import enrich_answer_with_order_info
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel
from starlette.responses import FileResponse
from src.services.conversation_log_service import (
    load_conversation_logs,
    save_conversation_log,
)
from src.services.knowledge_base_service import ensure_preferred_source_document
from src.graph.graph import create_workflow
from src.graph.utils import load_faiss_index
from src.services.order_service import get_order_by_id, get_order_from_question
from src.services.reference_service import build_references
from src.services.ticket_service import (
    build_ticket,
    get_ticket_by_id,
    load_tickets,
    save_ticket,
    update_ticket_status,
)
from src.services.source_router_service import route_source_type
warnings.filterwarnings("ignore")


class Question(BaseModel):
    question: str


class TicketStatusUpdate(BaseModel):
    status: str


api_context = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle FastAPI lifespan events."""
    try:
        faisss_index = load_faiss_index()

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


@app.post("/chat")
async def chat(question: Question):
    """
    Customer-facing chat endpoint.

    Compared with /answer, this endpoint returns a cleaner response:
    answer + ticket draft + formatted references + order info + debug info.
    """
    try:
        graph = api_context["workflow"]
        state = graph.invoke({"question": question.question})
        logger.info(f"Chat response: {state}")

        answer_text = state.get("llm_output", "")
        documents = state.get("documents", [])
        preferred_source_type = route_source_type(question.question)
        order_info = get_order_from_question(question.question)
        documents = ensure_preferred_source_document(
        documents=documents,
        question=question.question,
        preferred_source_type=preferred_source_type,
        )
        final_answer = enrich_answer_with_order_info(
        answer_text=answer_text,
        order_info=order_info,
        )
        ticket_result = build_ticket(
            question_text=question.question,
            answer_text=final_answer,
            documents=documents,
        )

        saved_ticket = save_ticket(ticket_result["ticket"])
        references = build_references(
        documents=documents,
        preferred_source_type=preferred_source_type,
        )

        debug_info = {
            "question_valid": state.get("question_valid"),
            "on_topic": state.get("on_topic"),
            "question_status": state.get("question_status"),
            "answer_status": state.get("answer_status"),
        }

        conversation_log = save_conversation_log(
            question=question.question,
            answer=final_answer,
            references=references,
            need_ticket=ticket_result["need_ticket"],
            ticket=saved_ticket,
            order_info=order_info,
            debug=debug_info,
        )
        return JSONResponse(
            content={
                "question": question.question,
                "answer": final_answer,
                "need_ticket": ticket_result["need_ticket"],
                "ticket": saved_ticket,
               "references": references,
                "preferred_source_type": preferred_source_type,
                "order_info": order_info,
               "debug": debug_info,
               "conversation_log_id": conversation_log["log_id"],
            }
        )

    except Exception:
        logger.exception("Failed to chat with the customer support agent.")
        raise HTTPException(
            status_code=500,
            detail="Failed to chat with the customer support agent.",
        )


@app.get("/tickets")
async def tickets():
    """Return all generated customer-service tickets."""
    try:
        all_tickets = load_tickets()
        return JSONResponse(
            content={
                "total": len(all_tickets),
                "tickets": all_tickets,
            }
        )

    except Exception:
        logger.exception("Failed to load tickets.")
        raise HTTPException(
            status_code=500,
            detail="Failed to load tickets.",
        )


@app.get("/tickets/{ticket_id}")
async def get_ticket(ticket_id: str):
    """Return one generated customer-service ticket by ticket_id."""
    try:
        ticket = get_ticket_by_id(ticket_id)

        if ticket is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ticket not found: {ticket_id}",
            )

        return JSONResponse(content=ticket)

    except HTTPException:
        raise

    except Exception:
        logger.exception("Failed to load ticket.")
        raise HTTPException(
            status_code=500,
            detail="Failed to load ticket.",
        )


@app.patch("/tickets/{ticket_id}/status")
async def patch_ticket_status(ticket_id: str, payload: TicketStatusUpdate):
    """Update ticket status."""
    try:
        updated_ticket = update_ticket_status(
            ticket_id=ticket_id,
            status=payload.status,
        )

        if updated_ticket is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ticket not found: {ticket_id}",
            )

        return JSONResponse(content=updated_ticket)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Failed to update ticket status.")
        raise HTTPException(
            status_code=500,
            detail="Failed to update ticket status.",
        )


@app.get("/orders/{order_id}")
async def get_order(order_id: str):
    """Return one demo order by order_id."""
    try:
        order = get_order_by_id(order_id.upper())

        if order is None:
            raise HTTPException(
                status_code=404,
                detail=f"Order not found: {order_id}",
            )

        return JSONResponse(content=order)

    except HTTPException:
        raise

    except Exception:
        logger.exception("Failed to load order.")
        raise HTTPException(
            status_code=500,
            detail="Failed to load order.",
        )
@app.get("/logs")
async def logs():
    """Return all conversation logs."""
    try:
        all_logs = load_conversation_logs()
        return JSONResponse(
            content={
                "total": len(all_logs),
                "logs": all_logs,
            }
        )

    except Exception:
        logger.exception("Failed to load conversation logs.")
        raise HTTPException(
            status_code=500,
            detail="Failed to load conversation logs.",
        )

@app.get("/health")
def health():
    """Health check endpoint."""
    return JSONResponse(content={"status": "ok"})