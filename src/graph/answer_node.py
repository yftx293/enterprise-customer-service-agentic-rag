from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from src.config import settings
from src.graph.state import AgentState


def generate_answer(question: str, context: list, local_llm: bool = True):
    """
    Generate answer to the question based on the context.
    """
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
    template = """
你是企业智能客服助手。请严格基于下面的知识库内容回答用户问题，不要编造知识库中没有的信息。

回答要求：
1. 使用自然、礼貌、简洁的中文客服语气。
2. 不要逐字照抄知识库原文，可以在不改变事实的前提下重新组织表达。
3. 如果问题涉及退款、物流异常、投诉、技术故障、账号安全，请提醒用户提供必要信息，并说明可能会创建工单。
4. 如果知识库内容不足以回答，请说明需要转人工客服进一步处理。
5. 最终只输出给用户看的回答，不要输出推理过程，不要输出 JSON，不要输出“根据知识库”等说明。

知识库内容：
{context}

用户问题：
{question}
"""

    prompt = ChatPromptTemplate.from_template(template=template)
    formatted_prompt = prompt.format(question=question, context=context)

    chain = prompt | llm | StrOutputParser()
    result = chain.invoke({"question": question, "context": context})
    return result, formatted_prompt


def answer_node(state: AgentState):
    """Generate answer node"""
    question = state["question"]
    context = state["documents"]
    answer, prompt = generate_answer(question, context)
    return {"llm_output": answer, "prompt": prompt}
