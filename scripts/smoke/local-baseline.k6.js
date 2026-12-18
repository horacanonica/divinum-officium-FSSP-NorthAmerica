import http from 'k6/http';
import { check, sleep } from 'k6';

// No external destination or runtime URL override. Ordinary, bounded traffic.
const base = 'http://127.0.0.1:18080';
const v = encodeURIComponent('Rubrics 1960 - Sacramento');
const endpoints = [
  ['home', '/'],
  ['lauds', '/cgi-bin/horas/officium.pl?command=prayLaudes&date=12-12-2026&version=' + v],
  ['missa', '/cgi-bin/missa/missa.pl?command=praySancta%20Missa&date=12-12-2026&version=' + v],
];
export const options = {
  stages: [{ target: 1, duration: '15s' }, { target: 3, duration: '30s' },
           { target: 5, duration: '30s' }, { target: 0, duration: '10s' }],
  thresholds: {
    http_req_failed: [{threshold: 'rate<0.01', abortOnFail: true, delayAbortEval: '15s'}],
    checks: ['rate>0.99'],
    'http_req_duration{endpoint:lauds}': ['p(95)<2000'],
    'http_req_duration{endpoint:missa}': ['p(95)<2000'],
  },
  maxRedirects: 0,
};
export default function () {
  const [endpoint, path] = endpoints[(__ITER + __VU) % endpoints.length];
  const res = http.get(base + path, {
    timeout: '8s', redirects: 0, tags: { endpoint },
  });
  check(res, { 'HTTP 200 HTML': r => r.status === 200 &&
      (r.headers['Content-Type'] || '').includes('text/html') });
  sleep(1);
}
