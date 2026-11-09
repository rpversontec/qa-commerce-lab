# SLO del catálogo · Solución de referencia

> Lab 9.1. Lo que no está en los requisitos es una **decisión que hay que validar con negocio**.

## El requisito

> **RNF-01 · Rendimiento.** El sistema debe responder rápido. Las páginas del catálogo y del carrito deben cargar en menos de 2 segundos.

Qué le falta para poder medirlo (hueco H8):

- **Con qué carga:** no dice cuántos usuarios ni cuántas solicitudes por segundo.
- **Qué percentil:** «menos de 2 segundos» ¿siempre, en promedio o para el 95%?
- **Qué cuenta como «cargar»:** la página completa en el navegador incluye HTML, JavaScript y varias llamadas a la API. El SLO de la API tiene que ser bastante menor que 2 s.
- **En qué ventana:** ¿durante una prueba de 1 minuto, en una hora pico, en 30 días?
- **«Responder rápido»** no es medible.

## SLI y SLO por endpoint

| Endpoint | SLI (qué se mide) | SLO (meta) | Carga de referencia | Origen |
|---|---|---|---|---|
| `GET /api/products` (listado) | Latencia del servidor (`http_req_duration`) | p95 < 300 ms | 10 navegaciones/s (listado + detalle) | Decisión del equipo: presupuesto de la API dentro de los 2 s de RNF-01 |
| `GET /api/products/{id}` (detalle) | Latencia | p95 < 300 ms | Igual que el listado | Ídem |
| `GET /api/products?search=` (búsqueda) | Latencia | p95 < 300 ms | 5 búsquedas/s, términos variados | Ídem |
| Errores (todos) | Proporción de respuestas con error (`http_req_failed`) | < 1% | Toda la prueba | Decisión del equipo |

## Preguntas para negocio

1. ¿Cuál es la carga esperada en hora pico (usuarios simultáneos o solicitudes por segundo)? Los 15/s de esta prueba son un supuesto.
2. Los 2 s de RNF-01, ¿son para el 95% de las cargas de página o para todas?
3. ¿Qué tiempo de la API es aceptable dentro de esos 2 s? Proponemos 300 ms en el p95.
4. ¿La búsqueda tiene la misma meta que el listado, o se acepta que sea más lenta?
