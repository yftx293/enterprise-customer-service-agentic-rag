# 企业智能客服 Agentic RAG 系统

基于 **Python + FastAPI + LangGraph + LangChain + FAISS + Ollama + SQLite** 构建的企业智能客服后端系统。项目从开源 `customer-support-agentic-rag` 改造而来，当前已完成中文企业客服场景适配，支持多来源知识库检索、订单查询工具调用、自动工单生成、工单状态流转、对话日志记录与轻量评测。

本项目不是简单的聊天机器人，而是一个面向企业客服业务流程的 **Agentic RAG 应用雏形**：用户提出问题后，系统会进行输入校验、客服主题识别、知识库检索、回答生成、引用来源返回、订单信息查询、工单创建和日志记录。

---

## 1. 项目亮点

- **中文企业客服场景改造**：将原始英文客服 RAG Demo 改造成中文电商 / SaaS 客服场景。
- **LangGraph 工作流编排**：使用 LangGraph 编排输入校验、主题识别、RAG 检索、文档相关性判断、回答生成和输出校验。
- **Multi-RAG 基础能力**：知识库包含 `faq`、`policy`、`product_doc`、`historical_ticket` 四类来源，并在返回结果中展示 `source_type`。
- **Source-aware fallback retrieval**：当向量检索未命中目标知识源时，根据问题路由结果从 CSV 知识库中补充目标来源文档，提高来源命中率。
- **订单查询工具调用**：使用 SQLite 模拟企业订单系统，支持通过订单号查询订单状态、物流状态、商品名称和金额。
- **自动工单系统**：根据退款、投诉、物流、技术支持、账号安全等关键词自动生成工单，包含工单 ID、分类、优先级、状态和处理建议。
- **工单流转接口**：支持查看工单列表、查看单个工单、更新工单状态。
- **对话日志记录**：保存每次 `/chat` 调用的问题、答案、引用来源、订单信息、工单信息和调试状态。
- **自动化评测脚本**：提供评测集和脚本，统计主题判断准确率、来源命中率、工单生成准确率、工单分类准确率、订单查询准确率和平均响应时延。

当前评测结果示例：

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

## 2. 技术栈

| 模块 | 技术 |
|---|---|
| 后端 API | FastAPI, Uvicorn |
| Agent / 工作流 | LangGraph, LangChain |
| 向量检索 | FAISS |
| Embedding | sentence-transformers/all-MiniLM-L6-v2 |
| 本地大模型 | Ollama, qwen2.5:7b-instruct |
| 结构化数据 | SQLite |
| 数据处理 | Polars |
| 配置管理 | python-dotenv, pydantic-settings |
| 业务持久化 | JSONL, SQLite |
| 评测 | Python 脚本 + JSON/CSV 结果 |

---

## 3. 当前系统架构

```text
用户 / 前端 / curl
   ↓
FastAPI API 层
   ├── POST /chat
   ├── POST /answer
   ├── GET /tickets
   ├── GET /tickets/{ticket_id}
   ├── PATCH /tickets/{ticket_id}/status
   ├── GET /orders/{order_id}
   ├── GET /logs
   └── GET /health
   ↓
LangGraph Agentic RAG 工作流
   ├── 输入安全检查
   ├── Token 长度检查
   ├── 毒性检查
   ├── 客服主题识别
   ├── FAISS 多来源知识库检索
   ├── 文档相关性评分
   ├── 中文客服回答生成
   └── 输出质量检查
   ↓
业务服务层 services/
   ├── order_service.py              # SQLite 订单查询工具
   ├── ticket_service.py             # 工单生成、保存、查询、状态更新
   ├── reference_service.py          # 引用来源格式化
   ├── source_router_service.py      # 多知识源轻量路由
   ├── knowledge_base_service.py     # source-aware fallback retrieval
   ├── response_service.py           # 将订单信息注入客服回答
   └── conversation_log_service.py   # 对话日志记录
   ↓
数据层 data/
   ├── kb/customer_knowledge_base.csv
   ├── orders.db
   ├── tickets.jsonl
   ├── conversation_logs.jsonl
   ├── evals/customer_support_eval_cases.jsonl
   └── indexes/faiss_index.faiss/
```

---

## 4. 项目目录说明

```text
customer-support-agentic-rag/
├── data/
│   ├── kb/
│   │   └── customer_knowledge_base.csv      # 多来源客服知识库
│   ├── evals/
│   │   └── customer_support_eval_cases.jsonl # 评测集
│   ├── indexes/
│   │   └── faiss_index.faiss/               # FAISS 索引
│   ├── orders.db                            # SQLite 示例订单库
│   ├── tickets.jsonl                        # 工单记录
│   └── conversation_logs.jsonl              # 对话日志
├── docs/
│   ├── project_progress.md
│   ├── ARCHITECTURE.md
│   └── RESUME_DESCRIPTION.md
├── evaluation_results/
│   ├── chat_eval_results.json
│   ├── chat_eval_results.csv
│   └── chat_eval_summary.json
├── scripts/
│   ├── init_orders_db.py                    # 初始化订单数据库
│   └── evaluate_chat_api.py                 # 自动化评测脚本
├── src/
│   ├── api/
│   │   └── main.py                          # FastAPI 入口
│   ├── graph/                               # LangGraph 节点与工作流
│   ├── indexing/
│   │   └── preprocess.py                    # 知识库预处理与索引构建
│   ├── services/                            # 企业业务服务层
│   └── config.py                            # 配置文件
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

## 5. 环境准备

建议使用 Windows CMD / Anaconda Prompt。

### 5.1 创建 Conda 环境

```cmd
conda create -n cs-agent python=3.11 -y
conda activate cs-agent
```

### 5.2 安装依赖

```cmd
cd /d D:\agent\enterprise-cs-agent\customer-support-agentic-rag
python -m pip install --upgrade pip
pip install -r requirements.txt
```

如下载慢，可使用清华源：

```cmd
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 5.3 安装并准备 Ollama 模型

本项目默认使用本地 Ollama 模型：

```cmd
ollama pull qwen2.5:7b-instruct
ollama run qwen2.5:7b-instruct
```

测试正常后输入 `/bye` 退出模型对话。

### 5.4 配置 `.env`

在项目根目录创建 `.env`：

```env
OPENAI_API_KEY=
LANGCHAIN_API_KEY=
LANGCHAIN_TRACING_V2=false
LANGCHAIN_PROJECT=
DATA_URL=data/kb/customer_knowledge_base.csv
OLLAMA_MODEL_NAME=qwen2.5:7b-instruct
DEBUG=false
```

注意：`.env` 通常不应提交到 GitHub。建议将配置模板写入 `.env.example`。

---

## 6. 数据初始化

### 6.1 初始化 SQLite 订单库

```cmd
python scripts\init_orders_db.py
```

生成：

```text
data/orders.db
```

示例订单号：

```text
ORD10001
ORD10002
ORD10003
ORD10004
```

### 6.2 构建 FAISS 知识库索引

如果是首次运行，直接执行：

```cmd
python -m src.indexing.preprocess
```

如果修改了 `data/kb/customer_knowledge_base.csv`，建议删除旧索引后重建：

```cmd
rmdir /s /q data\indexes\faiss_index.faiss
python -m src.indexing.preprocess
```

---

## 7. 启动服务

```cmd
uvicorn src.api.main:app --reload
```

看到以下输出说明启动成功：

```text
Application startup complete.
```

浏览器访问：

```text
http://127.0.0.1:8000/docs
```

---

## 8. API 使用示例

### 8.1 健康检查

```cmd
curl http://127.0.0.1:8000/health
```

返回：

```json
{"status":"ok"}
```

### 8.2 企业客服问答

```cmd
curl -X POST "http://127.0.0.1:8000/chat" -H "Content-Type: application/json" -d "{\"question\":\"退款多久到账？\"}"
```

返回内容包含：

```json
{
  "answer": "退款审核通过后，一般会在1到7个工作日内退回到您的原支付渠道...",
  "need_ticket": true,
  "ticket": {
    "ticket_id": "TKT-XXXXXXXX",
    "category": "售后退款",
    "priority": "中"
  },
  "references": [
    {
      "source_type": "policy",
      "matched_question": "退款多久到账？"
    }
  ]
}
```

### 8.3 订单查询增强问答

```cmd
curl -X POST "http://127.0.0.1:8000/chat" -H "Content-Type: application/json" -d "{\"question\":\"我的订单ORD10001三天没有发货怎么办？\"}"
```

返回结果会带有 `order_info`：

```json
{
  "order_info": {
    "order_id": "ORD10001",
    "order_status": "已付款，待发货",
    "logistics_status": "仓库处理中，超过48小时未发货"
  }
}
```

### 8.4 查看订单

```cmd
curl http://127.0.0.1:8000/orders/ORD10001
```

### 8.5 查看工单列表

```cmd
curl http://127.0.0.1:8000/tickets
```

### 8.6 查看单个工单

```cmd
curl http://127.0.0.1:8000/tickets/TKT-XXXXXXXX
```

### 8.7 更新工单状态

```cmd
curl -X PATCH "http://127.0.0.1:8000/tickets/TKT-XXXXXXXX/status" -H "Content-Type: application/json" -d "{\"status\":\"processing\"}"
```

支持状态：

```text
open / processing / resolved / closed
```

### 8.8 查看对话日志

```cmd
curl http://127.0.0.1:8000/logs
```

### 8.9 调试接口

```cmd
curl -X POST "http://127.0.0.1:8000/answer" -H "Content-Type: application/json" -d "{\"question\":\"退款多久到账？\"}"
```

`/answer` 会返回完整 LangGraph state，适合调试；正式业务建议使用 `/chat`。

---

## 9. 自动化评测

先确保 API 服务已经启动，然后运行：

```cmd
python scripts\evaluate_chat_api.py
```

输出示例：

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

评测结果会写入：

```text
evaluation_results/chat_eval_results.json
evaluation_results/chat_eval_results.csv
evaluation_results/chat_eval_summary.json
```

---

## 10. 当前已完成功能清单

- [x] 原项目本地跑通
- [x] 修复 LangChain `set_debug` 导入兼容问题
- [x] 切换 Ollama 模型为 `qwen2.5:7b-instruct`
- [x] 中文企业客服知识库
- [x] 中文客服回答 Prompt
- [x] 输入检查误判修复
- [x] 主题分类器中文化
- [x] Multi-RAG 来源 metadata
- [x] Source Router
- [x] Source-aware fallback retrieval
- [x] `/chat` 企业客服接口
- [x] 自动工单生成
- [x] 工单 JSONL 持久化
- [x] 工单查询与状态更新接口
- [x] SQLite 订单查询工具
- [x] 订单信息注入客服回复
- [x] 对话日志记录
- [x] 自动化评测脚本

---

## 11. 后续可升级方向

1. 将 JSONL 工单和对话日志迁移到 SQLite / PostgreSQL。
2. 将 rule-based source router 升级为 LangGraph Router Node 或 LLM Router。
3. 将单 FAISS 索引升级为多向量库：FAQ、Policy、Product Doc、Historical Ticket 分库检索。
4. 引入 Qdrant / pgvector 替代本地 FAISS，提升工程化能力。
5. 接入 Langfuse / LangSmith 进行可观测追踪和评测。
6. 引入 MCP Server，将订单查询、工单创建、知识库检索封装为标准化工具。
7. 增加 Human-in-the-loop 人工审核流程。
8. 增加前端页面，例如 Streamlit 或 React。
9. 使用 Docker Compose 完整部署 API、向量库、数据库和观测服务。

---

## 12. 简历一句话

基于 FastAPI、LangGraph、LangChain、FAISS、Ollama 和 SQLite 构建企业智能客服 Agentic RAG 系统，实现多来源知识库检索、订单工具调用、自动工单生成、工单状态流转、对话日志记录与自动化评测，评测集上主题识别、来源命中、工单分类和订单查询等核心指标达到 1.0。
