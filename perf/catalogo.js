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
const BUSQUEDAS = ['a', 'audio', 'teclado', 'mouse', 'smart'];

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
    buscar: {
      executor: 'constant-arrival-rate',
      exec: 'buscar',
      rate: 5,
      timeUnit: '1s',
      duration: '1m',
      preAllocatedVUs: 20,
      maxVUs: 100,
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'], // menos de 1% de errores
    // SLO de perf/slo.md: el 95% de las solicitudes de cada endpoint en menos de 300 ms
    'http_req_duration{endpoint:listado}': ['p(95)<300'],
    'http_req_duration{endpoint:detalle}': ['p(95)<300'],
    'http_req_duration{endpoint:busqueda}': ['p(95)<300'],
    // Desafío del Lab 9.2: sin meta, solo para ver la búsqueda por término en el resumen
    ...Object.fromEntries(BUSQUEDAS.map((t) => [`http_req_duration{termino:${t}}`, []])),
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

export function buscar() {
  const termino = BUSQUEDAS[Math.floor(Math.random() * BUSQUEDAS.length)];
  const res = http.get(`${BASE_URL}/api/products?search=${termino}`, { tags: { endpoint: 'busqueda', termino } });
  check(res, { 'busqueda 200': (r) => r.status === 200 });
}
