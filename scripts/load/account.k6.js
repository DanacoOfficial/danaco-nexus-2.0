// Nexus One — test obciążeniowy Nexus Account (NF-7: p95 < 200 ms przy 1000 żądań/s na instancję).
// Uruchamiany przez scripts/load/run-account-load.mjs z adresem usługi i kontem testowym w zmiennych środowiska.
import http from 'k6/http';
import {check} from 'k6';

const BASE = __ENV.ACCOUNT_URL;
const RATE = Number(__ENV.RATE || 1000);

export const options = {
  scenarios: {
    account_reads: {
      executor: 'constant-arrival-rate',
      rate: RATE,
      timeUnit: '1s',
      duration: __ENV.DURATION || '60s',
      preAllocatedVUs: 200,
      maxVUs: 1000,
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<200'],
    http_req_failed: ['rate<0.01'],
  },
  summaryTrendStats: ['avg', 'med', 'p(95)', 'p(99)', 'max'],
};

export function setup() {
  const response = http.post(`${BASE}/v1/auth/login`, JSON.stringify({
    identifier: __ENV.EMAIL,
    password: __ENV.PASSWORD,
    device: {name: 'k6', platform: 'linux'},
  }), {headers: {'content-type': 'application/json'}});
  check(response, {'logowanie': (r) => r.status === 200});
  return {token: response.json('tokens.accessToken')};
}

// Operacje konta najczęstsze w ruchu przeglądarki i portalu: profil, sesje, klucze JWKS.
const PATHS = ['/v1/me', '/v1/me/sessions', '/.well-known/jwks.json'];

export default function (data) {
  const path = PATHS[Math.floor(Math.random() * PATHS.length)];
  const response = http.get(`${BASE}${path}`, {headers: {authorization: `Bearer ${data.token}`}});
  check(response, {'status 200': (r) => r.status === 200});
}
