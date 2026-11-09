# SLO del catálogo · Equipo <letra>

> Lab 9.1. Conviertan RNF-01 en objetivos medibles. Lo que no esté en los requisitos es una **decisión que hay que validar con negocio**: anótenla como pregunta.

## El requisito

> **RNF-01 · Rendimiento.** El sistema debe responder rápido. Las páginas del catálogo y del carrito deben cargar en menos de 2 segundos.

¿Qué le falta para poder medirlo? (con qué carga, qué percentil, en qué ventana de tiempo, qué cuenta como «cargar»)

-

## SLI y SLO por endpoint

| Endpoint | SLI (qué se mide) | SLO (meta) | Carga de referencia | Origen |
|---|---|---|---|---|
| `GET /api/products` (listado) | | | | |
| `GET /api/products/{id}` (detalle) | | | | |
| `GET /api/products?search=` (búsqueda) | | | | |
| Errores (todos) | | | | |

## Preguntas para negocio

1.
2.
