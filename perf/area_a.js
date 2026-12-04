// Componente 8 de la integradora · Área A (Cuentas y sesión) · solución de referencia
//
// Uso (con la app corriendo en http://localhost:8000, y SOLO este escenario a la vez):
//   k6 run --summary-export perf/resultados/area_a.json perf/area_a.js
//
// SLO de referencia: p95 < 300 ms y menos de 1% de errores, con 2 inicios de sesión por segundo.
// Medición del instructor (4 dic 2026, k6 v2.3.0, 1 min, base de datos en C:/cursos): p95 92 ms, 0% de errores.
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
    login: {
      executor: 'constant-arrival-rate', // modelo abierto
      exec: 'login',
      rate: 2,
      timeUnit: '1s',
      duration: '1m',
      preAllocatedVUs: 10,
      maxVUs: 50,
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    'http_req_duration{endpoint:login}': ['p(95)<300'],
  },
};

// Siempre con la contraseña correcta: 5 intentos fallidos bloquean la cuenta (CA-02.3) y la prueba
// mediría el bloqueo, no el inicio de sesión.
export function login() {
  const res = http.post(`${BASE_URL}/api/auth/login`,
    JSON.stringify({ email: 'luis.perez@example.com', password: 'Password123' }),
    { headers: JSON_H, tags: { endpoint: 'login' } });
  check(res, { 'login 200': (r) => r.status === 200 });
}
