// Componente 8 de la integradora · Área D (Checkout y pago) · solución de referencia
//
// Uso (con la app corriendo en http://localhost:8000, y SOLO este escenario a la vez):
//   k6 run --summary-export perf/resultados/area_d.json perf/area_d.js
//
// SLO de referencia: p95 < 300 ms y menos de 1% de errores, con 2 órdenes por segundo.
// Medición del instructor (4 dic 2026, k6 v2.3.0, 1 min, base de datos en C:/cursos): p95 8 ms, 0% de errores.
import http from 'k6/http';
import { check } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const JSON_H = { 'Content-Type': 'application/json' };

export const options = {
  // Una conexión nueva por solicitud: si el servidor cierra una conexión inactiva justo cuando
  // k6 la reutiliza, un POST falla con «EOF» (k6 no reintenta un POST). Sin esta línea aparecen
  // unos pocos errores por minuto que no son de la app.
  noConnectionReuse: true,
  summaryTrendStats: ['avg', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
  scenarios: {
    checkout: {
      executor: 'constant-arrival-rate', // modelo abierto
      exec: 'checkout',
      rate: 2,
      timeUnit: '1s',
      duration: '1m',
      preAllocatedVUs: 10,
      maxVUs: 50,
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    'http_req_duration{endpoint:checkout}': ['p(95)<300'],
  },
};

// Inicia sesión una sola vez, antes de la carga. Usuarios del seed (contraseña Password123).
function iniciarSesion(email) {
  const res = http.post(`${BASE_URL}/api/auth/login`, JSON.stringify({ email, password: 'Password123' }), { headers: JSON_H });
  check(res, { 'setup: login 200': (r) => r.status === 200 });
  return res.json('token');
}
const conToken = (token, endpoint) => ({ headers: { ...JSON_H, Authorization: `Bearer ${token}` }, tags: { endpoint } });

// Crea órdenes pendientes de pago: no descuenta existencias ni vacía el carrito.
// Al terminar, regresen la app a su estado inicial con POST /api/test/reset.
const DIRECCION = { street: 'Calle Uno 1', neighborhood: 'Centro', city: 'Monterrey', state: 'Nuevo León', postal_code: '64000', phone: '8112345678' };

export function setup() {
  const token = iniciarSesion('ana.garcia@example.com');
  http.post(`${BASE_URL}/api/cart/items`, JSON.stringify({ product_id: 1, quantity: 1 }), conToken(token, 'setup'));
  return { token };
}

export function checkout(data) {
  const res = http.post(`${BASE_URL}/api/orders`, JSON.stringify({ address: DIRECCION }), conToken(data.token, 'checkout'));
  check(res, { 'checkout 201': (r) => r.status === 201 });
}
