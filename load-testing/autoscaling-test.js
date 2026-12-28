import http from 'k6/http';
import { check } from 'k6';

export const options = {
    noConnectionReuse: true,
    discardResponseBodies: true,

    scenarios: {
        autoscaling: {
            executor: 'ramping-arrival-rate',
            startRate: 1,
            timeUnit: '1s',
            preAllocatedVUs: 12,
            maxVUs: 30,

            stages: [
                { target: 2, duration: '30s' },
                { target: 10, duration: '30s' },
                { target: 10, duration: '120s' },
                { target: 2, duration: '30s' },
                { target: 0, duration: '30s' },
            ],
        },
    },

    thresholds: {
        http_req_failed: ['rate<0.001'],
        http_req_duration: ['p(95)<300'],
        dropped_iterations: ['count==0'],
    },
};

export default function () {
    const url =
        'http://order-api.reliabilityops.svc.cluster.local:8000/api/orders?cpu_ms=100';

    const response = http.get(url, { timeout: '5s' });

    check(response, {
        'HTTP status is 200': (r) => r.status === 200,
    });
}
