"""为已有 Agent 和调试页面提供本地 HTTP 入口。"""

import logging
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from backend.config import settings
from backend.app.utils.travel_intent_parser import TravelIntentReport
from backend.app.utils.weather_parser import WeatherReport

logger = logging.getLogger(__name__)
app = FastAPI(title=settings.APP_NAME, version=settings.VERSION)
DEBUG_PAGE = Path(__file__).resolve().parents[2] / "frontend" / "index.html"
UI_DIST = DEBUG_PAGE.parent / "one-click-frontend" / "dist"
if (UI_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=UI_DIST / "assets"), name="assets")


class AgentRequest(BaseModel):
    user_input: str = Field(min_length=1, max_length=10000)

    @field_validator("user_input")
    @classmethod
    def strip_input(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("请输入出行需求")
        return value


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=10000)


class ChatRequest(AgentRequest):
    history: list[ChatMessage] = Field(default_factory=list, max_length=40)
    travel_intent: TravelIntentReport | None = None
    weather: WeatherReport | None = None


def configured(value: str | None) -> bool:
    return bool(value and value.strip() and not value.startswith("your_"))


def require_llm() -> None:
    missing = [
        name for name in ("LLM_API_KEY", "LLM_MODEL_NAME", "LLM_BASE_URL")
        if not configured(getattr(settings, name))
    ]
    if missing:
        raise HTTPException(
            status_code=503,
            detail=f"请在 backend/.env 配置 {', '.join(missing)}，然后重启后端。",
        )


@app.get("/", include_in_schema=False)
async def debug_page():
    if (UI_DIST / "index.html").is_file():
        return FileResponse(UI_DIST / "index.html")
    return FileResponse(DEBUG_PAGE)


@app.get("/debug", include_in_schema=False)
async def legacy_debug_page():
    return FileResponse(DEBUG_PAGE)


@app.get("/compass.svg", include_in_schema=False)
async def favicon():
    return FileResponse(UI_DIST / "compass.svg")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "llm_configured": all(configured(getattr(settings, name)) for name in (
            "LLM_API_KEY", "LLM_MODEL_NAME", "LLM_BASE_URL"
        )),
        "search_configured": configured(settings.TAVILY_API_KEY),
    }


@app.post("/api/v1/parse-intent")
async def parse_intent(request: AgentRequest):
    require_llm()
    from backend.app.utils.travel_intent_parser import get_TravelIntentReport

    try:
        command = await get_TravelIntentReport.ainvoke({
            "type": "tool_call",
            "id": str(uuid4()),
            "name": get_TravelIntentReport.name,
            "args": {"query": request.user_input},
        })
        return jsonable_encoder(command.update["travel_intent"])
    except Exception:
        logger.exception("意图解析失败")
        raise HTTPException(status_code=502, detail="意图解析失败，请查看后端日志。")


@app.post("/api/v1/chat")
async def chat(request: ChatRequest):
    """从当前旅程的对话和状态继续；浏览器保存上下文，避免旅程间共享状态。"""
    require_llm()
    try:
        from langchain_core.messages import AIMessage, HumanMessage
        from backend.app.core.graph import graph

        messages = [
            HumanMessage(content=item.content) if item.role == "user"
            else AIMessage(content=item.content)
            for item in request.history
        ]
        messages.append(HumanMessage(content=request.user_input))
        state = await graph.ainvoke(
            {
                "messages": messages,
                "travel_intent": request.travel_intent,
                "weather": request.weather,
            },
            config={"recursion_limit": 20},
        )
        return jsonable_encoder({
            "reply": state["messages"][-1].content,
            "travel_intent": state.get("travel_intent"),
            "weather": state.get("weather"),
            "messages": [message.model_dump() for message in state["messages"]],
        })
    except Exception:
        logger.exception("Agent 执行失败")
        raise HTTPException(status_code=502, detail="Agent 执行失败，请查看后端日志。")
