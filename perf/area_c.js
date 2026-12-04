// Componente 8 de la integradora · Área C (Carrito y cupones) · solución de referencia
//
// Uso (con la app corriendo en http://localhost:8000, y SOLO este escenario a la vez):
//   k6 run --summary-export perf/resultados/area_c.json perf/area_c.js
//
// SLO de referencia: p95 < 300 ms y menos de 1% de errores, con 5 consultas del carrito por segundo.
// Medición del instructor (4 dic 2026, k6 v2.3.0, 1 min, base de datos en C:/cursos): p95 6 ms, 0% de errores.
import http from 'k6/http';
import { check } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const JSON_H = { 'Content-Type': 'application/json' };

export const options = {
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  scenarios: {
    carrito: {
      executor: 'constant-arrival-rate', // modelo abierto
      exec: 'carrito',
      rate: 5,
      timeUnit: '1s',
      duration: '1m',
      preAllocatedVUs: 10,
      maxVUs: 50,
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    'http_req_duration{endpoint:carrito}': ['p(95)<300'],
  },
};

// Inicia sesión una sola vez, antes de la carga. Usuarios del seed (contraseña Password123).
function iniciarSesion(email) {
  const res = http.post(`${BASE_URL}/api/auth/login`, JSON.stringify({ email, password: 'Password123' }), { headers: JSON_H });
  check(res, { 'setup: login 200': (r) => r.status === 200 });
  return res.json('token');
}
const conToken = (token, endpoint) => ({ headers: { ...JSON_H, Authorization: `Bearer ${token}` }, tags: { endpoint } });

export function setup() {
  const token = iniciarSesion('ana.garcia@example.com');
  // Un producto en el carrito para que la consulta no venga vacía.
  http.post(`${BASE_URL}/api/cart/items`, JSON.stringify({ product_id: 1, quantity: 1 }), conToken(token, 'setup'));
  return { token };
}

export function carrito(data) {
  const res = http.get(`${BASE_URL}/api/cart`, conToken(data.token, 'carrito'));
  check(res, { 'carrito 200': (r) => r.status === 200 });
}
