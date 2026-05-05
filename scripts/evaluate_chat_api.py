"""
Evaluate the /chat endpoint for the enterprise customer support agent.

Metrics:
1. Topic classification accuracy
2. RAG source_type hit rate
3. Ticket generation accuracy
4. Ticket category accuracy
5. Order lookup accuracy

Before running this script, start the API server:

    uvicorn src.api.main:app --reload
"""

import csv
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


API_URL = "http://127.0.0.1:8000/chat"
EVAL_CASES_PATH = Path("data/evals/customer_support_eval_cases.jsonl")
RESULT_DIR = Path("evaluation_results")
DETAIL_RESULT_PATH = RESULT_DIR / "chat_eval_results.json"
SUMMARY_RESULT_PATH = RESULT_DIR / "chat_eval_summary.json"
CSV_RESULT_PATH = RESULT_DIR / "chat_eval_results.csv"


def load_eval_cases(path: Path) -> list[dict[str, Any]]:
    """Load JSONL evaluation cases."""

    cases = []

    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue

            cases.append(json.loads(line))

    return cases


def call_chat_api(question: str) -> tuple[dict[str, Any], float]:
    """Call the /chat endpoint and return response with latency."""

    payload = json.dumps({"question": question}, ensure_ascii=False).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    start_time = time.perf_counter()

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            response_body = response.read().decode("utf-8")
            latency_ms = (time.perf_counter() - start_time) * 1000
            return json.loads(response_body), latency_ms

    except urllib.error.HTTPError as error:
        latency_ms = (time.perf_counter() - start_time) * 1000
        error_body = error.read().decode("utf-8", errors="ignore")
        return {
            "error": f"HTTPError {error.code}",
            "error_body": error_body,
        }, latency_ms

    except Exception as error:
        latency_ms = (time.perf_counter() - start_time) * 1000
        return {
            "error": str(error),
        }, latency_ms


def get_first_source_type(response: dict[str, Any]) -> str | None:
    """Get the first retrieved reference source_type."""

    references = response.get("references") or []

    if not references:
        return None

    return references[0].get("source_type")


def get_ticket_category(response: dict[str, Any]) -> str | None:
    """Get ticket category from response."""

    ticket = response.get("ticket")

    if not ticket:
        return None

    return ticket.get("category")


def get_order_id(response: dict[str, Any]) -> str | None:
    """Get order id from response order_info."""

    order_info = response.get("order_info")

    if not order_info:
        return None

    return order_info.get("order_id")


def evaluate_one_case(case: dict[str, Any]) -> dict[str, Any]:
    """Evaluate one test case."""

    response, latency_ms = call_chat_api(case["question"])

    actual_on_topic = (response.get("debug") or {}).get("on_topic")
    actual_source_type = get_first_source_type(response)
    actual_need_ticket = response.get("need_ticket")
    actual_ticket_category = get_ticket_category(response)
    actual_order_id = get_order_id(response)

    topic_hit = actual_on_topic == case.get("expected_on_topic")
    source_hit = actual_source_type == case.get("expected_source_type")
    ticket_hit = actual_need_ticket == case.get("expected_need_ticket")
    ticket_category_hit = actual_ticket_category == case.get("expected_ticket_category")
    order_hit = actual_order_id == case.get("expected_order_id")

    return {
        "case_id": case["case_id"],
        "question": case["question"],
        "latency_ms": round(latency_ms, 2),
        "expected_on_topic": case.get("expected_on_topic"),
        "actual_on_topic": actual_on_topic,
        "topic_hit": topic_hit,
        "expected_source_type": case.get("expected_source_type"),
        "actual_source_type": actual_source_type,
        "source_hit": source_hit,
        "expected_need_ticket": case.get("expected_need_ticket"),
        "actual_need_ticket": actual_need_ticket,
        "ticket_hit": ticket_hit,
        "expected_ticket_category": case.get("expected_ticket_category"),
        "actual_ticket_category": actual_ticket_category,
        "ticket_category_hit": ticket_category_hit,
        "expected_order_id": case.get("expected_order_id"),
        "actual_order_id": actual_order_id,
        "order_hit": order_hit,
        "answer": response.get("answer"),
        "error": response.get("error"),
    }


def calculate_rate(results: list[dict[str, Any]], key: str) -> float:
    """Calculate hit rate for a boolean result key."""

    if not results:
        return 0.0

    hit_count = sum(1 for item in results if item.get(key) is True)
    return round(hit_count / len(results), 4)


def save_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Save detailed and summary evaluation results."""

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    summary = {
        "total_cases": len(results),
        "topic_accuracy": calculate_rate(results, "topic_hit"),
        "source_type_hit_rate": calculate_rate(results, "source_hit"),
        "ticket_generation_accuracy": calculate_rate(results, "ticket_hit"),
        "ticket_category_accuracy": calculate_rate(results, "ticket_category_hit"),
        "order_lookup_accuracy": calculate_rate(results, "order_hit"),
        "average_latency_ms": round(
            sum(item["latency_ms"] for item in results) / len(results),
            2,
        ) if results else 0.0,
    }

    DETAIL_RESULT_PATH.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    SUMMARY_RESULT_PATH.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    with CSV_RESULT_PATH.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    return summary


def main() -> None:
    """Run evaluation."""

    cases = load_eval_cases(EVAL_CASES_PATH)
    results = []

    for case in cases:
        print(f"Evaluating {case['case_id']}: {case['question']}")
        result = evaluate_one_case(case)
        results.append(result)

    summary = save_results(results)

    print("\nEvaluation summary:")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nDetailed results saved to: {DETAIL_RESULT_PATH}")
    print(f"Summary saved to: {SUMMARY_RESULT_PATH}")
    print(f"CSV saved to: {CSV_RESULT_PATH}")


if __name__ == "__main__":
    main()