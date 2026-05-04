\# 企业智能客服 Agentic RAG 系统开发记录



\## 当前阶段

已完成原始项目跑通。



\## 已完成内容

1\. 创建 conda 环境 cs-agent。

2\. 克隆 customer-support-agentic-rag。

3\. 修复 langchain.globals 导入错误，改为 langchain\_core.globals。

4\. 创建本地中文客服数据集 data/customer\_care\_emails.csv。

5\. 成功生成 FAISS 索引。

6\. 成功启动 FastAPI 服务。

7\. /health 接口正常。

8\. /answer 接口可以返回结果。

9\. 当前模型准备切换为 qwen2.5:7b-instruct。



\## 下一步

1\. 扩充中文企业客服知识库。

2\. 重新生成 FAISS 索引。

3\. 测试中文客服问答效果。

4\. 阅读并梳理 LangGraph 工作流。

5\. 增加工单生成模块。

