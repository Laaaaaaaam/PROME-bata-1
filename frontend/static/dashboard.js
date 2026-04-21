/**
 * 异步任务调度系统GUI前端交互
 * 使用Vue 3实现响应式界面
 */

const { createApp, ref, computed, onMounted, onUnmounted, watch } = Vue;

const API_BASE = '';

createApp({
    setup() {
        // 状态
        const activeTab = ref('overview');
        const tabs = [
            { id: 'overview', name: '概览' },
            { id: 'tasks', name: '任务管理' },
            { id: 'pools', name: '资源池' },
            { id: 'performance', name: '性能分析' },
            { id: 'alerts', name: '告警日志' }
        ];
        
        const systemStatus = ref('stopped');
        const systemStatusText = computed(() => {
            return systemStatus.value === 'running' ? '运行中' : '已停止';
        });
        
        // 数据
        const status = ref({
            total_tasks: 0,
            active_tasks: 0,
            queue_size: 0,
            waiting_tasks: 0
        });
        
        const metrics = ref({
            total_tasks_submitted: 0,
            total_tasks_completed: 0,
            total_tasks_failed: 0,
            total_tasks_cancelled: 0,
            avg_wait_time: 0,
            avg_execution_time: 0,
            throughput_per_minute: 0,
            success_rate: 0,
            current_concurrent_tasks: 0
        });
        
        const tasks = ref([]);
        const pools = ref({});
        const alerts = ref([]);
        
        const config = ref({
            max_concurrent_tasks: 10,
            enable_priority_queue: true,
            enable_dependency_resolution: true,
            enable_auto_retry: true,
            default_timeout: 300
        });
        
        const resourceUsage = ref({
            cpu: 0,
            memory: 0,
            queue: 0,
            concurrent: 0
        });
        
        // 过滤器
        const taskFilter = ref({
            status: '',
            priority: '',
            search: ''
        });
        
        // UI状态
        const showSubmitModal = ref(false);
        const showSettings = ref(false);
        const showTaskDetail = ref(false);
        const showBenchmarkConfig = ref(false);
        const selectedTask = ref({});
        const refreshInterval = ref(2);
        
        // 新任务表单
        const newTask = ref({
            name: '',
            task_type: 'COMPUTE',
            priority: 'MEDIUM',
            timeout: 300,
            retry_policy: {
                max_retries: 3,
                retry_delay: 1.0,
                exponential_backoff: true
            }
        });
        
        // 性能测试
        const benchmarkTasks = ref(10);
        
        // 图表实例
        let charts = {};
        let eventSource = null;
        let updateTimer = null;
        
        // 计算属性
        const filteredTasks = computed(() => {
            return tasks.value.filter(task => {
                if (taskFilter.value.status && task.status !== taskFilter.value.status) {
                    return false;
                }
                if (taskFilter.value.priority && task.priority !== taskFilter.value.priority) {
                    return false;
                }
                if (taskFilter.value.search) {
                    const search = taskFilter.value.search.toLowerCase();
                    return task.name.toLowerCase().includes(search) ||
                           task.task_id.toLowerCase().includes(search);
                }
                return true;
            });
        });
        
        // 方法
        const fetchData = async () => {
            try {
                const [statusRes, metricsRes, tasksRes, poolsRes] = await Promise.all([
                    fetch(`${API_BASE}/api/status`),
                    fetch(`${API_BASE}/api/metrics`),
                    fetch(`${API_BASE}/api/tasks`),
                    fetch(`${API_BASE}/api/pools`)
                ]);
                
                if (statusRes.ok) {
                    const data = await statusRes.json();
                    if (data.success) {
                        status.value = data.data;
                        systemStatus.value = 'running';
                        
                        const maxConcurrent = config.value.max_concurrent_tasks || 10;
                        resourceUsage.value.concurrent = 
                            (data.data.active_tasks / maxConcurrent) * 100;
                        resourceUsage.value.queue = 
                            Math.min((data.data.queue_size / 100) * 100, 100);
                    }
                }
                
                if (metricsRes.ok) {
                    const data = await metricsRes.json();
                    if (data.success) {
                        metrics.value = data.data;
                    }
                }
                
                if (tasksRes.ok) {
                    const data = await tasksRes.json();
                    if (data.success) {
                        tasks.value = data.data.tasks;
                    }
                }
                
                if (poolsRes.ok) {
                    const data = await poolsRes.json();
                    if (data.success) {
                        pools.value = data.data;
                    }
                }
                
                updateCharts();
            } catch (error) {
                console.error('获取数据失败:', error);
            }
        };
        
        const startEventStream = () => {
            if (eventSource) {
                eventSource.close();
            }
            
            eventSource = new EventSource(`${API_BASE}/api/stream`);
            
            eventSource.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data.status) {
                        status.value = data.status;
                    }
                    if (data.metrics) {
                        metrics.value = data.metrics;
                    }
                    updateCharts();
                } catch (error) {
                    console.error('解析事件流数据失败:', error);
                }
            };
            
            eventSource.onerror = (error) => {
                console.error('事件流错误:', error);
                systemStatus.value = 'stopped';
            };
        };
        
        const refreshTasks = () => {
            fetchData();
        };
        
        const submitTask = async () => {
            try {
                const response = await fetch(`${API_BASE}/api/tasks`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(newTask.value)
                });
                
                const data = await response.json();
                
                if (data.success) {
                    showSubmitModal.value = false;
                    newTask.value = {
                        name: '',
                        task_type: 'COMPUTE',
                        priority: 'MEDIUM',
                        timeout: 300,
                        retry_policy: {
                            max_retries: 3,
                            retry_delay: 1.0,
                            exponential_backoff: true
                        }
                    };
                    fetchData();
                    addAlert('info', `任务已提交: ${data.data.task_id}`);
                } else {
                    addAlert('error', `提交失败: ${data.error}`);
                }
            } catch (error) {
                addAlert('error', `提交失败: ${error.message}`);
            }
        };
        
        const cancelTask = async (taskId) => {
            try {
                const response = await fetch(`${API_BASE}/api/tasks/${taskId}/cancel`, {
                    method: 'POST'
                });
                
                const data = await response.json();
                
                if (data.success) {
                    fetchData();
                    addAlert('info', `任务已取消: ${taskId}`);
                } else {
                    addAlert('error', `取消失败: ${data.error}`);
                }
            } catch (error) {
                addAlert('error', `取消失败: ${error.message}`);
            }
        };
        
        const viewTask = async (taskId) => {
            try {
                const response = await fetch(`${API_BASE}/api/tasks/${taskId}`);
                const data = await response.json();
                
                if (data.success) {
                    selectedTask.value = data.data;
                    showTaskDetail.value = true;
                }
            } catch (error) {
                addAlert('error', `获取任务详情失败: ${error.message}`);
            }
        };
        
        const toggleSettings = () => {
            showSettings.value = !showSettings.value;
        };
        
        const saveConfig = async () => {
            try {
                const response = await fetch(`${API_BASE}/api/config`, {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(config.value)
                });
                
                const data = await response.json();
                
                if (data.success) {
                    addAlert('info', '配置已保存，重启后生效');
                    showSettings.value = false;
                }
            } catch (error) {
                addAlert('error', `保存配置失败: ${error.message}`);
            }
        };
        
        const runBenchmark = () => {
            showBenchmarkConfig.value = !showBenchmarkConfig.value;
        };
        
        const startBenchmark = async () => {
            try {
                const response = await fetch(`${API_BASE}/api/benchmark`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        num_tasks: benchmarkTasks.value
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    addAlert('info', `性能测试已启动，共 ${data.data.num_tasks} 个任务`);
                    showBenchmarkConfig.value = false;
                    fetchData();
                }
            } catch (error) {
                addAlert('error', `启动测试失败: ${error.message}`);
            }
        };
        
        const addAlert = (type, message) => {
            alerts.value.unshift({
                type,
                message,
                timestamp: new Date().toISOString()
            });
            
            if (alerts.value.length > 50) {
                alerts.value.pop();
            }
        };
        
        const getStatusText = (status) => {
            const statusMap = {
                'pending': '等待中',
                'queued': '已入队',
                'running': '运行中',
                'completed': '已完成',
                'failed': '已失败',
                'cancelled': '已取消',
                'retrying': '重试中'
            };
            return statusMap[status] || status;
        };
        
        const formatTime = (timeStr) => {
            if (!timeStr) return '-';
            const date = new Date(timeStr);
            return date.toLocaleString('zh-CN', {
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
        };
        
        const calculateExecutionTime = (task) => {
            if (!task.started_at) return '-';
            
            const start = new Date(task.started_at);
            const end = task.completed_at ? new Date(task.completed_at) : new Date();
            const duration = (end - start) / 1000;
            
            return `${duration.toFixed(2)}s`;
        };
        
        // 图表初始化
        const initCharts = () => {
            // 吞吐量图表
            const throughputCtx = document.getElementById('throughputChart');
            if (throughputCtx) {
                charts.throughput = new Chart(throughputCtx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [{
                            label: '吞吐量',
                            data: [],
                            borderColor: '#4F46E5',
                            backgroundColor: 'rgba(79, 70, 229, 0.1)',
                            tension: 0.4,
                            fill: true
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: {
                                display: true,
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { color: '#94A3B8' }
                            },
                            y: {
                                display: true,
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { color: '#94A3B8' }
                            }
                        }
                    }
                });
            }
            
            // 状态分布图表
            const statusCtx = document.getElementById('statusChart');
            if (statusCtx) {
                charts.status = new Chart(statusCtx, {
                    type: 'doughnut',
                    data: {
                        labels: ['已完成', '失败', '运行中', '等待中'],
                        datasets: [{
                            data: [0, 0, 0, 0],
                            backgroundColor: [
                                '#10B981',
                                '#EF4444',
                                '#F59E0B',
                                '#3B82F6'
                            ]
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: { color: '#94A3B8' }
                            }
                        }
                    }
                });
            }
            
            // 执行时间图表
            const execTimeCtx = document.getElementById('executionTimeChart');
            if (execTimeCtx) {
                charts.execTime = new Chart(execTimeCtx, {
                    type: 'bar',
                    data: {
                        labels: [],
                        datasets: [{
                            label: '执行时间 (s)',
                            data: [],
                            backgroundColor: 'rgba(59, 130, 246, 0.5)',
                            borderColor: '#3B82F6',
                            borderWidth: 1
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: {
                                display: true,
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { color: '#94A3B8' }
                            },
                            y: {
                                display: true,
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { color: '#94A3B8' }
                            }
                        }
                    }
                });
            }
            
            // 成功率图表
            const successRateCtx = document.getElementById('successRateChart');
            if (successRateCtx) {
                charts.successRate = new Chart(successRateCtx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [{
                            label: '成功率',
                            data: [],
                            borderColor: '#10B981',
                            backgroundColor: 'rgba(16, 185, 129, 0.1)',
                            tension: 0.4,
                            fill: true,
                            yAxisID: 'y'
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: {
                                display: true,
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { color: '#94A3B8' }
                            },
                            y: {
                                display: true,
                                min: 0,
                                max: 100,
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { 
                                    color: '#94A3B8',
                                    callback: value => value + '%'
                                }
                            }
                        }
                    }
                });
            }
            
            // 实时性能图表
            const realtimeCtx = document.getElementById('realtimeChart');
            if (realtimeCtx) {
                charts.realtime = new Chart(realtimeCtx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [
                            {
                                label: '吞吐量',
                                data: [],
                                borderColor: '#4F46E5',
                                tension: 0.4,
                                yAxisID: 'y'
                            },
                            {
                                label: '并发数',
                                data: [],
                                borderColor: '#F59E0B',
                                tension: 0.4,
                                yAxisID: 'y1'
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        interaction: {
                            mode: 'index',
                            intersect: false
                        },
                        plugins: {
                            legend: {
                                position: 'top',
                                labels: { color: '#94A3B8' }
                            }
                        },
                        scales: {
                            x: {
                                display: true,
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { color: '#94A3B8' }
                            },
                            y: {
                                type: 'linear',
                                display: true,
                                position: 'left',
                                grid: { color: 'rgba(255,255,255,0.1)' },
                                ticks: { color: '#94A3B8' }
                            },
                            y1: {
                                type: 'linear',
                                display: true,
                                position: 'right',
                                grid: { drawOnChartArea: false },
                                ticks: { color: '#94A3B8' }
                            }
                        }
                    }
                });
            }
        };
        
        const updateCharts = () => {
            const now = new Date().toLocaleTimeString();
            
            // 更新吞吐量图表
            if (charts.throughput) {
                const chart = charts.throughput;
                chart.data.labels.push(now);
                chart.data.datasets[0].data.push(metrics.value.throughput_per_minute);
                
                if (chart.data.labels.length > 20) {
                    chart.data.labels.shift();
                    chart.data.datasets[0].data.shift();
                }
                
                chart.update('none');
            }
            
            // 更新状态分布图表
            if (charts.status) {
                const chart = charts.status;
                chart.data.datasets[0].data = [
                    metrics.value.total_tasks_completed,
                    metrics.value.total_tasks_failed,
                    status.value.active_tasks,
                    status.value.queue_size
                ];
                chart.update('none');
            }
            
            // 更新成功率图表
            if (charts.successRate) {
                const chart = charts.successRate;
                chart.data.labels.push(now);
                chart.data.datasets[0].data.push(metrics.value.success_rate * 100);
                
                if (chart.data.labels.length > 20) {
                    chart.data.labels.shift();
                    chart.data.datasets[0].data.shift();
                }
                
                chart.update('none');
            }
            
            // 更新实时性能图表
            if (charts.realtime) {
                const chart = charts.realtime;
                chart.data.labels.push(now);
                chart.data.datasets[0].data.push(metrics.value.throughput_per_minute);
                chart.data.datasets[1].data.push(metrics.value.current_concurrent_tasks);
                
                if (chart.data.labels.length > 30) {
                    chart.data.labels.shift();
                    chart.data.datasets[0].data.shift();
                    chart.data.datasets[1].data.shift();
                }
                
                chart.update('none');
            }
        };
        
        // 生命周期
        onMounted(async () => {
            // 获取配置
            try {
                const configRes = await fetch(`${API_BASE}/api/config`);
                if (configRes.ok) {
                    const data = await configRes.json();
                    if (data.success) {
                        config.value = { ...config.value, ...data.data };
                    }
                }
            } catch (error) {
                console.error('获取配置失败:', error);
            }
            
            // 初始化数据
            await fetchData();
            
            // 初始化图表
            setTimeout(() => {
                initCharts();
            }, 100);
            
            // 启动事件流
            startEventStream();
            
            // 定时刷新
            updateTimer = setInterval(fetchData, refreshInterval.value * 1000);
        });
        
        onUnmounted(() => {
            if (eventSource) {
                eventSource.close();
            }
            if (updateTimer) {
                clearInterval(updateTimer);
            }
            
            // 销毁图表
            Object.values(charts).forEach(chart => {
                if (chart) {
                    chart.destroy();
                }
            });
        });
        
        // 监听刷新间隔变化
        watch(refreshInterval, (newVal) => {
            if (updateTimer) {
                clearInterval(updateTimer);
            }
            updateTimer = setInterval(fetchData, newVal * 1000);
        });
        
        return {
            // 状态
            activeTab,
            tabs,
            systemStatus,
            systemStatusText,
            
            // 数据
            status,
            metrics,
            tasks,
            pools,
            alerts,
            config,
            resourceUsage,
            
            // 过滤器
            taskFilter,
            filteredTasks,
            
            // UI状态
            showSubmitModal,
            showSettings,
            showTaskDetail,
            showBenchmarkConfig,
            selectedTask,
            refreshInterval,
            
            // 表单
            newTask,
            benchmarkTasks,
            
            // 方法
            refreshTasks,
            submitTask,
            cancelTask,
            viewTask,
            toggleSettings,
            saveConfig,
            runBenchmark,
            startBenchmark,
            getStatusText,
            formatTime,
            calculateExecutionTime
        };
    }
}).mount('#app');
