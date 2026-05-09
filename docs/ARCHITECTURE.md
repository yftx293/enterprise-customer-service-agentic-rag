# 项目架构说明：企业智能客服 Agentic RAG 系统

## 1. 项目定位

本项目是一个面向企业客服场景的 Agentic RAG 后端系统。它不是单纯的知识库问答 Demo，而是围绕企业客服业务流程构建：用户问题进入系统后，系统会进行输入校验、客服主题识别、知识库检索、订单工具调用、客服回答生成、工单创建、对话日志记录和自动化评测。

当前版本定位为基础版，但已经具备后续升级为“多 Agent + 多 RAG + 工具调用 + 可观测评测”的架构基础。

---

## 2. 总体架构

```text
用户请求
  ↓
FastAPI API 层
  ↓
LangGraph Agentic RAG 工作流
  ├── 输入安全检查
  ├── Token 限制检查
  ├── 毒性检查
  ├── 客服主题分类
  ├── FAISS 知识库检索
  ├── 文档相关性评分
  ├── 中文客服回答生成
  └── 输出校验
  ↓
业务服务层 services
  ├── Source Router
  ├── Source-aware fallback retrieval
  ├── 订单查询工具
  ├── 工单服务
  ├── 引用来源格式化
  ├── 回答增强
  └── 对话日志记录
  ↓
数据层
  ├── 多来源知识库 CSV
  ├── FAISS 向量索引
  ├── SQLite 订单数据库
  ├── JSONL 工单记录
  ├── JSONL 对话日志
  └── 评测集与评测结果
```

---

## 3. 请求处理链路

以 `/chat` 接口为例：

```text
1. 用户提交问题
   ↓
2. FastAPI 接收 Question 请求体
   ↓
3. 调用 LangGraph workflow.invoke()
   ↓
4. Graph 内部完成：
   - prompt injection 检查
   - token limit 检查
   - toxicity 检查
   - topic classifier 判断是否为客服场景
   - retriever 从 FAISS 检索文档
   - docs grader 过滤不相关文档
   - answer node 生成中文客服回答
   - answer checker 执行输出校验
   ↓
5. API 层执行企业业务增强：
   - route_source_type 判断偏好知识源
   - ensure_preferred_source_document 进行来源兜底检索
   - get_order_from_question 提取订单号并查询 SQLite
   - enrich_answer_with_order_info 将订单状态注入回答
   - build_ticket 判断是否需要生成工单
   - save_ticket 保存工单
   - build_references 格式化引用来源
   - save_conversation_log 保存对话日志
   ↓
6. 返回结构化 JSON
```

---

## 4. LangGraph 工作流层

对应目录：`src/graph/`

| 文件 | 作用 |
|---|---|
| `graph.py` | 构建整体 LangGraph 工作流 |
| `state.py` | 定义图状态字段，如 question、documents、llm_output、status 等 |
| `question_check_node.py` | 输入检查结果汇总，判断问题是否通过校验 |
| `topic_check_node.py` | 判断问题是否属于企业客服场景 |
| `retriever_node.py` | 从 FAISS 索引中检索候选知识文档 |
| `docs_grader_node.py` | 判断检索文档是否与问题相关 |
| `answer_node.py` | 基于上下文生成中文客服回答 |
| `answer_check_node.py` | 对输出语言、相关性、情绪等进行检查 |
| `utils.py` | 加载 FAISS 索引等工具函数 |

工作流体现了 Agentic RAG 的核心思想：不是一次简单检索 + 生成，而是经过多阶段校验、路由、检索、评分和输出检查。

---

## 5. API 层

对应文件：`src/api/main.py`

| 接口 | 作用 |
|---|---|
| `GET /` | 返回静态前端页面 |
| `POST /answer` | 返回完整 LangGraph state，主要用于调试 |
| `POST /chat` | 面向客服业务的正式接口，返回回答、工单、引用、订单信息和日志 ID |
| `GET /tickets` | 查看所有工单 |
| `GET /tickets/{ticket_id}` | 查看单个工单 |
| `PATCH /tickets/{ticket_id}/status` | 更新工单状态 |
| `GET /orders/{order_id}` | 查询订单信息 |
| `GET /logs` | 查看对话日志 |
| `GET /health` | 健康检查 |

`/chat` 是当前最核心的业务接口。

---

## 6. 业务服务层

对应目录：`src/services/`

### 6.1 订单服务：`order_service.py`

用于模拟企业订单系统，支持：

- 从用户问题中提取订单号，例如 `ORD10001`
- 查询 SQLite 订单库
- 返回订单状态、物流状态、商品、金额等信息

后续可以升级为 MySQL / PostgreSQL / ERP / CRM / MCP 工具。

### 6.2 工单服务：`ticket_service.py`

用于根据用户问题和回答生成工单：

- 根据关键词识别工单类别
- 生成工单 ID
- 判断优先级
- 保存到 `data/tickets.jsonl`
- 支持工单查询和状态更新

当前状态包括：

```text
open / processing / resolved / closed
```

### 6.3 引用服务：`reference_service.py`

用于将检索文档转换为前端友好的引用结构：

```json
{
  "source_id": "kb-1",
  "source_type": "policy",
  "matched_question": "退款多久到账？",
  "confidence": "high"
}
```

### 6.4 Source Router：`source_router_service.py`

通过规则判断问题更可能属于哪个知识源：

- `faq`
- `policy`
- `product_doc`
- `historical_ticket`

后续可升级为 LLM Router 或 LangGraph Router Node。

### 6.5 Source-aware fallback：`knowledge_base_service.py`

当向量检索没有返回目标来源文档时，从原始 CSV 知识库中按 `source_type` 进行兜底检索。

这个模块是当前 Multi-RAG 基础版的关键增强点。

### 6.6 回答增强服务：`response_service.py`

当用户问题中包含订单号时，将订单状态拼接进最终回答中，例如：

```text
我查询到您的订单 ORD10001 当前状态为“已付款，待发货”。当前物流状态为“仓库处理中，超过48小时未发货”。
```

### 6.7 对话日志服务：`conversation_log_service.py`

每次 `/chat` 调用保存：

- log_id
- question
- answer
- source_types
- ticket_id
- order_id
- debug 信息
- created_at

后续可以迁移到 SQLite/PostgreSQL，或接入 Langfuse/LangSmith。

---

## 7. 数据层

### 7.1 多来源知识库

文件：`data/kb/customer_knowledge_base.csv`

字段：

```text
source_type,instruction,response
```

当前 source_type 包括：

```text
faq
policy
product_doc
historical_ticket
```

### 7.2 FAISS 索引

路径：

```text
data/indexes/faiss_index.faiss/
```

构建脚本：

```cmd
python -m src.indexing.preprocess
```

### 7.3 订单数据库

路径：

```text
data/orders.db
```

初始化脚本：

```cmd
python scripts/init_orders_db.py
```

### 7.4 工单记录

路径：

```text
data/tickets.jsonl
```

### 7.5 对话日志

路径：

```text
data/conversation_logs.jsonl
```

### 7.6 评测集与评测结果

评测集：

```text
data/evals/customer_support_eval_cases.jsonl
```

评测结果：

```text
evaluation_results/chat_eval_results.json
evaluation_results/chat_eval_summary.json
evaluation_results/chat_eval_results.csv
```

---

## 8. 评测指标

评测脚本：`scripts/evaluate_chat_api.py`

当前统计指标：

| 指标 | 含义 |
|---|---|
| `topic_accuracy` | 客服主题识别准确率 |
| `source_type_hit_rate` | Multi-RAG 来源类型命中率 |
| `ticket_generation_accuracy` | 是否正确生成工单 |
| `ticket_category_accuracy` | 工单分类是否正确 |
| `order_lookup_accuracy` | 订单号识别与订单查询是否正确 |
| `average_latency_ms` | 平均响应时间 |

当前示例评测结果：

```json
{
  "total_cases": 6,
  "topic_accuracy": 1.0,
  "source_type_hit_rate": 1.0,
  "ticket_generation_accuracy": 1.0,
  "ticket_category_accuracy": 1.0,
  "order_lookup_accuracy": 1.0,
  "average_latency_ms": 6835.7
}
```

---

## 9. 当前基础版能力边界

当前版本主要是本地 Demo / 简历项目基础版，仍有以下边界：

1. 工单和日志使用 JSONL 文件保存，不适合高并发生产环境。
2. 订单数据库使用 SQLite 模拟，不是真实企业订单系统。
3. Source Router 是规则实现，不是 LLM Router。
4. Multi-RAG 当前是单 FAISS 索引 + source_type metadata + fallback retrieval，还不是严格的多向量库架构。
5. 暂未接入用户认证、权限控制和限流。
6. 暂未接入 Langfuse / LangSmith 可观测平台。
7. 暂未加入前端页面。

这些边界也是后续进阶版的升级方向。

---

## 10. 后续进阶版架构建议

```text
用户
 ↓
FastAPI / Web 前端
 ↓
Supervisor Agent
 ├── Intent Router Agent
 ├── FAQ RAG Agent
 ├── Policy RAG Agent
 ├── Product Doc RAG Agent
 ├── Historical Ticket RAG Agent
 ├── SQL / Order Tool Agent
 ├── Ticket Writer Agent
 ├── Compliance Agent
 └── Evaluator Agent
 ↓
工具层
 ├── Order Tool
 ├── Ticket Tool
 ├── Knowledge Retrieval Tool
 └── Human Review Tool
 ↓
数据层
 ├── Qdrant / pgvector
 ├── PostgreSQL
 ├── Redis Cache
 └── Langfuse / LangSmith Trace
```

优先升级顺序建议：

1. 将 JSONL 迁移到 SQLite/PostgreSQL。
2. 增加前端页面。
3. 将 Source Router 接入 LangGraph。
4. 将单索引改为多索引 Multi-RAG。
5. 接入 Langfuse/LangSmith。
6. 加入 Docker Compose。
7. 加入 MCP 工具封装。
8. 加入 Human-in-the-loop。

