/**
 * LLM Cache Performance Test (k6)
 * 
 * Tests LLM Cache performance against SLA requirements
 * 
 * Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
 * - LLM 缓存命中后延迟 < 10ms (相同请求)
 * - LLM 缓存命中后延迟 < 100ms (相似请求)
 * - LLM API 调用缩减 60-80%
 * - L1 缓存吞吐 50000+ ops/s
 * - 分布式缓存吞吐 30000+ ops/s
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend, Counter, Gauge } from 'k6/metrics';

// Custom metrics
const cacheHitLatency = new Trend('cache_hit_latency');
const cacheMissLatency = new Trend('cache_miss_latency');
const cacheHitRate = new Rate('cache_hit_rate');
const llmCallSaved = new Counter('llm_call_saved');
const cacheThroughput = new Trend('cache_throughput');
const cacheErrors = new Counter('cache_errors');

// Test configuration
export let options = {
    scenarios: {
        // Cache hit test - repeated requests
        cache_hit_test: {
            executor: 'constant-vus',
            vus: 10,
            duration: '60s',
            exec: 'testCacheHit',
        },
        // Cache miss test - unique requests
        cache_miss_test: {
            executor: 'constant-vus',
            vus: 5,
            duration: '60s',
            exec: 'testCacheMiss',
            startTime: '10s',
        },
        // Throughput test
        throughput_test: {
            executor: 'constant-vus',
            vus: 50,
            duration: '30s',
            exec: 'testThroughput',
            startTime: '20s',
        },
        // Similarity match test
        similarity_test: {
            executor: 'constant-vus',
            vus: 10,
            duration: '60s',
            exec: 'testSimilarityMatch',
            startTime: '30s',
        },
    },
    thresholds: {
        // Cache hit latency p99 < 10ms
        cache_hit_latency: ['p(99)<10'],
        // Cache miss latency p99 < 3000ms (LLM call)
        cache_miss_latency: ['p(99)<3000'],
        // Cache hit rate > 60%
        cache_hit_rate: ['rate>0.60'],
        // Error count < 10
        cache_errors: ['count<10'],
    },
};

// Base URL from environment or default
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// Repeated prompts for cache hit test
const repeatedPrompts = [
    'What is the best way to grab a red cube?',
    'How do I navigate to waypoint A?',
    'Analyze the current environment state',
    'What actions are available for sorting tasks?',
    'Generate a plan for assembly task',
];

// Similar prompts for similarity match test
const similarPrompts = [
    ['What is the best way to grab a red cube?', 'How should I grab the red cube?'],
    ['Navigate to waypoint A', 'Go to waypoint A'],
    ['Analyze environment state', 'Check the environment status'],
    ['Available sorting actions', 'What sorting actions exist?'],
    ['Generate assembly plan', 'Create a plan for assembly'],
];

// Cache Hit Test
export function testCacheHit() {
    // Use the same prompt repeatedly to test cache hits
    const prompt = repeatedPrompts[Math.floor(Math.random() * repeatedPrompts.length)];
    
    const payload = JSON.stringify({
        prompt: prompt,
        model: 'default',
        use_cache: true,
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '10s',
    };

    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/llm/generate`, payload, params);
    const duration = new Date() - startTime;

    // Check if it was a cache hit
    let isCacheHit = false;
    try {
        const body = JSON.parse(response.body);
        isCacheHit = body.cached === true || body.cache_hit === true;
    } catch (e) {
        // Ignore parsing errors
    }

    if (isCacheHit) {
        cacheHitLatency.add(duration);
        cacheHitRate.add(true);
        llmCallSaved.add(1);
    } else {
        cacheMissLatency.add(duration);
        cacheHitRate.add(false);
    }

    const success = check(response, {
        'LLM generate status 200': (r) => r.status === 200,
        'Has response': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.response !== undefined || body.content !== undefined;
            } catch (e) {
                return false;
            }
        },
        'Cache hit latency < 10ms if cached': () => !isCacheHit || duration < 10,
    });

    if (!success) {
        cacheErrors.add(1);
    }

    sleep(0.01); // Very short sleep for throughput testing
}

// Cache Miss Test
export function testCacheMiss() {
    // Generate unique prompts to test cache misses
    const uniquePrompt = `Test prompt ${Date.now()} ${Math.random()}`;
    
    const payload = JSON.stringify({
        prompt: uniquePrompt,
        model: 'default',
        use_cache: true,
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '30s',
    };

    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/llm/generate`, payload, params);
    const duration = new Date() - startTime;

    cacheMissLatency.add(duration);
    cacheHitRate.add(false);

    const success = check(response, {
        'LLM generate status 200': (r) => r.status === 200,
        'Has response': (r) => {
            try {
                const body = JSON.parse(r.body);
                return body.response !== undefined || body.content !== undefined;
            } catch (e) {
                return false;
            }
        },
    });

    if (!success) {
        cacheErrors.add(1);
    }

    sleep(0.1);
}

// Throughput Test
export function testThroughput() {
    const prompt = repeatedPrompts[Math.floor(Math.random() * repeatedPrompts.length)];
    
    const payload = JSON.stringify({
        prompt: prompt,
        model: 'default',
        use_cache: true,
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '5s',
    };

    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/llm/generate`, payload, params);
    const duration = new Date() - startTime;

    // Calculate ops/s
    if (duration > 0) {
        cacheThroughput.add(1000 / duration);
    }

    check(response, {
        'Throughput test status 200': (r) => r.status === 200,
    });

    // No sleep - maximum throughput
}

// Similarity Match Test
export function testSimilarityMatch() {
    const pair = similarPrompts[Math.floor(Math.random() * similarPrompts.length)];
    const prompt = pair[1]; // Use the similar (not identical) prompt
    
    const payload = JSON.stringify({
        prompt: prompt,
        model: 'default',
        use_cache: true,
        similarity_threshold: 0.8,
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '10s',
    };

    const startTime = new Date();
    const response = http.post(`${BASE_URL}/api/v1/llm/generate`, payload, params);
    const duration = new Date() - startTime;

    // Check if it was a similarity match
    let isSimilarityMatch = false;
    try {
        const body = JSON.parse(response.body);
        isSimilarityMatch = body.similarity_match === true;
    } catch (e) {
        // Ignore parsing errors
    }

    if (isSimilarityMatch) {
        cacheHitLatency.add(duration);
        // Similarity match should be < 100ms
        check(response, {
            'Similarity match latency < 100ms': () => duration < 100,
        });
    }

    check(response, {
        'Similarity test status 200': (r) => r.status === 200,
    });

    sleep(0.05);
}

// Setup function
export function setup() {
    console.log('Starting LLM Cache performance test');
    
    // Warm up cache with repeated prompts
    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${__ENV.API_KEY || 'test-api-key'}`,
        },
        timeout: '30s',
    };

    for (const prompt of repeatedPrompts) {
        const payload = JSON.stringify({
            prompt: prompt,
            model: 'default',
            use_cache: true,
        });
        http.post(`${BASE_URL}/api/v1/llm/generate`, payload, params);
    }
    
    console.log('Cache warm-up completed');
    
    return { startTime: new Date() };
}

// Teardown function
export function teardown(data) {
    const duration = (new Date() - data.startTime) / 1000;
    console.log(`LLM Cache test completed in ${duration}s`);
}

// Handle summary
export function handleSummary(data) {
    return {
        'stdout': textSummary(data, { indent: ' ', enableColors: true }),
        'tests/k6/results/llm-cache-summary.json': JSON.stringify(data, null, 2),
    };
}

function textSummary(data, options) {
    const indent = options.indent || '';
    
    let summary = '\n' + indent + '=== LLM Cache Performance Test Summary ===\n\n';
    
    // Cache hit latency
    if (data.metrics.cache_hit_latency) {
        summary += indent + 'Cache Hit Latency:\n';
        summary += indent + `  avg: ${data.metrics.cache_hit_latency.values.avg.toFixed(2)}ms\n`;
        summary += indent + `  p(99): ${data.metrics.cache_hit_latency.values['p(99)'].toFixed(2)}ms\n`;
        summary += indent + `  SLA: < 10ms (same request)\n`;
    }
    
    // Cache miss latency
    if (data.metrics.cache_miss_latency) {
        summary += '\n' + indent + 'Cache Miss Latency (LLM call):\n';
        summary += indent + `  avg: ${data.metrics.cache_miss_latency.values.avg.toFixed(2)}ms\n`;
        summary += indent + `  p(99): ${data.metrics.cache_miss_latency.values['p(99)'].toFixed(2)}ms\n`;
        summary += indent + `  SLA: < 3000ms\n`;
    }
    
    // Cache hit rate
    if (data.metrics.cache_hit_rate) {
        summary += '\n' + indent + 'Cache Hit Rate:\n';
        summary += indent + `  ${(data.metrics.cache_hit_rate.values.rate * 100).toFixed(2)}%\n`;
        summary += indent + `  Target: > 60%\n`;
    }
    
    // Throughput
    if (data.metrics.cache_throughput) {
        summary += '\n' + indent + 'Cache Throughput:\n';
        summary += indent + `  avg: ${data.metrics.cache_throughput.values.avg.toFixed(0)} ops/s\n`;
        summary += indent + `  Target: > 30000 ops/s\n`;
    }
    
    // LLM calls saved
    if (data.metrics.llm_call_saved) {
        summary += '\n' + indent + 'LLM Calls Saved:\n';
        summary += indent + `  ${data.metrics.llm_call_saved.values.count} calls\n`;
    }
    
    return summary;
}
