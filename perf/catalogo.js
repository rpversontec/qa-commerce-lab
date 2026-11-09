// Lab 9.1 · Carga sobre el catálogo con un modelo abierto (llegadas por segundo).
//
// Uso:  k6 run perf/catalogo.js                    (con la app corriendo en http://localhost:8000)
//       k6 run --summary-export perf/resultados/resumen.json perf/catalogo.js
//
// Cada solicitud lleva la etiqueta "endpoint" para poder poner un threshold por endpoint
// y ver sus métricas por separado en el resumen.
import http from 'k6/http';
import { check } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

export const options = {
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  scenarios: {
    // Modelo abierto: llegan 10 iteraciones por segundo aunque el servidor se haga lento.
    navegar: {
      executor: 'constant-arrival-rate',
      exec: 'navegar',
      rate: 10,
      timeUnit: '1s',
      duration: '1m',
      preAllocatedVUs: 20,
      maxVUs: 100,
    },
    // TODO Lab 9.1: escenario "buscar" con 5 búsquedas por segundo durante 1 minuto.
  },
  thresholds: {
    http_req_failed: ['rate<0.01'], // menos de 1% de errores
    // TODO Lab 9.1: un threshold de http_req_duration por endpoint, a partir de su SLO (perf/slo.md).
    //   Ejemplo de sintaxis: 'http_req_duration{endpoint:listado}': ['p(95)<300'],
  },
};

export function navegar() {
  const pagina = 1 + Math.floor(Math.random() * 4);
  const res = http.get(`${BASE_URL}/api/products?page=${pagina}`, { tags: { endpoint: 'listado' } });
  check(res, { 'listado 200': (r) => r.status === 200 });

  const id = 1 + Math.floor(Math.random() * 38);
  const det = http.get(`${BASE_URL}/api/products/${id}`, { tags: { endpoint: 'detalle' } });
  check(det, { 'detalle 200 o 404': (r) => r.status === 200 || r.status === 404 });
}

// TODO Lab 9.1: export function buscar() que consulte /api/products?search=<término>
//   con términos variados (por ejemplo: a, audio, teclado, mouse, smart) y la etiqueta endpoint: 'busqueda'.
