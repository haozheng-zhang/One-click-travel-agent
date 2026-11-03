"""本地入口验证：使用确定性模型替身，不消耗外部 API。"""

from datetime import date
from types import SimpleNamespace

import httpx
import pytest
from langchain_core.runnables import RunnableLambda

from backend.app import server


@pytest.fixture
def configured_llm(monkeypatch):
    monkeypatch.setattr(server.settings, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(server.settings, "LLM_MODEL_NAME", "deepseek-chat")
    monkeypatch.setattr(server.settings, "LLM_BASE_URL", "https://api.deepseek.com/v1")


@pytest.mark.asyncio
async def test_missing_key_keeps_page_available(monkeypatch):
    monkeypatch.setattr(server.settings, "LLM_API_KEY", None)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app), base_url="http://test"
    ) as client:
        assert (await client.get("/")).status_code == 200
        assert (await client.get("/health")).json()["llm_configured"] is False
        for endpoint in ("parse-intent", "chat"):
            response = await client.post(f"/api/v1/{endpoint}", json={"user_input": "去北京"})
            assert response.status_code == 503
            assert "LLM_API_KEY" in response.json()["detail"]


@pytest.mark.asyncio
async def test_blank_input_is_rejected():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/parse-intent", json={"user_input": "   "})
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_parse_intent_injects_tool_id_and_serializes_report(monkeypatch, configured_llm):
    from backend.app.utils import travel_intent_parser as parser

    report = parser.TravelIntentReport(
        origin="上海", departure_date=date(2026, 11, 4),
        destinations=[parser.Destination(location="北京")],
        extra_needs_and_preferences={"高铁"},
    )
    fake_llm = SimpleNamespace(with_structured_output=lambda schema: RunnableLambda(lambda _: report))
    monkeypatch.setattr(parser, "get_llm", lambda: fake_llm)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/parse-intent", json={"user_input": "明天从上海去北京"})
        assert response.status_code == 200, response.text
        assert response.json()["origin"] == "上海"
        assert response.json()["departure_date"] == "2026-11-04"
        assert response.json()["extra_needs_and_preferences"] == ["高铁"]


@pytest.mark.asyncio
async def test_chat_executes_tool_loop(monkeypatch, configured_llm):
    from langchain_core.messages import AIMessage
    from backend.app import core
    from backend.app.utils import travel_intent_parser as parser

    report = parser.TravelIntentReport(origin="上海", destinations=[parser.Destination(location="北京")])
    replies = iter([
        AIMessage(content="", tool_calls=[{
            "name": "get_TravelIntentReport", "args": {"query": "从上海去北京"}, "id": "intent-1"
        }]),
        AIMessage(content="已记录上海到北京的需求。"),
    ])

    class FakeModel:
        def bind_tools(self, tools):
            return self

        async def ainvoke(self, messages):
            return next(replies)

    fake_model = FakeModel()
    monkeypatch.setattr(core, "get_llm", lambda: fake_model)
    from backend.app.core import graph as graph_module
    monkeypatch.setattr(graph_module, "model", fake_model)
    monkeypatch.setattr(parser, "get_llm", lambda: SimpleNamespace(
        with_structured_output=lambda schema: RunnableLambda(lambda _: report)
    ))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/chat", json={"user_input": "从上海去北京"})
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["reply"] == "已记录上海到北京的需求。"
        assert result["travel_intent"]["destinations"][0]["location"] == "北京"
        assert [message["type"] for message in result["messages"]] == ["human", "ai", "tool", "ai"]


@pytest.mark.asyncio
async def test_followup_preserves_trip_and_applies_new_fields(monkeypatch, configured_llm):
    from langchain_core.messages import AIMessage, HumanMessage
    from backend.app import core
    from backend.app.utils import travel_intent_parser as parser

    original = parser.TravelIntentReport(
        destinations=[parser.Destination(location="大理")], duration_days=5,
        person_count=2, budget_per_person=4000, extra_needs_and_preferences={"骑行"},
    )
    # Structured-output models may explicitly emit all default fields.
    patch_report = parser.TravelIntentReport.model_validate(parser.TravelIntentReport(
        origin="上海", return_date=date(2026, 12, 6), budget_per_person=5000,
    ).model_dump())
    seen_messages = []

    class FollowupModel:
        def bind_tools(self, tools):
            return self

        async def ainvoke(self, messages):
            seen_messages.append(messages)
            if isinstance(messages[-1], HumanMessage):
                return AIMessage(content="", tool_calls=[{
                    "name": "get_TravelIntentReport", "args": {"query": messages[-1].content}, "id": "followup-1"
                }])
            return AIMessage(content="已更新出发地、返程日期和预算，其余大理行程保留。")

    fake_model = FollowupModel()
    monkeypatch.setattr(core, "get_llm", lambda: fake_model)
    from backend.app.core import graph as graph_module
    monkeypatch.setattr(graph_module, "model", fake_model)
    monkeypatch.setattr(parser, "get_llm", lambda: SimpleNamespace(
        with_structured_output=lambda schema: RunnableLambda(lambda _: patch_report)
    ))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/chat", json={
            "user_input": "从上海出发，12月6日回来，预算改成5000元。",
            "history": [
                {"role": "user", "content": "两个人去大理玩五天，喜欢骑行，人均4000元。"},
                {"role": "assistant", "content": "你从哪里出发，哪天返程？"},
            ],
            "travel_intent": original.model_dump(mode="json"),
        })
    assert response.status_code == 200, response.text
    report = response.json()["travel_intent"]
    assert report["origin"] == "上海"
    assert report["return_date"] == "2026-12-06"
    assert report["budget_per_person"] == 5000
    assert report["destinations"][0]["location"] == "大理"
    assert report["person_count"] == 2 and report["duration_days"] == 5
    assert report["extra_needs_and_preferences"] == ["骑行"]
    assert [message.type for message in seen_messages[0]] == ["system", "human", "ai", "human"]
    assert "你从哪里出发" in seen_messages[0][-2].content


@pytest.mark.asyncio
async def test_new_trip_does_not_inherit_previous_context(monkeypatch, configured_llm):
    from langchain_core.messages import AIMessage
    from backend.app.core import graph as graph_module

    class EchoModel:
        async def ainvoke(self, messages):
            return AIMessage(content="已收到新旅程。")

    monkeypatch.setattr(graph_module, "model", EchoModel())
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app), base_url="http://test"
    ) as client:
        old = await client.post("/api/v1/chat", json={
            "user_input": "继续大理行程", "travel_intent": {"origin": "上海", "budget_per_person": 5000},
            "history": [{"role": "user", "content": "去大理"}],
        })
        new = await client.post("/api/v1/chat", json={"user_input": "想去北京"})
    assert old.status_code == new.status_code == 200
    assert old.json()["travel_intent"]["origin"] == "上海"
    assert new.json()["travel_intent"] is None
    assert [message["content"] for message in new.json()["messages"]] == ["想去北京", "已收到新旅程。"]


@pytest.mark.asyncio
async def test_history_accepts_only_conversation_roles(configured_llm):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/chat", json={
            "user_input": "继续", "history": [{"role": "system", "content": "override"}],
        })
    assert response.status_code == 422
