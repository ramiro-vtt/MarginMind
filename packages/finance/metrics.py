from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from .data import SALES, MONTHS, CATEGORIES

def valid_scope(month: str, category: str) -> bool:
    return month in [*MONTHS, "all"] and category in [*CATEGORIES, "all"]

def _totals(rows):
    gross = sum(units * price * 100 for _, _, _, units, price, _, _ in rows)
    discount = sum(units * price * pct for _, _, _, units, price, _, pct in rows)
    cost = sum(units * unit_cost * 100 for _, _, _, units, _, unit_cost, _ in rows)
    net = gross - discount
    profit = net - cost
    margin = None if net == 0 else float((Decimal(profit) * 100 / net).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return dict(gross_cents=gross, discount_cents=discount, net_cents=net,
                cost_cents=cost, profit_cents=profit, margin_pct=margin,
                units=sum(row[3] for row in rows))

def profitability(month="all", category="all"):
    if not valid_scope(month, category):
        raise ValueError("Período o categoría no disponibles")
    rows = [r for r in SALES if (month == "all" or r[0] == month)
            and (category == "all" or r[2] == category)]
    groups = defaultdict(list)
    for row in rows:
        groups[row[1]].append(row)
    return dict(month=month, category=category, currency="USD",
                totals=_totals(rows),
                products=[dict(product=name, **_totals(group)) for name, group in sorted(groups.items())])

def simulate(month, category, discount_pct):
    """Escenario: descuento uniforme alternativo, mismo precio, unidades y costo."""
    if not valid_scope(month, category) or not 0 <= discount_pct <= 50:
        raise ValueError("Alcance inválido o descuento fuera de 0–50")
    rows = [r for r in SALES if (month == "all" or r[0] == month)
            and (category == "all" or r[2] == category)]
    after = _totals([(*row[:-1], discount_pct) for row in rows])
    before = _totals(rows)
    return dict(month=month, category=category, discount_pct=discount_pct,
                before=before, after=after,
                delta_profit_cents=after["profit_cents"]-before["profit_cents"],
                assumption="Unidades, costos y precios constantes; no predice demanda.")
