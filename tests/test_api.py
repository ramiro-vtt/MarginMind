import json
from fastapi.testclient import TestClient
from apps.api.main import app

client=TestClient(app)
def events(response):
    assert response.status_code==200
    return [json.loads(line) for line in response.text.splitlines()]
def new():
    return client.post("/api/sessions",json={"mode":"demo"}).json()["id"]

def test_demo_report_approval_persistence():
    sid=new()
    base=f"/api/sessions/{sid}"
    r=events(client.post(base+"/chat",json={"prompt":"Informe de rentabilidad Audio 2026-12"}))
    assert r[-1]["state"]["last_report"]["totals"]["profit_cents"]==366000
    r=events(client.post(base+"/chat",json={"prompt":"Exportar informe"}))
    interrupt=r[-1]["interrupts"][0]["id"]
    assert client.post(base+"/chat",json={"prompt":"otra cosa"}).status_code==409
    assert client.post(base+"/resume",json={"interrupt_id":"incorrecto","approved":True}).status_code==409
    r=events(client.post(base+"/resume",json={"interrupt_id":interrupt,"approved":False}))
    assert r[-1]["state"]["approved_report"] is None
    r=events(client.post(base+"/chat",json={"prompt":"Exportar informe"}))
    interrupt=r[-1]["interrupts"][0]["id"]
    r=events(client.post(base+"/resume",json={"interrupt_id":interrupt,"approved":True}))
    assert r[-1]["state"]["approved_report"]["month"]=="2026-12"
    assert client.get(base).json()["state"]["approved_report"]["category"]=="Audio"
    assert client.get(f"/api/sessions/{new()}").json()["state"]=={}
    assert client.post(base+"/resume",json={"interrupt_id":interrupt,"approved":True}).status_code==409

def test_dashboard_and_static():
    assert client.get("/").status_code==200
    assert client.get("/api/overview").json()["totals"]["net_cents"]==7381000

def test_context_cannot_change_mid_session():
    sid=new()
    assert client.post(f"/api/sessions/{sid}/chat",json={"prompt":"informe","context_mode":"drop"}).status_code==409

def test_failed_chat_is_not_restored(monkeypatch):
    from apps.api import service

    base = f"/api/sessions/{new()}"
    events(client.post(base + "/chat", json={"prompt": "Informe de rentabilidad"}))
    history = client.get(base).json()["messages"]
    assert [message["role"] for message in history] == ["user", "assistant"]

    async def failed_turn(*args):
        yield {"type": "text", "text": "Respuesta parcial"}
        raise RuntimeError("Fallo simulado")

    monkeypatch.setattr(service, "demo_turn", failed_turn)
    result = events(client.post(base + "/chat", json={"prompt": "¿Qué productos tienen menor margen?"}))
    assert result[-1]["type"] == "error"
    assert client.get(base).json()["messages"] == history

def test_live_transport_with_scripted_sdk(monkeypatch):
    from apps.api import main, service
    from apps.api.agent import make_agent
    from tests.scripted_model import ScriptedModel
    monkeypatch.setattr(main,"LIVE",True)
    calls=[]
    def factory(sid,mode):
        calls.append(sid)
        steps=[("calculate_profitability",{"month":"2026-12","category":"Audio"}),
               ("approve_export",{})] if len(calls)==1 else []
        return make_agent(sid,mode,model=ScriptedModel(steps))
    monkeypatch.setattr(service,"make_agent",factory)
    sid=client.post("/api/sessions",json={"mode":"live"}).json()["id"]
    base=f"/api/sessions/{sid}"
    result=events(client.post(base+"/chat",json={"prompt":"Informe y exportación"}))
    assert result[-1]["type"]=="interrupt",result
    assert any(e["type"]=="tool" for e in result)
    iid=result[-1]["interrupts"][0]["id"]
    result=events(client.post(base+"/resume",json={"interrupt_id":iid,"approved":True}))
    assert result[-1]["type"]=="done",result
    assert result[-1]["state"]["approved_report"]["totals"]["profit_cents"]==366000
    assert len(calls)==2
