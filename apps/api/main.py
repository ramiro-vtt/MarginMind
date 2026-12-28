from uuid import UUID
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .config import ROOT, LIVE, MODEL
from .schemas import ChatRequest, ResumeRequest
from .service import create, load, lock_for, stream
from packages.finance.metrics import profitability

app = FastAPI(title="MarginMind", version="0.1.0")

class NewSession(BaseModel):
    mode: Literal["demo","live"] = "demo"
    context_mode: Literal["auto","drop","summarize"] = "auto"

@app.get("/api/config")
def config():
    return {"live":LIVE,"model":MODEL}

@app.get("/api/overview")
def overview():
    return profitability()

@app.post("/api/sessions")
def new_session(body:NewSession):
    if body.mode == "live" and not LIVE:
        raise HTTPException(400, "Modo live deshabilitado")
    sid, meta = create(body.mode, body.context_mode)
    return {"id":sid, **meta}

def read_session(sid: UUID):
    try:
        return load(str(sid))
    except FileNotFoundError:
        raise HTTPException(404, "Sesión inexistente")

@app.get("/api/sessions/{sid}")
def session(sid: UUID):
    return read_session(sid)

async def begin(sid, body, resume=False):
    sid = str(sid)
    lock = lock_for(sid)
    if lock.locked():
        raise HTTPException(409, "Ya hay una ejecución")
    await lock.acquire()
    try:
        meta = read_session(sid)
        if meta["context_mode"] != body.context_mode:
            raise HTTPException(409, "Creá una sesión nueva para cambiar estrategia")
        pending = meta["pending"]
        if resume:
            if len(pending)!=1 or pending[0]["id"] != body.interrupt_id:
                raise HTTPException(409, "Interrupción no vigente")
            generator = stream(sid, meta, lock, approved=body.approved, interrupt_id=body.interrupt_id)
        else:
            if pending:
                raise HTTPException(409, "Respondé primero a la interrupción")
            generator = stream(sid, meta, lock, prompt=body.prompt)
        return StreamingResponse(generator, media_type="application/x-ndjson",
            headers={"Cache-Control":"no-cache", "X-Accel-Buffering":"no"})
    except BaseException:
        lock.release()
        raise

@app.post("/api/sessions/{sid}/chat")
async def chat(sid: UUID, body: ChatRequest):
    return await begin(sid, body)

@app.post("/api/sessions/{sid}/resume")
async def resume(sid: UUID, body: ResumeRequest):
    return await begin(sid, body, True)

app.mount("/", StaticFiles(directory=ROOT/"apps"/"web", html=True), name="web")
