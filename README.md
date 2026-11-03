# 一键出行智能体系统（One-click-travel-agent）

> 这是一个基于 LangGraph 架构开发的智能旅行规划 Agent。项目核心是通过 ReAct (Reasoning and Acting) 模式，实现自然语言到结构化行程意图的端到端提取与自动化行程规划编排。

## 核心特性
- **ReAct** 循环架构：利用 LangGraph 显式构建推理-行动循环，相比于线性的 langChain，具备更强的逻辑容错与自我修正能力。

- 强类型状态管理：集成 Pydantic 进行 State 定义，通过自定义函数实现旅行意图（`TravelIntent`）的增量式合并，确保长对话链路中数据的一致性。

- 指令式状态更新 (Command Pattern)：工具节点通过返回 `Command` 对象直接操作 Graph 状态，实现了业务逻辑执行与状态演进的解耦。

- 数据提纯流水线：内置“搜索-解析-结构化”管道，能将非结构化的互联网搜索碎片提炼为强类型的 `WeatherReport` 和 `TravelIntentReport`。

- **漫游旅行界面**：Vue 响应式页面，支持旅行灵感、结构化需求摘要、行程展示、预算表、复制结果和本机历史记录。

- **连续补充**：在结果下方补充城市、日期、人数、预算或偏好。浏览器保存该旅程的对话与状态，并随请求传给后端，更新已有行程；刷新后可从历史记录继续。

你可以从 **`backend/app/core/graph.py`** 开始阅读源码，了解更多项目架构相关信息。

## 技术栈
- 框架: **LangChain / LangGraph**

- 测试模型: **deepseek v3.2**

- 数据源: **Tavily Search API**

- 校验: **Pydantic v2.10.0**

- 异步: **Asyncio v1.3.0**

阅读 **`requirements.txt`** 查看相关技术栈。

## 快速开始
### 1. 环境准备

需要 Python 3.12 或以上，以及 Node.js 20.19+ 或 22.12+。

```bash
git clone https://github.com/haozheng-zhang/One-click-travel-agent.git
cd One-click-travel-agent
python -m venv .venv
source .venv/bin/activate # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
### 2. 配置环境变量
创建 `backend/.env` 文件（该文件被 Git 忽略，请勿提交密钥）：
```bash
cp backend/.env.example backend/.env
# Windows PowerShell: Copy-Item backend/.env.example backend/.env
```
打开`backend/.env`文件，填入你的API_KEY等信息：
```bash
LLM_API_KEY=your_llm_api_key_here
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL_NAME=deepseek-chat
LLM_PROVIDER=deepseek

TAVILY_API_KEY=your_key_here
```
`TAVILY_API_KEY` 用于实时搜索和天气；未配置时仍可生成行程草案。`TEACH_*` 仅在运行 DSPy 优化时需要。修改配置后重启后端。

### 3. 构建前端并启动

```bash
cd frontend/one-click-frontend
npm ci
npm run build
cd ../..
python -m backend
```

- 旅行规划界面：http://127.0.0.1:8000/
- API 文档：http://127.0.0.1:8000/docs
- 原调试页面：http://127.0.0.1:8000/debug

开发前端时，可在 `frontend/one-click-frontend` 运行 `npm run dev`，打开 http://127.0.0.1:5173/。开发服务器将 API 请求代理到本机 8000 端口，后端需同时运行。前端改动后重新构建，再刷新 8000 端口页面即可查看。

### 4. 运行离线测试

```bash
python -m pytest tests/test_local_api.py tests/test_attraction_recommendation.py tests/test_travel_metric.py -q
```

以上 20 项测试使用模型替身或模拟数据，不消耗 API 额度，涵盖接口、工具循环、连续补充、旅程隔离和评分逻辑。真实模型与搜索调用需要有效密钥；原有部分测试仍需按当前工具接口更新。

## 当前进度
- 已提供 FastAPI 启动入口、Vue 界面和携带上下文的连续补充。
- 会话数据保存在浏览器，尚未接入服务端持久化或 LangGraph checkpointer；不同浏览器不共享历史。
- 景点推荐和票务工具的底层接口仍是占位实现，不能完成真实查询或预订。
- DSPy 优化脚本与结果尚未接入主 Graph。
- Docker 配置尚未包含前端构建步骤。

>更新:  `2026-11-03`
