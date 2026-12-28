from strands.vended_plugins.steering import Guide, Proceed, SteeringHandler
from packages.finance.metrics import valid_scope

class FinanceSteering(SteeringHandler):
    async def steer_before_tool(self, *, agent, tool_use, **kwargs):
        name = tool_use["name"]
        args = tool_use.get("input", {})
        if name in {"calculate_profitability", "simulate_discount"}:
            if not valid_scope(args.get("month"), args.get("category")):
                return Guide(reason="Alcance inválido. Usá available_scope y pedí aclaración; no inventes datos.")
        if name == "approve_export" and not agent.state.get("last_report"):
            return Guide(reason="Calculá un informe antes de solicitar exportación.")
        return Proceed(reason="Argumentos habilitados.")
