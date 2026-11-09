# Reporte de rendimiento · Solución de referencia

## 1. Resumen

El listado y el detalle cumplen su SLO con mucho margen (p95 de 12 y 3 ms frente a 300 ms). **La búsqueda no lo cumple: p95 de 538 ms, casi el doble del objetivo.** El promedio global (28 ms) y el p95 global (51 ms) esconden el problema: hay que mirar cada endpoint y los percentiles altos.

## 2. Qué se probó

- **Script:** `perf/catalogo.js`, modelo abierto (`constant-arrival-rate`). Escenario `navegar`: 10 iteraciones/s (listado de una página al azar + detalle de un producto al azar). Escenario `buscar`: 5 búsquedas/s con los términos `a`, `audio`, `teclado`, `mouse` y `smart`. Duración: 1 minuto. 1,503 solicitudes (unas 25/s).
- **Entorno:** equipo del instructor (Windows 10), app local con `uvicorn` (un proceso) y los datos base. k6 v2.3.0 en el mismo equipo.
- **Fecha y código:** 29 de octubre de 2026, rama `lab-09-solution`.

## 3. Resultados

| Endpoint | med | p95 | p99 | max | Errores | SLO | ¿Cumple? |
|---|---|---|---|---|---|---|---|
| listado | 2.96 ms | 12.30 ms | 19.18 ms | 27.00 ms | 0% | p95 < 300 ms | Sí |
| detalle | 1.86 ms | 2.71 ms | 4.20 ms | 14.51 ms | 0% | p95 < 300 ms | Sí |
| búsqueda | 34.16 ms | **538.20 ms** | 544.95 ms | 579.20 ms | 0% | p95 < 300 ms | **No** |
| **Global** | 2.60 ms | 50.95 ms | 538.19 ms | 579.20 ms | 0% | — | — |

El promedio global fue 27.75 ms. k6 terminó con código de salida 99 («thresholds on metrics 'http_req_duration{endpoint:busqueda}' have been crossed»).

## 4. Hallazgos

- La búsqueda tiene dos comportamientos: la mediana es 34 ms, pero el p90 ya es 536 ms. No es una degradación gradual: algunas búsquedas son siempre lentas.
- Por término (etiqueta `termino`):

| Término | Resultados | med |
|---|---|---|
| `a` | 34 | 536.42 ms |
| `smart` | 3 | 50.19 ms |
| `mouse` | 2 | 34.25 ms |
| `teclado` | 1 | 18.79 ms |
| `audio` | 0 | 3.44 ms |

- La latencia crece con la cantidad de resultados, unos 15 ms por resultado, aunque la página muestra como máximo 20.
- Con esta carga no hubo errores, y las búsquedas lentas no afectaron al listado ni al detalle.

## 5. Causa probable

En `app/routes/products.py`, cuando hay `search` y no hay `sort`, la función `relevance()` se ejecuta **para cada resultado antes de paginar**. Cada llamada hace una consulta a la base (patrón N+1) y espera 15 ms por una consulta simulada a un servicio de recomendaciones. Con 34 resultados: 34 × 15 ms ≈ 510 ms, más la consulta inicial. Coincide con la medición (536 ms).

Confirmación: `GET /api/products?search=a` tardó 534 ms y `GET /api/products?search=a&sort=price_asc`, que no llama a `relevance()`, 3 ms (una solicitud de cada una, sin carga).

## 6. Recomendaciones

1. Calcular la popularidad en **una sola consulta** agregada (`GROUP BY product_id`) en lugar de una por producto.
2. Pedir la relevancia al servicio externo **una vez por lote** o guardarla en caché, en lugar de una llamada por producto.
3. Calcular la relevancia **solo para la página** que se devuelve, si el orden lo permite.
4. Comprobarlo con el mismo script: el threshold de la búsqueda debe pasar y el p95 de `termino:a` debe bajar a valores cercanos a los de `teclado`.

## 7. Limitaciones

- Entorno local: k6 y la app compiten por el mismo equipo; los números absolutos no representan producción.
- 1 minuto y 15 iteraciones/s: no es una prueba de estrés ni de resistencia (*soak*).
- Datos base pequeños (38 productos). Con un catálogo real, la búsqueda con muchos resultados sería mucho más lenta.
- La carga de referencia es un supuesto: falta la respuesta de negocio (ver `perf/slo.md`).

## 8. Uso de IA

Se le pidió a Codex (`codex exec -s read-only`) que analizara solo `perf/resultados/resumen.json`, con el script y los SLO, sin leer el código de la app. Respondió:

- Listado y detalle cumplen; la búsqueda no (p95 de 538 ms). Correcto, coincide con la tabla.
- «El p95 global de 50,95 ms oculta este problema al mezclar endpoints.» Correcto.
- Causa: «un coste de procesamiento dependiente del término», porque `a` tiene una mediana de 536 ms y los demás términos están por debajo de 52 ms; y aclaró que los datos «no permiten confirmar» un algoritmo o una consulta concretos.

Lo que comprobamos: los números citados coinciden con el resumen. La hipótesis de Codex era correcta pero incompleta. La relación con la **cantidad de resultados** (tabla de la sección 4) y la causa exacta salieron de contar los resultados por término y de leer `app/routes/products.py`. Lo valioso de la respuesta fue que no inventó una causa que los datos no mostraban.
