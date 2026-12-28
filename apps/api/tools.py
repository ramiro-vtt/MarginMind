from strands import tool
from strands.types.tools import ToolContext
from packages.finance.metrics import profitability, simulate
from packages.finance.data import MONTHS, CATEGORIES

@tool
def available_scope() -> dict:
    """Lista los meses y las categorías que existen."""
    return {"months": MONTHS, "categories": CATEGORIES, "currency": "USD"}

@tool(context=True)
def calculate_profitability(month: str, category: str, tool_context: ToolContext) -> dict:
    """Calcula ventas, descuento, costos, beneficio bruto y margen. Mes YYYY-MM o all; categoría exacta o all."""
    report = profitability(month, category)
    tool_context.agent.state.set("last_report", report)
    tool_context.agent.state.set("approved_report", None)
    tool_context.agent.state.set("last_scenario", None)
    return report

@tool(context=True)
def simulate_discount(month: str, category: str, discount_pct: int, tool_context: ToolContext) -> dict:
    """Simula un descuento uniforme de 0 a 50% con volúmenes constantes."""
    scenario = simulate(month, category, discount_pct)
    tool_context.agent.state.set("last_scenario", scenario)
    return scenario

@tool(context=True)
def approve_export(tool_context: ToolContext) -> dict:
    """Solicita permiso humano para habilitar descargar el último informe numérico. No envía nada."""
    report = tool_context.agent.state.get("last_report")
    if not report:
        return {"approved": False, "reason": "No hay informe calculado"}
    decision = tool_context.interrupt("export-report", reason={
        "action": "Autorizar descarga JSON", "month": report["month"], "category": report["category"],
        "profit_cents": report["totals"]["profit_cents"]})
    if decision is not True:
        tool_context.agent.state.set("approved_report", None)
        return {"approved": False}
    tool_context.agent.state.set("approved_report", report)
    return {"approved": True, "note": "Descarga habilitada; no se envió información."}
