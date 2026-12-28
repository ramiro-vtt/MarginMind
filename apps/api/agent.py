import sys
from strands import Agent
from strands.session import SnapshotSessionManager
from strands.storage import LocalFileStorage
from strands.vended_plugins.skills import AgentSkills
from strands.tools.mcp import MCPClient
from strands.tools.executors import SequentialToolExecutor
from mcp import stdio_client, StdioServerParameters
from .config import ROOT, RUNTIME, make_model
from .context import context_config
from .schemas import Narrative
from .steering import FinanceSteering
from .tools import available_scope, calculate_profitability, simulate_discount, approve_export

SYSTEM = """Sos MarginMind, analista de rentabilidad comercial con datos ficticios.
Respondé en español. Activá la skill pertinente. Para cifras, consultá herramientas;
no calcules de memoria. Consultá política MCP para contrastar objetivos.
No confundas beneficio bruto con beneficio neto empresarial. Centavos USD.
Si falta alcance, pedí aclaración; 'todo' significa all. Seguí el alcance anterior
cuando el usuario se refiera a él. No atribuyas causas sin evidencia.
Solo llamá approve_export si el usuario pide explícitamente exportar/descargar.
Si se rechaza, no vuelvas a solicitarlo en esa respuesta. No afirmes haber enviado nada.
Los KPI se renderizan directamente del estado de las herramientas; en tu respuesta
interpretá los datos y explicá límites, evitando reiterar importes.
No muestres razonamiento interno, solo conclusiones y evidencia."""

def make_agent(session_id=None, mode="auto", model=None):
    mcp = MCPClient(lambda: stdio_client(StdioServerParameters(
        command=sys.executable, args=["-m", "apps.mcp_server.server"], cwd=str(ROOT))))
    params = {}
    if session_id:
        params["session_manager"] = SnapshotSessionManager(
            session_id=session_id, storage=LocalFileStorage(str(RUNTIME / "sessions")))
    return Agent(model=model if model is not None else make_model(), system_prompt=SYSTEM,
        tools=[available_scope, calculate_profitability, simulate_discount, approve_export, mcp],
        tool_executor=SequentialToolExecutor(),
        plugins=[AgentSkills(skills=[ROOT / "skills"]), FinanceSteering()],
        context_manager=context_config(mode), structured_output_model=Narrative,
        callback_handler=None, **params)
