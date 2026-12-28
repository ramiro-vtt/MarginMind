"""Datos ficticios: una fila agregada por mes y producto; moneda USD."""
# mes, producto, categoría, unidades, precio unitario antes de descuento,
# costo unitario, descuento porcentual (entero)
SALES = [
    ("2026-10", "Auriculares", "Audio", 100, 80, 45, 5),
    ("2026-10", "Parlante", "Audio", 50, 120, 75, 10),
    ("2026-10", "Teclado", "Accesorios", 80, 60, 30, 5),
    ("2026-10", "Mouse", "Accesorios", 120, 35, 18, 0),
    ("2026-11", "Auriculares", "Audio", 110, 80, 48, 15),
    ("2026-11", "Parlante", "Audio", 65, 120, 78, 20),
    ("2026-11", "Teclado", "Accesorios", 90, 60, 32, 10),
    ("2026-11", "Mouse", "Accesorios", 150, 35, 19, 5),
    ("2026-12", "Auriculares", "Audio", 130, 80, 50, 10),
    ("2026-12", "Parlante", "Audio", 80, 120, 80, 25),
    ("2026-12", "Teclado", "Accesorios", 110, 60, 33, 5),
    ("2026-12", "Mouse", "Accesorios", 170, 35, 20, 5),
]
MONTHS = sorted({r[0] for r in SALES})
CATEGORIES = sorted({r[2] for r in SALES})
