"""Demo determinista y explícitamente simulada: no llama un LLM ni Strands."""
import asyncio
import re
from uuid import uuid4
from packages.finance.metrics import profitability, simulate
from packages.finance.data import MONTHS, CATEGORIES

async def demo_turn(meta, prompt=None, approved=None):
    state = meta.setdefault("state", {})
    if approved is not None:
        state["approved_report"] = state.get("last_report") if approved else None
        meta["pending"] = []
        summary = "Exportación habilitada." if approved else "Exportación rechazada. No se descargó ni envió información."
    else:
        query = prompt.lower()
        month = next((m for m in MONTHS if m in query), None)
        category = next((c for c in CATEGORIES if c.lower() in query), None)
        previous = state.get("last_report") or {}
        if "export" in query or "descarg" in query:
            if not previous:
                summary = "Primero generá un informe."
            else:
                pending = {"id": str(uuid4()), "name": "export-report", "reason": {
                    "action": "Autorizar descarga JSON", "month": previous["month"], "category": previous["category"]}}
                meta["pending"] = [pending]
                yield {"type": "interrupt", "interrupts": [pending]}
                return
        elif "descuento" in query and re.search(r"(\d+)\s*%", query):
            pct = int(re.search(r"(\d+)\s*%", query).group(1))
            yield {"type": "tool", "name": "simulate_discount", "simulated": True}
            state["last_scenario"] = simulate(month or previous.get("month", "all"),
                category or previous.get("category", "all"), pct)
            summary = "Escenario de descuento calculado con unidades constantes. No es una predicción de demanda."
        elif "informe" in query or "rentabilidad" in query or month or category:
            yield {"type": "tool", "name": "skills / profitability-report", "simulated": True}
            await asyncio.sleep(.12)
            yield {"type": "tool", "name": "calculate_profitability", "simulated": True}
            state["last_report"] = profitability(month or "all", category or "all")
            state["approved_report"] = None
            state["last_scenario"] = None
            await asyncio.sleep(.12)
            yield {"type": "tool", "name": "get_commercial_policy (MCP)", "simulated": True}
            products = state["last_report"]["products"]
            high = max(products, key=lambda x:x["margin_pct"])
            low = min(products, key=lambda x:x["margin_pct"])
            summary = f"{high['product']} lidera el margen porcentual y {low['product']} tiene el menor margen dentro del alcance. Revisá descuentos y costos antes de modificar precios."
        else:
            summary = "El modo demo reconoce informes, mes/categoría, simulaciones con un porcentaje y exportación. Habilitá Gemini para consultas abiertas."
    for chunk in summary.split():
        yield {"type":"text", "text":chunk+" "}
        await asyncio.sleep(.008)
    yield {"type":"done", "narrative":{"summary":summary, "findings":[], "recommendations":[],
        "limitations":["Modo demo; no hubo inferencia ni llamadas a Strands/MCP.", "Datos ficticios; no incluye gastos operativos ni impuestos."]},
        "state":state, "stop_reason":"end_turn"}
