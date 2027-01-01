# 系统架构说明（ARCHITECTURE）

本文档用双视角图解 [One-click-travel-agent](README.md) 的整体分层、核心数据流以及单轮对话的执行时序，方便快速理解代码结构与演进方向。

> 核心源码入口：
> - HTTP 服务：[backend/app/server.py](backend/app/server.py)（启动入口：[backend/__main__.py](backend/__main__.py)）
> - Agent 状态图：[backend/app/core/graph.py](backend/app/core/graph.py)
> - 结构化工具与 DSPy 模块：`backend/app/utils/`
> - 离线 Prompt 优化：[training/optimizers/train_travel_intent.py](training/optimizers/train_travel_intent.py)

---

## 1. 系统整体架构图（含离线 DSPy 训练闭环）

全景视图展示了**在线服务链路**（Roam Vue 前端 → FastAPI → LangGraph ReAct 图 → 工具与外部服务）以及**离线优化链路**（`training/` 数据集 → MIPROv2 优化 → 产物 JSON）。

```mermaid
flowchart TB
    subgraph Client["前端与本地会话层 (frontend/)"]
        UI["Roam 旅行界面 (Vue 3 + Vite)<br/>frontend/one-click-frontend"]
        Debug["旧版调试页<br/>frontend/index.html (/debug)"]
        LS[("浏览器 LocalStorage<br/>保存对话历史、TravelIntent、Weather")]
        UI <--> LS
    end

    subgraph API["HTTP 服务层 (backend/app/server.py)"]
        Entry["uvicorn 启动入口<br/>python -m backend"]
        H["GET /health<br/>环境与密钥状态检查"]
        P["POST /api/v1/parse-intent<br/>单步意图解析接口"]
        C["POST /api/v1/chat<br/>多轮规划与连续补充接口"]
        Static["静态资源托管<br/>/ (dist) · /debug · /assets"]
        Entry --> Static
        Entry --> H
        Entry --> P
        Entry --> C
    end

    subgraph Graph["Agent 编排层 (backend/app/core/graph.py)"]
        LLM["LLMManager (init_chat_model)<br/>backend/app/core/__init__.py"]
        Meta["meta_agent 节点<br/>(动态 SystemMessage + 工具绑定)"]
        Cond{"should_continue<br/>是否有 tool_calls?"}
        Tools["ToolNode<br/>(handle_tool_errors=True)"]
        State[("Graph State<br/>messages: add_messages<br/>travel_intent: merge_travel_intent<br/>weather: WeatherReport<br/>next_action: NextActions")]

        Meta --> Cond
        Cond -- "continue" --> Tools
        Tools --> Meta
        Cond -- "end" --> Out["返回最终 AIMessage 与最新 State"]
        LLM -.-> Meta
        State <--> Meta
        State <-- "Command(update=...)" --> Tools
    end

    subgraph Utils["工具与数据提纯层 (backend/app/utils/)"]
        T1["get_TravelIntentReport<br/>(DSPy ChainOfThought)"]
        T2["search_weather_and_parse<br/>(Tavily + DSPy ChainOfThought)"]
        T3["web_search<br/>(Tavily 通用搜索)"]
        T4["recommend_attractions / get_ticket_info<br/>/ book_attraction_ticket<br/>(占位实现，暂禁用)"]
    end

    subgraph External["外部服务"]
        ExtLLM["兼容 OpenAI/DeepSeek API<br/>(LLM_MODEL_NAME / LLM_BASE_URL)"]
        ExtTavily["Tavily Search API<br/>(TAVILY_API_KEY)"]
    end

    subgraph Offline["离线 DSPy 优化闭环 (training/)"]
        Data["intentdata/data0~10.py<br/>标注训练集 / 验证集"]
        Opt["train_travel_intent.py<br/>MIPROv2 + Teacher/Student LM<br/>+ rapidfuzz 模糊 F1 评估"]
        Artifact["training/result/travel_parser.json<br/>(指令 + 3 条 Bootstrapped Demos)"]
        Log["failure_cases.log<br/>低分样本诊断日志"]
        Data --> Opt
        Opt --> Artifact
        Opt --> Log
    end

    UI -- "HTTPS/Proxy /api · /health" --> API
    Debug --> API
    C -- "graph.ainvoke(recursion_limit=20)" --> Meta
    P -- "ainvoke" --> T1
    Tools --> T1
    Tools --> T2
    Tools --> T3
    Tools -. "Prompt 约束暂不调用" .-> T4

    LLM --> ExtLLM
    T2 --> ExtTavily
    T3 --> ExtTavily
    Artifact -. "待对齐路径加载<br/>(当前代码写为 retravel_parser.json)" .-> T1
```

---

## 2. 单轮执行时序与状态流转图

下面展示用户在同一趟旅程里发起**首次规划或连续补充**（例如“预算改为每人 2000，顺便查一下天气”）时，系统内部的消息与状态演进：

```mermaid
sequenceDiagram
    actor User as 用户
    participant UI as Roam 前端 (LocalStorage)
    participant API as FastAPI /api/v1/chat
    participant G as LangGraph (meta_agent)
    participant LLM as LLM (bind_tools)
    participant TN as ToolNode
    participant Intent as get_TravelIntentReport
    participant Weather as search_weather_and_parse
    participant Web as web_search

    User->>UI: 输入自然语言需求/补充条件
    UI->>API: POST /api/v1/chat (user_input, history, travel_intent, weather)
    API->>API: require_llm() 校验配置，组装 HumanMessage/AIMessage
    API->>G: graph.ainvoke(state, recursion_limit=20)

    loop ReAct 推理-行动循环
        G->>G: get_current_turn_tools() 统计本轮已调工具
        G->>G: 构造 SystemMessage（日期、状态快照、天气提示、能力边界）
        G->>LLM: ainvoke([SystemMessage] + messages)
        LLM-->>G: AIMessage (含 tool_calls 或最终文本)

        alt tool_calls 包含 get_TravelIntentReport
            G->>TN: 分发工具调用
            TN->>Intent: query（历史已确认需求 + 本轮修订）
            Intent-->>TN: Command(update={travel_intent, messages: [ToolMessage]})
            TN->>G: merge_travel_intent 增量合并（忽略空值、集合/列表去重）
        else tool_calls 包含 search_weather_and_parse
            G->>TN: 分发工具调用
            TN->>Weather: query（绝对日期 + 地点）
            Weather-->>TN: Command(update={weather, messages: [ToolMessage]})
            TN->>G: 更新 State.weather
        else tool_calls 包含 web_search
            G->>TN: 分发工具调用
            TN->>Web: query + search_depth
            Web-->>TN: 清洗后的搜索摘要 ToolMessage
            TN->>G: add_messages 追加消息
        else 无 tool_calls (should_continue == "end")
            G-->>API: 返回最终 State
        end
    end

    API-->>UI: JSON {reply, travel_intent, weather, messages}
    UI->>UI: 更新页面与本地旅程历史
    UI-->>User: 展示行程方案、预算表与结构化摘要
```

---

## 3. 核心设计模式与状态模型

### 3.1 增量式状态合并（Reducer Pattern）
`backend/app/core/graph.py` 中的 `State` 使用 LangGraph 的 `Annotated` Reducer 管理演进：

| State 字段 | 类型 | 合并策略 | 说明 |
| :--- | :--- | :--- | :--- |
| `messages` | `list[AnyMessage]` | `add_messages` | 追加本轮对话与工具消息 |
| `travel_intent` | `Optional[TravelIntentReport]` | `merge_travel_intent` | 忽略 `None`、`""`、`[]` 避免抹除已确认字段；`set`/`list` 去重合并；`dict` 局部更新；标量字段新值覆盖 |
| `weather` | `Optional[WeatherReport]` | 默认覆盖 | 每次天气查询刷新为最新结构化报告 |
| `next_action` | `NextActions` | 默认覆盖 | 预留的动作意图标志结构 |

### 3.2 指令式状态更新（Command Pattern）
普通工具只返回字符串作为 `ToolMessage`；而 `get_TravelIntentReport` 和 `search_weather_and_parse` 通过返回 `langgraph.types.Command(update=...)`，**同时**更新业务状态（`travel_intent` / `weather`）并回传 `ToolMessage`，将“外部解析逻辑”与“Graph 拓扑”解耦。

### 3.3 动态能力边界提示
在 `model_call` 中，系统会根据环境配置动态拼接 `capability_hint`：
- 景点推荐与票务工具当前仍是占位实现，Prompt 显式禁止模型调用并禁止声称已完成核验/预订。
- 当 `TAVILY_API_KEY` 未配置或仍为占位值时，Prompt 自动禁用联网搜索与实时天气工具，让模型优雅降级为纯常识行程草案。

### 3.4 工具容错
`ToolNode(tools=tools, handle_tool_errors=True)` 会在工具抛异常时把错误转成 `ToolMessage` 交回 `meta_agent`，允许模型修正参数或向用户解释，而不是直接中断整个图执行。

---

## 4. 模块与数据模型速查

| 模块路径 | 职责 | 关键符号 |
| :--- | :--- | :--- |
| `backend/config.py` | Pydantic Settings 读取 `backend/.env` | `Settings`、`settings` |
| `backend/app/core/__init__.py` | 单例初始化聊天模型（支持 `model_provider` 与关闭 thinking 模式） | `LLMManager`、`get_llm` |
| `backend/app/core/graph.py` | 构建并编译 LangGraph ReAct 状态机 | `State`、`merge_travel_intent`、`model_call`、`graph` |
| `backend/app/server.py` | FastAPI 接口、静态托管与环境校验 | `app`、`chat`、`parse_intent`、`health` |
| `backend/app/utils/travel_intent_parser.py` | 旅行意图 Schema 与 DSPy 解析工具 | `Destination`、`TravelIntentReport`、`TravelParserModule`、`get_TravelIntentReport` |
| `backend/app/utils/weather_parser.py` | 天气 Schema、搜索 + DSPy 解析工具 | `WeatherDetail`、`WeatherReport`、`WeatherAgent`、`search_weather_and_parse` |
| `backend/app/utils/web_searcher.py` | Tavily 异步线程池封装与结果清洗 | `SearchInput`、`_execute_web_search`、`web_search` |
| `backend/app/utils/attraction_recommendation.py` | 景点推荐与门票工具（当前为模拟/占位实现） | `recommend_attractions`、`get_ticket_info`、`book_attraction_ticket` |
| `training/optimizers/train_travel_intent.py` | MIPROv2 优化与模糊 F1 指标评估 | `travel_intent_metric`、`file_logging_metric` |
| `frontend/one-click-frontend/` | Roam Vue 3 前端，代理 `/api` 与 `/health` 到 8000 端口 | `App.vue`、`AppIcon.vue`、`DestinationArt.vue` |

---

## 5. 依赖与运行架构（uv）

项目统一使用 **`uv`** 管理 Python 依赖（`pyproject.toml` + `uv.lock` 为唯一数据源，不再维护 `requirements.txt`）：

- **运行时依赖**（`[project.dependencies]`）：`fastapi`、`uvicorn`、`langchain==1.2.13`、`langchain-core`、`langchain-deepseek`、`langgraph==1.1.3`、`langgraph-prebuilt==1.0.8`（锁定以规避 `1.0.10` 的 `ServerInfo` 导入不兼容问题）、`pydantic`、`pydantic-settings`、`python-dotenv`、`tavily-python`、`dspy`。
- **训练依赖组**（`[dependency-groups.training]`）：`rapidfuzz`。
- **开发/测试依赖组**（`[dependency-groups.dev]`）：`pytest`、`pytest-asyncio` 并通过 `include-group` 引入 `training`（供 `tests/test_travel_metric.py` 使用）。
- **容器与 CI**：[Dockerfile](Dockerfile) 通过 `ghcr.io/astral-sh/uv` 执行 `uv sync --frozen --no-install-project`，将 `.venv/bin` 加入 `PATH`；[tests.yml](.github/workflows/tests.yml) 在容器内通过 `uv run --no-sync pytest -p no:cacheprovider` 运行测试。

---

## 6. 已知待完善点（源码现状）

1. `travel_intent_parser.py` 当前调用 `parser.load("training/result/retravel_parser.json")`，而仓库实际产物文件为 `training/result/travel_parser.json`。
2. `weather_parser.py` 中的 `WeatherAgent.forward` 为 `async def`，但 `search_weather_and_parse` 内同步调用了 `parser(query=query)` 且尚未提交 `training/result/weather_parser.json`。
3. `training/optimizers/teachers/travel_intent_teacher.py` 的输出路径仍为旧目录 `train/result/teacher_traces.json`。
4. 服务端尚未接入 LangGraph Checkpointer（如 Redis / Postgres），多轮上下文目前由浏览器 LocalStorage 保存并随每次 `/api/v1/chat` 请求回传。
5. `Dockerfile` 目前只构建后端镜像，尚未包含 `frontend/one-click-frontend` 的 Node.js 构建阶段。
