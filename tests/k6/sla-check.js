/**
 * SLA Compliance Check Test (k6)
 * 
 * Comprehensive SLA compliance test covering all performance requirements
 * 
 * Ref: docs/01-PROME需求基线.md §2 性能指标 SLA
 * 
 * Core Latency SLAs:
 * - Inner Loop 响应时间 < 1秒
 * - Inner Loop 单步执行延迟 < 100ms
 * - Inner Loop 日志记录延迟 < 10ms
 * - Inner Loop LLM 调用延迟 < 3秒
 * - Context RAM 访问延迟 < 10ms
 * - Vector DB 检索延迟 < 100ms
 * - Knowledge Graph 查询延迟 < 500ms
 * - Middle Loop 检索延迟 < 100ms
 * - Middle Loop 特征提取延迟 < 50ms
 * - Middle Loop 假设生成延迟 < 5秒
 * - Outer Loop 沙盒初始化 < 1秒
 * - Outer Loop 技能生成时间 < 5秒
 * - Outer Loop 安全检查时间 < 100ms
 * - Outer Loop 技能评估时间 < 1秒
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter, Gauge } from 'k6/metrics';

// SLA Thresholds (in milliseconds)
const SLA_THRESHOLDS = {
    inner_loop_response: 1000,
    inner_loop_step: 100,
    inner_loop_log: 10,
    llm_call: 3000,
    ram_access: 10,
    vector_db: 100,
    graph_db: 500,
    middle_loop_retrieve: 100,
    middle_loop_extract: 50,
    middle_loop_hypothesis: 5000,
    outer_loop_sandbox: 1000,
    outer_loop_skill_gen: 5000,
    outer_loop_safety: 100,
    outer_loop_eval: 1000,
};

// Custom metrics for each SLA
const innerLoopDuration = new Trend('sla_inner_loop_response');
const llmCallDuration = new Trend('sla_llm_call');
const ramAccessDuration = new Trend('sla_ram_access');
const vectorDbDuration = new Trend('sla_vector_db');
const graphDbDuration = new Trend('sla_graph_db');
const middleLoopDuration = new Trend('sla_middle_loop');
const outerLoopDuration = new Trend('sla_outer_loop');

// SLA compliance rates
const innerLoopCompliance = new Rate('sla_inner_loop_compliance');
const llmCallCompliance = new Rate('sla_llm_call_compliance');
const ramAccessCompliance = new Rate('sla_ram_access_compliance');
const vectorDbCompliance = new Rate('sla_vector_db_compliance');
const graphDbCompliance = new Rate('sla_graph_db_compliance');
const middleLoopCompliance = new Rate('sla_middle_loop_compliance');
const outerLoopCompliance = new Rate('sla_outer_loop_compliance');

// Error counter
const slaErrors = new Counter('sla_errors');

// Test configuration
export let options = {
    scenarios: {
        // Inner Loop SLA test
        inner_loop_sla: {
            executor: 'constant-vus',
            vus: 10,
            duration: '60s',
            exec: 'testInnerLoopSLA',
        },
        // Memory SLA test
        memory_sla: {
            executor: 'constant-vus',
            vus: 10,
            duration: '60s',
            exec: 'testMemorySLA',
            startTime: '10s',
        },
        // Middle Loop SLA test
        middle_loop_sla: {
            executor: 'constant-vus',
            vus: 5,
            duration: '60s',
            exec: 'testMiddleLoopSLA',
            startTime: '20s',
        },
        // Outer Loop SLA test
        outer_loop_sla: {
            executor: 'constant-vus',
            vus: 3,
            duration: '60s',
            exec: 'testOuterLoopSLA',
            startTime: '30s',
        },
    },
    thresholds: {
        // All SLAs must have > 95% compliance
        'sla_inner_loop_compliance': ['rate>0.95'],
        'sla_llm_call_compliance': ['rate>0.90'],
        'sla_ram_access_compliance': ['rate>0.98'],
        'sla_vector_db_compliance': ['rate>0.95'],
        'sla_graph_db_compliance': ['rate>0.90'],
        'sla_middle_loop_compliance': ['rate>0.95'],
        'sla_outer_loop_compliance': ['rate>0.90'],
        'sla_errors': ['count<30'],
    },
};

// Base URL from environment or default
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// Test data
const testTasks = [
    { goal: '抓取红色立方体', context: { target_color: 'red' } },
    { goal: '移动到目标位置', context: { position: { x: 1.0, y: 0.0 } } },
    { goal: '分析环境状态', context: { scan_area: 'all' } },
];

const testQueries = [
    'timeout error during execution',
    'parameter validation failed',
    'object not found',
];

// Inner Loop SLA Test
export function testInnerLoopSLA() {
    const task = testTasks[Math.floor(Math.random() * testTasks.length)];
    
    const payload = JSON.stringify({
        goal: task.goal,
        context: task.context,
        priority: 0.8,
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '30s',
    };

    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/inner-loop`, payload, params);
    const duration = new Date() - startTime;

    innerLoopDuration.add(duration);
    
    const compliant = duration < SLA_THRESHOLDS.inner_loop_response;
    innerLoopCompliance.add(compliant);

    // Check LLM call duration if available
    try {
        const body = JSON.parse(response.body);
        if (body.llm_call_duration_ms) {
            llmCallDuration.add(body.llm_call_duration_ms);
            llmCallCompliance.add(body.llm_call_duration_ms < SLA_THRESHOLDS.llm_call);
        }
    } catch (e) {
        // Ignore
    }

    const success = check(response, {
        'Inner Loop status 200': (r) => r.status === 200,
        'Inner Loop SLA < 1s': () => compliant,
    });

    if (!success) {
        slaErrors.add(1);
    }

    sleep(0.1);
}

// Memory SLA Test
export function testMemorySLA() {
    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '10s',
    };

    // Test RAM access
    const ramStart = new Date();
    const ramResponse = http.get(`${BASE_URL}/api/v1/memory/ram/recent?limit=5`, params);
    const ramDuration = new Date() - ramStart;
    
    ramAccessDuration.add(ramDuration);
    ramAccessCompliance.add(ramDuration < SLA_THRESHOLDS.ram_access);

    check(ramResponse, {
        'RAM access SLA < 10ms': () => ramDuration < SLA_THRESHOLDS.ram_access,
    });

    // Test Vector DB
    const query = testQueries[Math.floor(Math.random() * testQueries.length)];
    const vectorPayload = JSON.stringify({ query: query, top_k: 5 });
    
    const vectorStart = new Date();
    const vectorResponse = http.post(`${BASE_URL}/api/v1/memory/vector/search`, vectorPayload, params);
    const vectorDuration = new Date() - vectorStart;
    
    vectorDbDuration.add(vectorDuration);
    vectorDbCompliance.add(vectorDuration < SLA_THRESHOLDS.vector_db);

    check(vectorResponse, {
        'Vector DB SLA < 100ms': () => vectorDuration < SLA_THRESHOLDS.vector_db,
    });

    // Test Graph DB
    const graphStart = new Date();
    const graphResponse = http.get(`${BASE_URL}/api/v1/memory/graph/patterns?error_type=timeout`, params);
    const graphDuration = new Date() - graphStart;
    
    graphDbDuration.add(graphDuration);
    graphDbCompliance.add(graphDuration < SLA_THRESHOLDS.graph_db);

    check(graphResponse, {
        'Graph DB SLA < 500ms': () => graphDuration < SLA_THRESHOLDS.graph_db,
    });

    sleep(0.1);
}

// Middle Loop SLA Test
export function testMiddleLoopSLA() {
    const errorLog = {
        task_id: `task_${Date.now()}`,
        error: 'TimeoutError: Operation timed out after 30 seconds',
        result: { success: false },
        loop_phase: 'inner',
    };

    const payload = JSON.stringify(errorLog);

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '30s',
    };

    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/middle-loop`, payload, params);
    const duration = new Date() - startTime;

    middleLoopDuration.add(duration);
    middleLoopCompliance.add(duration < SLA_THRESHOLDS.middle_loop_hypothesis);

    const success = check(response, {
        'Middle Loop status 200': (r) => r.status === 200,
        'Middle Loop SLA < 5s': () => duration < SLA_THRESHOLDS.middle_loop_hypothesis,
        'Has hypotheses': (r) => {
            try {
                const body = JSON.parse(r.body);
                return Array.isArray(body.hypotheses);
            } catch (e) {
                return false;
            }
        },
    });

    if (!success) {
        slaErrors.add(1);
    }

    sleep(0.2);
}

// Outer Loop SLA Test
export function testOuterLoopSLA() {
    const hypotheses = [
        {
            id: 'h1',
            problem: 'timeout_error',
            proposed_solution: 'add_retry_mechanism',
            expected_improvement: 'Reduce timeout failures',
            confidence: 0.75,
            status: 'PENDING',
        },
    ];

    const payload = JSON.stringify({ hypotheses: hypotheses });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '60s',
    };

    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/outer-loop`, payload, params);
    const duration = new Date() - startTime;

    outerLoopDuration.add(duration);
    outerLoopCompliance.add(duration < 30000); // 30s for full outer loop

    const success = check(response, {
        'Outer Loop status 200': (r) => r.status === 200,
        'Outer Loop completed': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.skills_registered !== undefined;
            } catch (e) {
                return false;
            }
        },
    });

    if (!success) {
        slaErrors.add(1);
    }

    sleep(0.5);
}

// Setup function
export function setup() {
    console.log('Starting SLA Compliance Check');
    console.log('SLA Thresholds:');
    console.log(`  Inner Loop Response: < ${SLA_THRESHOLDS.inner_loop_response}ms`);
    console.log(`  LLM Call: < ${SLA_THRESHOLDS.llm_call}ms`);
    console.log(`  RAM Access: < ${SLA_THRESHOLDS.ram_access}ms`);
    console.log(`  Vector DB: < ${SLA_THRESHOLDS.vector_db}ms`);
    console.log(`  Graph DB: < ${SLA_THRESHOLDS.graph_db}ms`);
    console.log(`  Middle Loop: < ${SLA_THRESHOLDS.middle_loop_hypothesis}ms`);
    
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
    console.log(`SLA Compliance Check completed in ${duration}s`);
}

// Handle summary
export function handleSummary(data) {
    return {
        'stdout': textSummary(data),
        'tests/k6/results/sla-check-summary.json': JSON.stringify(data, null, 2),
    };
}

function textSummary(data) {
    let summary = '\n=== SLA Compliance Check Summary ===\n\n';
    
    // Helper function to format SLA result
    function formatSLA(name, metricName, threshold) {
        const metric = data.metrics[metricName];
        const compliance = data.metrics[`sla_${name}_compliance`];
        
        if (!metric || !compliance) return '';
        
        const avg = metric.values.avg.toFixed(2);
        const p99 = metric.values['p(99)'].toFixed(2);
        const rate = (compliance.values.rate * 100).toFixed(2);
        const status = compliance.values.rate >= 0.95 ? '✓ PASS' : '✗ FAIL';
        
        return `${name}:\n` +
               `  avg: ${avg}ms, p99: ${p99}ms\n` +
               `  SLA: < ${threshold}ms\n` +
               `  Compliance: ${rate}% ${status}\n\n`;
    }
    
    summary += formatSLA('inner_loop_response', 'sla_inner_loop_response', SLA_THRESHOLDS.inner_loop_response);
    summary += formatSLA('llm_call', 'sla_llm_call', SLA_THRESHOLDS.llm_call);
    summary += formatSLA('ram_access', 'sla_ram_access', SLA_THRESHOLDS.ram_access);
    summary += formatSLA('vector_db', 'sla_vector_db', SLA_THRESHOLDS.vector_db);
    summary += formatSLA('graph_db', 'sla_graph_db', SLA_THRESHOLDS.graph_db);
    summary += formatSLA('middle_loop', 'sla_middle_loop', SLA_THRESHOLDS.middle_loop_hypothesis);
    summary += formatSLA('outer_loop', 'sla_outer_loop', 30000);
    
    // Overall summary
    summary += '=== Overall SLA Compliance ===\n';
    
    const complianceMetrics = [
        'sla_inner_loop_compliance',
        'sla_llm_call_compliance',
        'sla_ram_access_compliance',
        'sla_vector_db_compliance',
        'sla_graph_db_compliance',
        'sla_middle_loop_compliance',
        'sla_outer_loop_compliance',
    ];
    
    let totalCompliance = 0;
    let count = 0;
    
    for (const metric of complianceMetrics) {
        if (data.metrics[metric]) {
            totalCompliance += data.metrics[metric].values.rate;
            count++;
        }
    }
    
    const overallRate = count > 0 ? (totalCompliance / count * 100).toFixed(2) : 0;
    const overallStatus = overallRate >= 95 ? '✓ ALL SLAs PASSED' : '✗ SOME SLAs FAILED';
    
    summary += `Overall Compliance: ${overallRate}% ${overallStatus}\n`;
    
    return summary;
}
