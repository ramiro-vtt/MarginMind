---
name: discount-analysis
description: Evalúa cómo un descuento alternativo cambia el beneficio bruto manteniendo constantes las unidades.
---
1. Confirmá mes, categoría y descuento porcentual; usá el alcance anterior si corresponde.
2. Consultá get_commercial_policy para conocer el descuento máximo orientativo.
3. Ejecutá simulate_discount; no calcules importes por tu cuenta.
4. Compará beneficio y margen antes/después. Si supera política, advertí.
5. Aclaración obligatoria: no simula elasticidad ni cambios de demanda.
