/**
 * Memory Latency Performance Test (k6)
 * 
 * Tests Memory System performance against SLA requirements
 * 
 * Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
 * - Context RAM 访问延迟 < 10ms
 * - Vector DB 检索延迟 < 100ms
 * - Knowledge Graph 查询延迟 < 500ms
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';

// Custom metrics
const ramLatency = new Trend('ram_access_latency');
const vectorLatency = new Trend('vector_db_latency');
const graphLatency = new Trend('graph_db_latency');
const memorySuccessRate = new Rate('memory_success_rate');
const memoryErrors = new Counter('memory_errors');

// Test configuration
export let options = {
    scenarios: {
        // Memory read test
        memory_read: {
            executor: 'constant-vus',
            vus: 20,
            duration: '60s',
            exec: 'testMemoryRead',
        },
        // Memory write test
        memory_write: {
            executor: 'constant-vus',
            vus: 10,
            duration: '60s',
            exec: 'testMemoryWrite',
            startTime: '10s',
        },
        // Vector search test
        vector_search: {
            executor: 'ramping-vus',
            startVUs: 0,
            stages: [
                { duration: '30s', target: 15 },
                { duration: '60s', target: 15 },
                { duration: '30s', target: 0 },
            ],
            exec: 'testVectorSearch',
            startTime: '20s',
        },
        // Graph query test
        graph_query: {
            executor: 'constant-vus',
            vus: 5,
            duration: '60s',
            exec: 'testGraphQuery',
            startTime: '30s',
        },
    },
    thresholds: {
        // RAM access latency p99 < 10ms
        ram_access_latency: ['p(99)<10'],
        // Vector DB latency p99 < 100ms
        vector_db_latency: ['p(99)<100'],
        // Graph DB latency p99 < 500ms
        graph_db_latency: ['p(99)<500'],
        // Success rate > 98%
        memory_success_rate: ['rate>0.98'],
        // Error count < 20
        memory_errors: ['count<20'],
    },
};

// Base URL from environment or default
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// Test data
const testQueries = [
    'timeout error during task execution',
    'parameter validation failed',
    'object not found in environment',
    'navigation waypoint unreachable',
    'assembly sequence incomplete',
];

const testLogs = [
    {
        action_name: 'grab',
        success: true,
        expected_outcome: 'grab red cube',
        actual_feedback: { result: 'success' },
    },
    {
        action_name: 'move',
        success: false,
        expected_outcome: 'move to position',
        actual_feedback: { error: 'timeout' },
        error_delta: 'timeout after 30s',
    },
    {
        action_name: 'place',
        success: true,
        expected_outcome: 'place at target',
        actual_feedback: { result: 'success' },
    },
];

// Memory Read Test
export function testMemoryRead() {
    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '5s',
    };

    // Test RAM access
    const ramStart = new Date();
    const ramResponse = http.get(`${BASE_URL}/api/v1/memory/ram/recent?limit=10`, params);
    const ramDuration = new Date() - ramStart;
    
    ramLatency.add(ramDuration);
    
    const ramSuccess = check(ramResponse, {
        'RAM read status 200': (r) => r.status === 200,
        'RAM latency < 10ms': () => ramDuration < 10,
        'RAM has logs': (r) => {
            try {
                const body = JSON.parse(r.body);
                return Array.isArray(body.logs);
            } catch (e) {
                return false;
            }
        },
    });
    
    memorySuccessRate.add(ramSuccess);
    if (!ramSuccess) {
        memoryErrors.add(1);
    }
    
    sleep(0.05);
}

// Memory Write Test
export function testMemoryWrite() {
    const log = testLogs[Math.floor(Math.random() * testLogs.length)];
    
    const payload = JSON.stringify({
        ...log,
        timestamp: new Date().toISOString(),
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '5s',
    };

    const ramStart = new Date();
    const response = http.post(`${BASE_URL}/api/v1/memory/ram/log`, payload, params);
    const ramDuration = new Date() - ramStart;
    
    ramLatency.add(ramDuration);
    
    const success = check(response, {
        'RAM write status 200': (r) => r.status === 200 || r.status === 201,
        'RAM write latency < 10ms': () => ramDuration < 10,
        'RAM write has log_id': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.log_id !== undefined;
            } catch (e) {
                return false;
            }
        },
    });
    
    memorySuccessRate.add(success);
    if (!success) {
        memoryErrors.add(1);
    }
    
    sleep(0.1);
}

// Vector Search Test
export function testVectorSearch() {
    const query = testQueries[Math.floor(Math.random() * testQueries.length)];
    
    const payload = JSON.stringify({
        query: query,
        top_k: 5,
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '10s',
    };

    const vectorStart = new Date();
    const response = http.post(`${BASE_URL}/api/v1/memory/vector/search`, payload, params);
    const vectorDuration = new Date() - vectorStart;
    
    vectorLatency.add(vectorDuration);
    
    const success = check(response, {
        'Vector search status 200': (r) => r.status === 200,
        'Vector latency < 100ms': () => vectorDuration < 100,
        'Vector has results': (r) => {
            try {
                const body = JSON.parse(r.body);
                return Array.isArray(body.results);
            } catch (e) {
                return false;
            }
        },
    });
    
    memorySuccessRate.add(success);
    if (!success) {
        memoryErrors.add(1);
    }
    
    sleep(0.1);
}

// Graph Query Test
export function testGraphQuery() {
    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '10s',
    };

    // Test different graph queries
    const queries = [
        `${BASE_URL}/api/v1/memory/graph/patterns?error_type=timeout`,
        `${BASE_URL}/api/v1/memory/graph/relations?node_type=action`,
        `${BASE_URL}/api/v1/memory/graph/path?from=error&to=solution`,
    ];

    const query = queries[Math.floor(Math.random() * queries.length)];
    
    const graphStart = new Date();
    const response = http.get(query, params);
    const graphDuration = new Date() - graphStart;
    
    graphLatency.add(graphDuration);
    
    const success = check(response, {
        'Graph query status 200': (r) => r.status === 200,
        'Graph latency < 500ms': () => graphDuration < 500,
        'Graph has data': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.data !== undefined || body.patterns !== undefined;
            } catch (e) {
                return false;
            }
        },
    });
    
    memorySuccessRate.add(success);
    if (!success) {
        memoryErrors.add(1);
    }
    
    sleep(0.2);
}

// Setup function
export function setup() {
    console.log('Starting Memory Latency performance test');
    
    // Health check
    const healthResponse = http.get(`${BASE_URL}/health`);
    check(healthResponse, {
        'health check passed': (r) => r.status === 200,
    });
    
    return { startTime: new Date() };
}

// Teardown function
export function teardown(data) {
    const duration = (new Date() - data.startTime) / 1000;
    console.log(`Memory Latency test completed in ${duration}s`);
}

// Handle summary
export function handleSummary(data) {
    return {
        'stdout': textSummary(data, { indent: ' ', enableColors: true }),
        'tests/k6/results/memory-latency-summary.json': JSON.stringify(data, null, 2),
    };
}

function textSummary(data, options) {
    const indent = options.indent || '';
    
    let summary = '\n' + indent + '=== Memory Latency Performance Test Summary ===\n\n';
    
    // RAM metrics
    if (data.metrics.ram_access_latency) {
        summary += indent + 'Context RAM Access Latency:\n';
        summary += indent + `  avg: ${data.metrics.ram_access_latency.values.avg.toFixed(2)}ms\n`;
        summary += indent + `  p(99): ${data.metrics.ram_access_latency.values['p(99)'].toFixed(2)}ms\n`;
        summary += indent + `  SLA: < 10ms\n`;
    }
    
    // Vector DB metrics
    if (data.metrics.vector_db_latency) {
        summary += '\n' + indent + 'Vector DB Search Latency:\n';
        summary += indent + `  avg: ${data.metrics.vector_db_latency.values.avg.toFixed(2)}ms\n`;
        summary += indent + `  p(99): ${data.metrics.vector_db_latency.values['p(99)'].toFixed(2)}ms\n`;
        summary += indent + `  SLA: < 100ms\n`;
    }
    
    // Graph DB metrics
    if (data.metrics.graph_db_latency) {
        summary += '\n' + indent + 'Knowledge Graph Query Latency:\n';
        summary += indent + `  avg: ${data.metrics.graph_db_latency.values.avg.toFixed(2)}ms\n`;
        summary += indent + `  p(99): ${data.metrics.graph_db_latency.values['p(99)'].toFixed(2)}ms\n`;
        summary += indent + `  SLA: < 500ms\n`;
    }
    
    // Success rate
    if (data.metrics.memory_success_rate) {
        summary += '\n' + indent + 'Success Rate:\n';
        summary += indent + `  ${(data.metrics.memory_success_rate.values.rate * 100).toFixed(2)}%\n`;
    }
    
    return summary;
}
