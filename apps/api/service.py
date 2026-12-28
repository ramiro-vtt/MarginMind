import asyncio
import json
import logging
from pathlib import Path
from uuid import UUID, uuid4
from .config import RUNTIME, LIVE
from .agent import make_agent
from .demo import demo_turn

log = logging.getLogger(__name__)
META = RUNTIME / "meta"
META.mkdir(mode=0o700, exist_ok=True)
locks = {}

def path_for(sid):
    return META / f"{UUID(str(sid))}.json"

def load(sid):
    return json.loads(path_for(sid).read_text(encoding="utf-8"))

def save(sid, meta):
    path = path_for(sid)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)

def create(mode, context_mode):
    sid = str(uuid4())
    meta = {"mode":mode,"context_mode":context_mode,"pending":[], "state":{}, "messages":[]}
    save(sid, meta)
    return sid, meta

def lock_for(sid):
    return locks.setdefault(sid, asyncio.Lock())

async def live_turn(sid, meta, prompt):
    agent = make_agent(sid, meta["context_mode"])
    seen = set()
    try:
        async for event in agent.stream_async(prompt, limits={"turns":12,"total_tokens":32000,
                                                            "structured_output_attempts":3}):
            if event.get("data"):
                yield {"type":"text", "text":event["data"]}
            tool = event.get("current_tool_use", {})
            if tool and tool.get("name"):
                key = tool.get("toolUseId") or tool["name"]
                if key not in seen:
                    seen.add(key)
                    yield {"type":"tool", "name":tool["name"]}
            if "result" in event:
                result = event["result"]
                meta["state"] = {k:agent.state.get(k) for k in ("last_report","last_scenario","approved_report")}
                if result.stop_reason == "interrupt":
                    meta["pending"] = [{"id":i.id, "name":i.name,"reason":i.reason}
                                      for i in result.interrupts or []]
                    yield {"type":"interrupt", "interrupts":meta["pending"]}
                else:
                    meta["pending"] = []
                    narrative = result.structured_output
                    if narrative is None:
                        yield {"type":"error", "message":f"No hubo salida estructurada ({result.stop_reason})."}
                    else:
                        yield {"type":"done","state":meta["state"],"narrative":narrative.model_dump(),
                               "stop_reason":result.stop_reason,
                               "usage":result.metrics.get_summary()["accumulated_usage"]}
    finally:
        agent.cleanup()

async def stream(sid, meta, lock, prompt=None, approved=None, interrupt_id=None):
    try:
        content = prompt if prompt is not None else ("Aprobado" if approved else "Rechazado")
        user_message = {"role":"user","content":content}
        if meta["mode"] == "demo":
            iterator = demo_turn(meta, prompt, approved)
        else:
            value = prompt if prompt is not None else [
                {"interruptResponse":{"interruptId":interrupt_id,"response":approved}}]
            iterator = live_turn(sid, meta, value)
        async for event in iterator:
            if event["type"] in ("done", "interrupt"):
                meta["messages"].append(user_message)
            if event["type"] == "done":
                meta["messages"].append({"role":"assistant","content":event["narrative"]})
            save(sid, meta)
            yield json.dumps(event, ensure_ascii=False)+"\n"
    except Exception:
        log.exception("Agent run failed")
        yield json.dumps({"type":"error","message":"No se completó la operación. Revisá alcance, cuota, configuración y logs del servidor."})+"\n"
    finally:
        save(sid, meta)
        lock.release()
