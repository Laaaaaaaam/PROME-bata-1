/**
 * Inner Loop Performance Test (k6)
 * 
 * Tests Inner Loop performance against SLA requirements
 * 
 * Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
 * - Inner Loop 响应时间 < 1秒
 * - Inner Loop 单步执行延迟 < 100ms
 * - Inner Loop 日志记录延迟 < 10ms
 * - Inner Loop LLM 调用延迟 < 3秒
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';

// Custom metrics
const innerLoopSuccessRate = new Rate('inner_loop_success_rate');
const innerLoopDuration = new Trend('inner_loop_duration');
const innerLoopErrors = new Counter('inner_loop_errors');
const llmCallDuration = new Trend('llm_call_duration');

// Test configuration
export let options = {
    scenarios: {
        // Constant load test
        constant_load: {
            executor: 'constant-vus',
            vus: 10,
            duration: '60s',
            gracefulStop: '10s',
        },
        // Ramp-up test
        ramp_up: {
            executor: 'ramping-vus',
            startVUs: 0,
            stages: [
                { duration: '30s', target: 20 },
                { duration: '60s', target: 20 },
                { duration: '30s', target: 0 },
            ],
            gracefulRampDown: '10s',
        },
    },
    thresholds: {
        // Inner Loop response time < 1s (p99)
        http_req_duration: ['p(99)<1000'],
        // Success rate > 95%
        inner_loop_success_rate: ['rate>0.95'],
        // Inner Loop duration p99 < 1000ms
        inner_loop_duration: ['p(99)<1000'],
        // Error rate < 5%
        inner_loop_errors: ['count<50'],
        // LLM call duration p99 < 3000ms
        llm_call_duration: ['p(99)<3000'],
    },
};

// Base URL from environment or default
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// Test data
const testTasks = [
    { goal: '抓取红色立方体', context: { target_color: 'red' } },
    { goal: '移动到目标位置', context: { position: { x: 1.0, y: 0.0, z: 0.0 } } },
    { goal: '分析环境状态', context: { scan_area: 'all' } },
    { goal: '执行分类任务', context: { task_type: 'sorting' } },
    { goal: '导航到路径点', context: { waypoint_id: 'wp_001' } },
];

export default function () {
    // Select random test task
    const task = testTasks[Math.floor(Math.random() * testTasks.length)];
    
    // Create task payload
    const payload = JSON.stringify({
        goal: task.goal,
        context: task.context,
        priority: Math.random() * 0.5 + 0.5, // 0.5 - 1.0
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '30s',
    };

    // Submit task to Inner Loop endpoint
    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/inner-loop`, payload, params);
    const endTime = new Date();
    const duration = endTime - startTime;

    // Record metrics
    innerLoopDuration.add(duration);

    // Check response
    const success = check(response, {
        'status is 200': (r) => r.status === 200 || r.status === 201,
        'response time < 1s': (r) => r.timings.duration < 1000,
        'has task_id': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.task_id !== undefined;
            } catch (e) {
                return false;
            }
        },
        'has success field': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.success !== undefined;
            } catch (e) {
                return false;
            }
        },
        'loop_phase is inner': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.loop_phase === 'inner';
            } catch (e) {
                return false;
            }
        },
    });

    innerLoopSuccessRate.add(success);

    if (!success) {
        innerLoopErrors.add(1);
        console.log(`Inner Loop failed: ${response.status} - ${response.body}`);
    }

    // Check LLM call duration if available in response
    try {
        const body = JSON.parse(response.body);
        if (body.llm_call_duration_ms) {
            llmCallDuration.add(body.llm_call_duration_ms);
        }
    } catch (e) {
        // Ignore parsing errors
    }

    // Small delay between requests
    sleep(0.1);
}

// Setup function - runs once per VU
export function setup() {
    console.log('Starting Inner Loop performance test');
    
    // Health check
    const healthResponse = http.get(`${BASE_URL}/health`);
    check(healthResponse, {
        'health check passed': (r) => r.status === 200,
    });
    
    return { startTime: new Date() };
}

// Teardown function - runs once after all VUs finish
export function teardown(data) {
    const duration = (new Date() - data.startTime) / 1000;
    console.log(`Inner Loop test completed in ${duration}s`);
}

// Handle summary
export function handleSummary(data) {
    return {
        'stdout': textSummary(data, { indent: ' ', enableColors: true }),
        'tests/k6/results/inner-loop-summary.json': JSON.stringify(data, null, 2),
    };
}

function textSummary(data, options) {
    const indent = options.indent || '';
    const colors = options.enableColors || false;
    
    let summary = '\n' + indent + '=== Inner Loop Performance Test Summary ===\n\n';
    
    // HTTP metrics
    if (data.metrics.http_req_duration) {
        summary += indent + 'HTTP Request Duration:\n';
        summary += indent + `  avg: ${data.metrics.http_req_duration.values.avg.toFixed(2)}ms\n`;
        summary += indent + `  p(90): ${data.metrics.http_req_duration.values['p(90)'].toFixed(2)}ms\n`;
        summary += indent + `  p(95): ${data.metrics.http_req_duration.values['p(95)'].toFixed(2)}ms\n`;
        summary += indent + `  p(99): ${data.metrics.http_req_duration.values['p(99)'].toFixed(2)}ms\n`;
    }
    
    // Custom metrics
    if (data.metrics.inner_loop_duration) {
        summary += '\n' + indent + 'Inner Loop Duration:\n';
        summary += indent + `  avg: ${data.metrics.inner_loop_duration.values.avg.toFixed(2)}ms\n`;
        summary += indent + `  p(99): ${data.metrics.inner_loop_duration.values['p(99)'].toFixed(2)}ms\n`;
    }
    
    if (data.metrics.inner_loop_success_rate) {
        summary += '\n' + indent + 'Success Rate:\n';
        summary += indent + `  ${(data.metrics.inner_loop_success_rate.values.rate * 100).toFixed(2)}%\n`;
    }
    
    return summary;
}
