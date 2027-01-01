# 一键出行智能体系统（One-click-travel-agent）

> 基于 **LangGraph + DSPy + FastAPI + Vue 3** 的智能旅行规划 Agent。通过 ReAct（Reasoning and Acting）循环与增量式状态合并，实现自然语言到结构化旅行意图的提取、实时搜索/天气整合以及多轮连续追问规划。

📐 想先看懂整体分层、离线 DSPy 闭环与单轮执行时序？请直接阅读 **[ARCHITECTURE.md](ARCHITECTURE.md)**（含双视角 Mermaid 架构图与时序图）。

---

## 核心特性

- **LangGraph ReAct 循环架构**：在 [backend/app/core/graph.py](backend/app/core/graph.py) 中显式编排 `meta_agent` ↔ `ToolNode(handle_tool_errors=True)` 推理-行动循环，支持工具报错回传模型自我修正。
- **增量式强类型状态管理**：基于 Pydantic 定义 `TravelIntentReport` 与 `WeatherReport`，通过自定义 Reducer `merge_travel_intent` 过滤空默认值并去重合并集合/列表字段，保证多轮补充信息时不丢失已确认需求。
- **指令式状态更新（Command Pattern）**：`get_TravelIntentReport` 与 `search_weather_and_parse` 返回 `Command(update=...)` 直接驱动 Graph 状态演进，实现工具逻辑与图编排解耦。
- **DSPy 离线优化链路**：在 `training/` 下提供 11 组标注数据（`data0`–`data10`）、`MIPROv2` 优化脚本及基于 `rapidfuzz` 的模糊 F1 评估器，可将提示词与 few-shot 示例编译为结构化产物。
- **动态能力边界提示**：根据环境变量（如是否配置 `TAVILY_API_KEY`）动态约束可用工具；对于尚未接入真实数据的景点/票务工具，引导模型优雅降级为行程草案且不虚构核验结果。
- **Roam 旅行前端与连续补充**：`frontend/one-click-frontend` 提供响应式 Vue 3 界面，支持灵感卡片、结构化摘要、行程与预算表、结果复制及浏览器本地历史记录，刷新后可继续同一趟旅程。

---

## 技术栈

| 分层 | 技术选型 |
| :--- | :--- |
| Agent 编排 | LangChain `1.2.13` / LangGraph `1.1.3`（锁定 `langgraph-prebuilt==1.0.8`） |
| 提示词优化与结构化解析 | DSPy `3.1.3` / Pydantic `2.10.0` / `rapidfuzz`（训练与评估） |
| 默认验证模型 | DeepSeek（`langchain-deepseek`，兼容其他 OpenAI 协议模型） |
| 实时搜索 | Tavily Search API（`tavily-python`） |
| 后端服务 | FastAPI `0.104.1` / Uvicorn `0.24.0` |
| 前端界面 | Vue 3 / Vite（`frontend/one-click-frontend`） |
| 依赖与测试 | **`uv`**（`pyproject.toml` + `uv.lock`）/ `pytest` / `pytest-asyncio` |

---

## 目录结构

```text
One-click-travel-agent/
├── backend/
│   ├── __main__.py                 # Uvicorn 启动入口 (python -m backend)
│   ├── config.py                   # Pydantic Settings 配置读取
│   ├── .env.example                # 环境变量模板
│   └── app/
│       ├── server.py               # FastAPI 路由与前端静态资源托管
│       ├── core/                   # LLMManager 单例与 LangGraph 状态图
│       └── utils/                  # 意图解析、天气解析、联网搜索、景点票务(占位)
├── frontend/
│   ├── index.html                  # 旧版调试页面 (/debug)
│   └── one-click-frontend/         # Roam 旅行 Vue 3 前端
├── training/
│   ├── dataset/intentdata/         # data0~10 意图识别标注数据集
│   ├── optimizers/                 # MIPROv2 训练与 Teacher 蒸馏脚本
│   └── result/travel_parser.json   # 优化产物 (含 Instructions 与 Demos)
├── tests/                          # 离线模拟测试与集成测试
├── pyproject.toml / uv.lock        # uv 依赖配置与锁文件
├── Dockerfile / compose.yaml       # 容器化部署配置
└── ARCHITECTURE.md                 # 双视角 Mermaid 架构图解
```

---

## 快速开始

### 1. 环境准备

- **Python**：`>= 3.12`
- **uv**：推荐通过官方脚本安装（参见 [docs.astral.sh/uv](https://docs.astral.sh/uv/)）
- **Node.js**：`20.19+` 或 `22.12+`（构建/开发 Vue 前端时需要）

```bash
git clone https://github.com/haozheng-zhang/One-click-travel-agent.git
cd One-click-travel-agent

# 创建 .venv 并按 uv.lock 精确安装运行时 + dev（含测试与训练评估）依赖
uv sync
```

常用依赖同步变体：

```bash
uv sync --no-dev            # 仅安装后端运行时依赖
uv sync --group training    # 运行时 + 训练评估依赖 (rapidfuzz)
```

> 说明：项目已从 `requirements.txt` 迁移到 `uv`（`pyproject.toml` + `uv.lock` 为唯一数据源），锁文件可避免诸如 `langgraph 1.1.3` 与新版 `langgraph-prebuilt 1.0.10` 之间的传递依赖冲突。

### 2. 配置环境变量

复制模板并创建 `backend/.env`（该文件已被 Git 忽略，请勿提交密钥）：

```bash
cp backend/.env.example backend/.env
# Windows PowerShell: Copy-Item backend/.env.example backend/.env
```

关键配置项说明：

| 变量名 | 是否必填 | 说明 |
| :--- | :---: | :--- |
| `LLM_API_KEY` | 是 | 模型 API Key |
| `LLM_BASE_URL` | 是 | 模型接口地址，例如 `https://api.deepseek.com/v1` |
| `LLM_MODEL_NAME` | 是 | 模型名称，例如 `deepseek-chat` |
| `LLM_PROVIDER` | 建议 | `init_chat_model` 所需的 provider 标识，例如 `deepseek` |
| `TAVILY_API_KEY` | 可选 | 实时搜索与天气查询；未配置时系统自动降级为常识草案 |
| `TEACH_API_KEY` / `TEACH_BASE_URL` / `TEACH_MODEL_NAME` / `TEACH_PROVIDER` | 可选 | 仅在运行 `training/` 中的 DSPy 离线优化时需要 |

修改 `.env` 后请重启后端服务。

### 3. 构建前端并启动服务

```bash
cd frontend/one-click-frontend
npm ci
npm run build
cd ../..

uv run python -m backend
```

启动后可访问：

- **Roam 旅行规划界面**：`http://127.0.0.1:8000/`
- **FastAPI 接口文档**：`http://127.0.0.1:8000/docs`
- **健康检查接口**：`http://127.0.0.1:8000/health`
- **旧版调试页面**：`http://127.0.0.1:8000/debug`

前端联调开发时，可在 `frontend/one-click-frontend` 下运行 `npm run dev`（访问 `http://127.0.0.1:5173/`），Vite 已配置将 `/api` 与 `/health` 代理至本机 `8000` 端口。

### 4. 运行测试

运行不消耗 API 额度的离线测试（使用模型替身与模拟数据）：

```bash
uv run pytest tests/test_local_api.py tests/test_attraction_recommendation.py tests/test_travel_metric.py -q
```

其余测试文件（如 `tests/test_graph.py`、`tests/test_web_search.py`）涉及真实模型或联网搜索调用，需确保 `backend/.env` 中密钥有效后再执行，例如：

```bash
uv run pytest -s tests/test_graph.py
```

### 5. 运行 DSPy 离线优化（可选）

配置好 `TEACH_*` 与 `LLM_*` 后运行：

```bash
uv run python -m training.optimizers.train_travel_intent
```

产物将写入 `training/result/travel_parser.json`，低分样本诊断日志写入 `training/result/failure_cases.log`（已被 `.gitignore` 忽略）。

### 6. Docker（后端）

[Dockerfile](Dockerfile) 与 [compose.yaml](compose.yaml) 已切换为 `uv sync --frozen` 构建后端容器，启动命令为：

```bash
docker compose up --build -d
```

---

## 当前进度与已知待办

- [x] 提供 FastAPI 服务入口（`/api/v1/chat`、`/api/v1/parse-intent`、`/health`）
- [x] 提供 Roam Vue 3 前端界面与基于浏览器上下文的多轮连续补充
- [x] 完整迁移至 `uv`（`pyproject.toml` + `uv.lock`），同步更新 `Dockerfile` 与 GitHub Actions CI
- [x] 完成 `ARCHITECTURE.md` 双视角 Mermaid 图解文档
- [ ] **Checkpointer 持久化**：会话目前存于浏览器 LocalStorage，待接入服务端 LangGraph Checkpointer（如 Redis / Postgres）
- [ ] **真实票务与景点接口**：`attraction_recommendation.py` 当前为占位实现，尚不能真实查价/预订
- [ ] **DSPy 解析链路收尾**：对齐 `travel_intent_parser.py` 加载路径（`retravel_parser.json` → `travel_parser.json`）、修复 `weather_parser.py` 异步调用及产物提交、统一 `travel_intent_teacher.py` 输出路径
- [ ] **Docker 多阶段构建**：在 `Dockerfile` 中补充 Node.js 前端构建阶段，实现真正前后端一键容器化
- [ ] **提示词与真实集成测试**：按最新工具签名同步部分旧测试用例并持续打磨 Prompt

> 更新日期：`2027-01-01`
