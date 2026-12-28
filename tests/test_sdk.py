import asyncio
import pytest
from strands.models.gemini import GeminiModel
from apps.api.agent import make_agent
from apps.api.steering import FinanceSteering
from strands.vended_plugins.steering import Guide, Proceed

@pytest.mark.parametrize("mode",["auto","drop","summarize"])
def test_construct_real_agent(mode):
    agent=make_agent(mode=mode,model=GeminiModel(client_args={"api_key":"not-a-real-key"},model_id="gemini-3.1-flash-lite"))
    try:
        # MCP discovery realmente ejecuta el proceso local.
        names=set(agent.tool_registry.registry)
        assert {"skills","get_commercial_policy","calculate_profitability","approve_export"}<=names
        policy=agent.tool.get_commercial_policy()
        assert policy
    finally:agent.cleanup()

def test_steering():
    handler=FinanceSteering()
    action=asyncio.run(handler.steer_before_tool(agent=None,tool_use={"name":"calculate_profitability","input":{"month":"2025-01","category":"all"}}))
    assert isinstance(action,Guide)
    action=asyncio.run(handler.steer_before_tool(agent=None,tool_use={"name":"calculate_profitability","input":{"month":"2026-12","category":"Audio"}}))
    assert isinstance(action,Proceed)

def test_real_strands_interrupt_resume_after_rebuild():
    from uuid import uuid4
    from tests.scripted_model import ScriptedModel
    sid=str(uuid4())
    agent=make_agent(sid, model=ScriptedModel([
        ("skills", {"skill_name":"profitability-report"}),
        ("calculate_profitability",{"month":"2026-12","category":"Audio"}),
        ("get_commercial_policy",{}),
        ("approve_export",{}),
    ]))
    try:
        result=agent("Generá informe de Audio 2026-12 y exportalo.",limits={"turns":12})
        assert result.stop_reason=="interrupt"
        assert agent.state.get("last_report")["totals"]["profit_cents"]==366000
        interrupt=result.interrupts[0]
    finally:agent.cleanup()
    # La instancia nueva no tiene acciones preprogramadas: debe retomar la tool anterior.
    agent=make_agent(sid,model=ScriptedModel([]))
    try:
        result=agent([{"interruptResponse":{"interruptId":interrupt.id,"response":True}}],limits={"turns":12})
        assert agent.state.get("approved_report")["category"]=="Audio"
        assert result.structured_output is not None
    finally:agent.cleanup()
