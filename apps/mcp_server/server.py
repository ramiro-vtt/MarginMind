"""Proceso separado MCP: otra superficie de herramientas, sin base de datos."""
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("commercial-policy")

@mcp.tool()
def get_commercial_policy() -> dict:
    """Devuelve reglas comerciales ficticias y umbrales por categoría."""
    return {"currency": "USD", "target_margin_pct": {"Audio": 25, "Accesorios": 35},
            "max_discount_pct": 20, "source": "Política comercial ficticia v1",
            "note": "Umbrales de referencia; no garantizan rentabilidad."}

if __name__ == "__main__":
    mcp.run(transport="stdio")
