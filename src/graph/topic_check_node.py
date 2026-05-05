from functools import lru_cache
from typing import Any, Dict, Literal

from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from src.config import settings
from src.graph.state import AgentState


# Structured output for topic classification
class GradeTopic(BaseModel):
    """Structured output for topic classification."""

    score: Literal["Yes", "No"] = Field(
        description="Whether the question is about customer support."
    )


@lru_cache(maxsize=100)
def classify_topic(question: str, local_llm: bool = True) -> Dict[str, Any]:
    system = """
你是企业智能客服系统的问题路由器，需要判断用户问题是否属于企业客服相关场景。

只要问题属于以下任意一类，就返回 Yes：
1. 用户咨询订单、发货、物流、签收、退款、退货、发票、会员、账号、投诉、商品损坏等问题；
2. 用户咨询产品使用、系统部署、数据库连接、技术支持、服务响应时间等问题；
3. 客服人员或运营人员询问某类问题应该如何处理，例如投诉处理、历史工单处理、异常物流处理、账号冻结处理；
4. 问题需要从企业 FAQ、售后政策、产品文档、历史工单中检索答案。

如果问题明显与企业客服无关，例如闲聊、数学题、写诗、天气、娱乐、与客服业务无关的编程请求，则返回 No。

必须只判断是否属于客服场景。
属于客服场景返回 Yes，不属于返回 No。
"""

    grade_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system),
            ("human", "User question: {question}"),
        ]
    )

    if local_llm:
        llm = ChatOllama(
            model=settings.OLLAMA_MODEL_NAME,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
    else:
        llm = ChatOpenAI(
            model=settings.LLM_MODEL_NAME,
            api_key=settings.OPENAI_API_KEY.get_secret_value(),
        )

    # Use structured output for better results
    structured_llm = llm.with_structured_output(GradeTopic)
    grader_llm = grade_prompt | structured_llm
    result = grader_llm.invoke({"question": question})
    return result


def topic_classifier(state: AgentState):
    """Classify the topic of the question."""
    question = state["question"]
    result = classify_topic(question)
    print(result)

    # Default to "on topic" if confidence is low
    # state["on_topic"] = result.score
    if result.score == "Yes":
        return {"on_topic": "Yes"}
    else:
        return {
            "on_topic": "No",
            "llm_output": "Please ask a question about customer support so I can help you better.",
        }
