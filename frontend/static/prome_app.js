/**
 * PROME GUI - 前端应用
 * Vue 3 应用程序
 */

const { createApp, ref, computed, onMounted, onUnmounted, watch } = Vue;

const app = createApp({
    setup() {
        // 导航配置
        const navSections = ref([
            {
                title: '概览',
                items: [
                    { id: 'overview', name: '仪表板', icon: 'fas fa-th-large' }
                ]
            },
            {
                title: '核心功能',
                items: [
                    { id: 'threeloop', name: '三环循环', icon: 'fas fa-sync-alt' },
                    { id: 'tasks', name: '任务管理', icon: 'fas fa-tasks' },
                    { id: 'memory', name: '记忆系统', icon: 'fas fa-brain' },
                    { id: 'skills', name: '技能库', icon: 'fas fa-tools' }
                ]
            },
            {
                title: '学习与优化',
                items: [
                    { id: 'learning', name: '自主学习', icon: 'fas fa-graduation-cap' },
                    { id: 'rl', name: '强化学习', icon: 'fas fa-chart-line' },
                    { id: 'llm', name: 'LLM管理', icon: 'fas fa-robot' },
                    { id: 'performance', name: '性能分析', icon: 'fas fa-tachometer-alt' }
                ]
            },
            {
                title: '系统',
                items: [
                    { id: 'alerts', name: '告警日志', icon: 'fas fa-bell' },
                    { id: 'settings', name: '系统设置', icon: 'fas fa-cog' }
                ]
            }
        ]);

        // 状态变量
        const activeTab = ref('overview');
        const sidebarCollapsed = ref(false);
        const showSettings = ref(false);
        const showHelp = ref(false);
        const showNotifications = ref(false);
        const isRefreshing = ref(false);
        
        // 学习系统状态
        const learningStatus = ref({});
        const learningHistory = ref([]);
        const isLearning = ref(false);
        const newLearning = ref({
            name: '',
            type: 'tutorial',
            sourceUrl: '',
            localPath: '',
            maxPages: 10
        });

        // 系统状态
        const systemState = ref({
            running: false,
            current_phase: 'idle',
            cycle_count: 0,
            skills_learned: [],
            errors_encountered: 0,
            hypotheses_generated: 0,
            uptime: 0
        });

        // 编排器状态
        const orchestratorStatus = ref({
            total_tasks: 0,
            active_tasks: 0,
            queue_size: 0,
            running: false
        });

        // 性能指标
        const metrics = ref({
            total_tasks_submitted: 0,
            total_tasks_completed: 0,
            total_tasks_failed: 0,
            total_tasks_cancelled: 0,
            avg_wait_time: 0,
            avg_execution_time: 0,
            throughput_per_minute: 0,
            success_rate: 1,
            current_concurrent_tasks: 0
        });

        // 三环循环状态
        const threeLoopStatus = ref({
            initialized: false,
            current_phase: 'idle',
            cycle_count: 0,
            skills_learned: [],
            available_skills: []
        });

        const threeLoopEvents = ref([]);
        const isRunningThreeLoop = ref(false);

        // 资源使用
        const resources = ref({
            cpu: { percent: 0, count: 0 },
            memory: { total: 0, used: 0, percent: 0, available: 0 },
            disk: { total: 0, used: 0, percent: 0 }
        });

        // 任务相关
        const tasks = ref([]);
        const taskFilter = ref({
            status: '',
            priority: '',
            search: ''
        });
        const showSubmitModal = ref(false);
        const showTaskDetail = ref(false);
        const selectedTask = ref({});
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

        // 记忆系统
        const memoryTab = ref('logs');
        const memoryStatus = ref({});
        const memoryLogs = ref([]);
        const hypotheses = ref([]);
        const hypothesisFilter = ref('');

        // 技能
        const skills = ref([]);
        const showRegisterSkillModal = ref(false);
        const newSkill = ref({
            name: '',
            code: '',
            schema: ''
        });

        // RL状态
        const rlStatus = ref({
            tracker_available: false,
            metrics: {}
        });
        const rlVisualization = ref('');

        // LLM状态
        const llmStatus = ref({
            available: false,
            model: null,
            cache_stats: {}
        });

        // 告警
        const alerts = ref([]);

        // 配置
        const config = ref({
            max_concurrent_tasks: 10,
            enable_priority_queue: true,
            enable_dependency_resolution: true,
            enable_auto_retry: true,
            default_timeout: 300,
            max_loop_cycles: 5,
            inner_max_iterations: 5,
            outer_success_threshold: 0.7
        });

        const preferences = ref({
            theme: 'dark',
            layout: 'default',
            refresh_interval: 2,
            notifications: true,
            language: 'zh-CN',
            chart_animation: true,
            compact_mode: false,
            show_tips: true
        });

        // 三环任务配置
        const threeLoopTask = ref({
            goal: '',
            task_type: 'SORTING',
            max_cycles: 5,
            inner_iterations: 5
        });
        const showThreeLoopModal = ref(false);

        // 性能测试
        const showBenchmarkConfig = ref(false);
        const benchmarkTasks = ref(10);

        // Toast通知
        const toasts = ref([]);

        // 图表实例
        let throughputChart = null;
        let statusChart = null;
        let realtimeChart = null;
        let rlLearningChart = null;
        let eventSource = null;
        let refreshInterval = null;

        // 计算属性
        const themeClass = computed(() => preferences.value.theme);
        
        const currentPageTitle = computed(() => {
            const titles = {
                'overview': '仪表板',
                'threeloop': '三环循环',
                'tasks': '任务管理',
                'memory': '记忆系统',
                'skills': '技能库',
                'rl': '强化学习',
                'llm': 'LLM管理',
                'performance': '性能分析',
                'alerts': '告警日志',
                'settings': '系统设置'
            };
            return titles[activeTab.value] || '仪表板';
        });

        const systemStatusClass = computed(() => {
            return systemState.value.running ? 'running' : 'stopped';
        });

        const systemStatusText = computed(() => {
            return systemState.value.running ? '运行中' : '已停止';
        });

        const currentPhase = computed(() => {
            return systemState.value.current_phase || 'idle';
        });

        const loopStats = computed(() => {
            return {
                inner: currentPhase.value === 'inner' ? '执行中' : '待命',
                middle: currentPhase.value === 'middle' ? '分析中' : '待命',
                outer: currentPhase.value === 'outer' ? '验证中' : '待命'
            };
        });

        const concurrentPercent = computed(() => {
            const max = config.value.max_concurrent_tasks || 10;
            const current = orchestratorStatus.value.active_tasks || 0;
            return (current / max) * 100;
        });

        const filteredTasks = computed(() => {
            let result = tasks.value;
            
            if (taskFilter.value.status) {
                result = result.filter(t => t.status === taskFilter.value.status);
            }
            if (taskFilter.value.priority) {
                result = result.filter(t => t.priority === taskFilter.value.priority);
            }
            if (taskFilter.value.search) {
                const search = taskFilter.value.search.toLowerCase();
                result = result.filter(t => 
                    t.name.toLowerCase().includes(search) ||
                    t.task_id.toLowerCase().includes(search)
                );
            }
            
            return result;
        });

        const unreadAlerts = computed(() => {
            return alerts.value.filter(a => !a.read).length;
        });

        const recentAlerts = computed(() => {
            return alerts.value.slice(-10).reverse();
        });

        // 方法
        const toggleSidebar = () => {
            sidebarCollapsed.value = !sidebarCollapsed.value;
        };

        const toggleNotifications = () => {
            showNotifications.value = !showNotifications.value;
        };

        const showToast = (message, type = 'info') => {
            const toast = { message, type, id: Date.now() };
            toasts.value.push(toast);
            setTimeout(() => {
                const index = toasts.value.findIndex(t => t.id === toast.id);
                if (index > -1) toasts.value.splice(index, 1);
            }, 3000);
        };

        const formatTime = (timestamp) => {
            if (!timestamp) return '-';
            const date = new Date(timestamp);
            return date.toLocaleString('zh-CN', {
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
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

        const calculateExecutionTime = (task) => {
            if (!task.started_at) return '-';
            const start = new Date(task.started_at);
            const end = task.completed_at ? new Date(task.completed_at) : new Date();
            const diff = (end - start) / 1000;
            return diff.toFixed(2) + 's';
        };

        // API调用
        const fetchData = async (url, options = {}) => {
            try {
                const response = await fetch(url, {
                    headers: { 'Content-Type': 'application/json' },
                    ...options
                });
                return await response.json();
            } catch (error) {
                console.error('API Error:', error);
                showToast('请求失败: ' + error.message, 'error');
                throw error;
            }
        };

        const refreshAll = async () => {
            isRefreshing.value = true;
            try {
                await Promise.all([
                    fetchSystemStatus(),
                    fetchOrchestratorStatus(),
                    fetchMetrics(),
                    fetchResources(),
                    fetchAlerts()
                ]);
                showToast('数据已刷新', 'success');
            } catch (error) {
                console.error('Refresh error:', error);
            } finally {
                isRefreshing.value = false;
            }
        };

        const fetchSystemStatus = async () => {
            const result = await fetchData('/api/system/status');
            if (result.success) {
                systemState.value = result.data;
            }
        };

        const fetchOrchestratorStatus = async () => {
            const result = await fetchData('/api/orchestrator/status');
            if (result.success) {
                orchestratorStatus.value = result.data;
            }
        };

        const fetchMetrics = async () => {
            const result = await fetchData('/api/orchestrator/metrics');
            if (result.success) {
                metrics.value = result.data;
            }
        };

        const fetchResources = async () => {
            const result = await fetchData('/api/resources');
            if (result.success) {
                resources.value = result.data;
            }
        };

        const fetchAlerts = async () => {
            const result = await fetchData('/api/alerts');
            if (result.success) {
                alerts.value = result.data.alerts;
            }
        };

        const fetchTasks = async () => {
            const result = await fetchData('/api/tasks');
            if (result.success) {
                tasks.value = result.data.tasks;
            }
        };

        const refreshTasks = async () => {
            await fetchTasks();
            showToast('任务列表已刷新', 'success');
        };

        const fetchThreeLoopStatus = async () => {
            const result = await fetchData('/api/threeloop/status');
            if (result.success) {
                threeLoopStatus.value = result.data;
            }
        };

        const refreshThreeLoopEvents = async () => {
            const result = await fetchData('/api/threeloop/events');
            if (result.success) {
                threeLoopEvents.value = result.data.events;
            }
        };

        const fetchMemoryStatus = async () => {
            const result = await fetchData('/api/memory/status');
            if (result.success) {
                memoryStatus.value = result.data;
            }
        };

        const refreshMemoryLogs = async () => {
            const result = await fetchData('/api/memory/logs');
            if (result.success) {
                memoryLogs.value = result.data.logs;
            }
        };

        const refreshHypotheses = async () => {
            const result = await fetchData('/api/memory/hypotheses?status=' + hypothesisFilter.value);
            if (result.success) {
                hypotheses.value = result.data.hypotheses;
            }
        };

        const fetchSkills = async () => {
            const result = await fetchData('/api/skills');
            if (result.success) {
                skills.value = result.data.skills;
            }
        };

        const refreshSkills = async () => {
            await fetchSkills();
            showToast('技能列表已刷新', 'success');
        };

        const fetchRLStatus = async () => {
            const result = await fetchData('/api/rl/status');
            if (result.success) {
                rlStatus.value = result.data;
            }
        };

        const fetchLearningStatus = async () => {
            const result = await fetchData('/api/learn/capabilities');
            if (result.success) {
                learningStatus.value = result.data;
            }
        };

        const startLearning = async () => {
            if (!newLearning.value.name) {
                showToast('请输入学习名称', 'warning');
                return;
            }
            
            isLearning.value = true;
            try {
                const result = await fetchData('/api/learn/start', {
                    method: 'POST',
                    body: JSON.stringify({
                        game_name: newLearning.value.name,
                        learning_type: newLearning.value.type,
                        source_url: newLearning.value.sourceUrl || null,
                        local_path: newLearning.value.localPath || null,
                        max_pages: newLearning.value.maxPages
                    })
                });
                
                if (result.success) {
                    showToast('学习完成', 'success');
                    learningHistory.value.unshift({
                        name: newLearning.value.name,
                        type: newLearning.value.type,
                        status: result.data.success ? 'completed' : 'failed',
                        skills: result.data.skills_registered || 0,
                        time: new Date().toLocaleString()
                    });
                    newLearning.value = {
                        name: '',
                        type: 'tutorial',
                        sourceUrl: '',
                        localPath: '',
                        maxPages: 10
                    };
                    await fetchLearningStatus();
                } else {
                    const errorMsg = result.error || result.detail || '未知错误';
                    showToast('学习失败: ' + errorMsg, 'error');
                    learningHistory.value.unshift({
                        name: newLearning.value.name,
                        type: newLearning.value.type,
                        status: 'error',
                        skills: 0,
                        time: new Date().toLocaleString()
                    });
                }
            } catch (error) {
                console.error('Learning request failed:', error);
                showToast('学习请求失败: ' + error.message, 'error');
                learningHistory.value.unshift({
                    name: newLearning.value.name,
                    type: newLearning.value.type,
                    status: 'error',
                    skills: 0,
                    time: new Date().toLocaleString()
                });
            } finally {
                isLearning.value = false;
            }
        };

        const fetchLLMStatus = async () => {
            const result = await fetchData('/api/llm/status');
            if (result.success) {
                llmStatus.value = result.data;
            }
        };

        const fetchConfig = async () => {
            const result = await fetchData('/api/config');
            if (result.success) {
                config.value = { ...config.value, ...result.data.system };
                preferences.value = { ...preferences.value, ...result.data.preferences };
            }
        };

        // 系统控制
        const startSystem = async () => {
            const result = await fetchData('/api/system/start', { method: 'POST' });
            if (result.success) {
                showToast('系统已启动', 'success');
                await fetchSystemStatus();
            }
        };

        const stopSystem = async () => {
            const result = await fetchData('/api/system/stop', { method: 'POST' });
            if (result.success) {
                showToast('系统已停止', 'success');
                await fetchSystemStatus();
            }
        };

        // 任务操作
        const submitTask = async () => {
            const result = await fetchData('/api/tasks', {
                method: 'POST',
                body: JSON.stringify(newTask.value)
            });
            if (result.success) {
                showToast('任务已提交', 'success');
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
                await fetchTasks();
            }
        };

        const viewTask = async (task) => {
            const result = await fetchData('/api/tasks/' + task.task_id);
            if (result.success) {
                selectedTask.value = result.data;
                showTaskDetail.value = true;
            }
        };

        const cancelTask = async (taskId) => {
            const result = await fetchData('/api/tasks/' + taskId + '/cancel', { method: 'POST' });
            if (result.success) {
                showToast('任务已取消', 'success');
                await fetchTasks();
            }
        };

        // 三环循环操作
        const runThreeLoopTask = async () => {
            if (!threeLoopTask.value.goal) {
                showToast('请输入任务目标', 'warning');
                return;
            }
            
            isRunningThreeLoop.value = true;
            const result = await fetchData('/api/threeloop/run', {
                method: 'POST',
                body: JSON.stringify(threeLoopTask.value)
            });
            
            if (result.success) {
                showToast('三环循环任务已启动', 'success');
                showThreeLoopModal.value = false;
            }
            
            setTimeout(() => {
                isRunningThreeLoop.value = false;
            }, 3000);
        };

        const runThreeLoopTaskFromModal = () => {
            runThreeLoopTask();
        };

        // 技能操作
        const registerSkill = async () => {
            const result = await fetchData('/api/skills/register', {
                method: 'POST',
                body: JSON.stringify(newSkill.value)
            });
            if (result.success) {
                showToast('技能已注册', 'success');
                showRegisterSkillModal.value = false;
                newSkill.value = { name: '', code: '', schema: '' };
                await fetchSkills();
            }
        };

        // 性能测试
        const runBenchmark = () => {
            showBenchmarkConfig.value = !showBenchmarkConfig.value;
        };

        const startBenchmark = async () => {
            const result = await fetchData('/api/benchmark', {
                method: 'POST',
                body: JSON.stringify({ num_tasks: benchmarkTasks.value })
            });
            if (result.success) {
                showToast('性能测试已启动', 'success');
                showBenchmarkConfig.value = false;
            }
        };

        // 告警操作
        const clearAlerts = async () => {
            const result = await fetchData('/api/alerts/clear', { method: 'POST' });
            if (result.success) {
                showToast('告警已清除', 'success');
                alerts.value = [];
            }
        };

        // 设置操作
        const saveSettings = async () => {
            const result = await fetchData('/api/config', {
                method: 'PUT',
                body: JSON.stringify({
                    system: config.value,
                    preferences: preferences.value
                })
            });
            if (result.success) {
                showToast('设置已保存', 'success');
                showSettings.value = false;
            }
        };

        const resetSettings = () => {
            config.value = {
                max_concurrent_tasks: 10,
                enable_priority_queue: true,
                enable_dependency_resolution: true,
                enable_auto_retry: true,
                default_timeout: 300,
                max_loop_cycles: 5,
                inner_max_iterations: 5,
                outer_success_threshold: 0.7
            };
            preferences.value = {
                theme: 'dark',
                layout: 'default',
                refresh_interval: 2,
                notifications: true,
                language: 'zh-CN',
                chart_animation: true,
                compact_mode: false,
                show_tips: true
            };
            showToast('设置已重置', 'info');
        };

        // 初始化图表
        const initCharts = () => {
            // 吞吐量图表
            const throughputCtx = document.getElementById('throughputChart');
            if (throughputCtx) {
                throughputChart = new Chart(throughputCtx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [{
                            label: '任务吞吐量',
                            data: [],
                            borderColor: '#6366f1',
                            backgroundColor: 'rgba(99, 102, 241, 0.1)',
                            fill: true,
                            tension: 0.4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: { display: false },
                            y: { beginAtZero: true }
                        }
                    }
                });
            }

            // 状态分布图表
            const statusCtx = document.getElementById('statusChart');
            if (statusCtx) {
                statusChart = new Chart(statusCtx, {
                    type: 'doughnut',
                    data: {
                        labels: ['已完成', '运行中', '失败', '等待中'],
                        datasets: [{
                            data: [0, 0, 0, 0],
                            backgroundColor: ['#10b981', '#3b82f6', '#ef4444', '#64748b']
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: { color: '#94a3b8' }
                            }
                        }
                    }
                });
            }

            // 实时性能图表
            const realtimeCtx = document.getElementById('realtimeChart');
            if (realtimeCtx) {
                realtimeChart = new Chart(realtimeCtx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [
                            {
                                label: 'CPU %',
                                data: [],
                                borderColor: '#3b82f6',
                                tension: 0.4
                            },
                            {
                                label: '内存 %',
                                data: [],
                                borderColor: '#10b981',
                                tension: 0.4
                            }
                        ]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            x: { display: false },
                            y: { beginAtZero: true, max: 100 }
                        }
                    }
                });
            }

            // RL学习曲线
            const rlCtx = document.getElementById('rlLearningChart');
            if (rlCtx) {
                rlLearningChart = new Chart(rlCtx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [{
                            label: '奖励',
                            data: [],
                            borderColor: '#6366f1',
                            backgroundColor: 'rgba(99, 102, 241, 0.1)',
                            fill: true,
                            tension: 0.4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            x: { title: { display: true, text: '回合' } },
                            y: { title: { display: true, text: '奖励' } }
                        }
                    }
                });
            }
        };

        // 更新图表数据
        const updateCharts = () => {
            const now = new Date().toLocaleTimeString();
            
            if (throughputChart) {
                throughputChart.data.labels.push(now);
                throughputChart.data.datasets[0].data.push(metrics.value.throughput_per_minute);
                if (throughputChart.data.labels.length > 20) {
                    throughputChart.data.labels.shift();
                    throughputChart.data.datasets[0].data.shift();
                }
                throughputChart.update('none');
            }

            if (statusChart) {
                statusChart.data.datasets[0].data = [
                    metrics.value.total_tasks_completed,
                    orchestratorStatus.value.active_tasks,
                    metrics.value.total_tasks_failed,
                    orchestratorStatus.value.queue_size
                ];
                statusChart.update('none');
            }

            if (realtimeChart) {
                realtimeChart.data.labels.push(now);
                realtimeChart.data.datasets[0].data.push(resources.value.cpu?.percent || 0);
                realtimeChart.data.datasets[1].data.push(resources.value.memory?.percent || 0);
                if (realtimeChart.data.labels.length > 30) {
                    realtimeChart.data.labels.shift();
                    realtimeChart.data.datasets[0].data.shift();
                    realtimeChart.data.datasets[1].data.shift();
                }
                realtimeChart.update('none');
            }
        };

        // SSE连接
        const connectSSE = () => {
            if (eventSource) {
                eventSource.close();
            }
            
            eventSource = new EventSource('/api/stream');
            eventSource.onmessage = (event) => {
                const data = JSON.parse(event.data);
                if (data.error) {
                    console.error('SSE error:', data.error);
                    return;
                }
                
                systemState.value.current_phase = data.system?.phase || 'idle';
                systemState.value.cycle_count = data.system?.cycle || 0;
                orchestratorStatus.value = data.orchestrator || {};
                metrics.value = data.metrics || {};
                
                updateCharts();
            };
            eventSource.onerror = (error) => {
                console.error('SSE connection error:', error);
            };
        };

        // 定时刷新
        const startRefresh = () => {
            if (refreshInterval) {
                clearInterval(refreshInterval);
            }
            refreshInterval = setInterval(async () => {
                await Promise.all([
                    fetchResources(),
                    fetchAlerts()
                ]);
            }, preferences.value.refresh_interval * 1000);
        };

        // 生命周期
        onMounted(async () => {
            await fetchConfig();
            await refreshAll();
            await fetchTasks();
            await fetchThreeLoopStatus();
            await fetchMemoryStatus();
            await fetchSkills();
            await fetchRLStatus();
            await fetchLLMStatus();
            
            initCharts();
            connectSSE();
            startRefresh();
        });

        onUnmounted(() => {
            if (eventSource) {
                eventSource.close();
            }
            if (refreshInterval) {
                clearInterval(refreshInterval);
            }
        });

        // 监听标签页切换
        watch(activeTab, async (newTab) => {
            showNotifications.value = false;
            
            switch (newTab) {
                case 'tasks':
                    await fetchTasks();
                    break;
                case 'threeloop':
                    await fetchThreeLoopStatus();
                    await refreshThreeLoopEvents();
                    break;
                case 'memory':
                    await fetchMemoryStatus();
                    await refreshMemoryLogs();
                    await refreshHypotheses();
                    break;
                case 'skills':
                    await fetchSkills();
                    break;
                case 'rl':
                    await fetchRLStatus();
                    break;
                case 'learning':
                    await fetchLearningStatus();
                    break;
                case 'llm':
                    await fetchLLMStatus();
                    break;
                case 'alerts':
                    await fetchAlerts();
                    break;
            }
        });

        // 监听主题变化
        watch(() => preferences.value.theme, (newTheme) => {
            document.documentElement.setAttribute('data-theme', newTheme);
        });

        return {
            // 导航
            navSections,
            activeTab,
            sidebarCollapsed,
            toggleSidebar,
            
            // 显示状态
            showSettings,
            showHelp,
            showNotifications,
            isRefreshing,
            
            // 系统状态
            systemState,
            orchestratorStatus,
            metrics,
            resources,
            
            // 三环循环
            threeLoopStatus,
            threeLoopEvents,
            threeLoopTask,
            showThreeLoopModal,
            isRunningThreeLoop,
            runThreeLoopTask,
            runThreeLoopTaskFromModal,
            refreshThreeLoopEvents,
            
            // 任务
            tasks,
            taskFilter,
            filteredTasks,
            showSubmitModal,
            showTaskDetail,
            selectedTask,
            newTask,
            submitTask,
            viewTask,
            cancelTask,
            refreshTasks,
            
            // 记忆系统
            memoryTab,
            memoryStatus,
            memoryLogs,
            hypotheses,
            hypothesisFilter,
            refreshMemoryLogs,
            refreshHypotheses,
            
            // 技能
            skills,
            showRegisterSkillModal,
            newSkill,
            registerSkill,
            refreshSkills,
            
            // RL
            rlStatus,
            rlVisualization,
            
            // 学习系统
            learningStatus,
            learningHistory,
            isLearning,
            newLearning,
            fetchLearningStatus,
            startLearning,
            
            // LLM
            llmStatus,
            
            // 告警
            alerts,
            unreadAlerts,
            recentAlerts,
            clearAlerts,
            
            // 配置
            config,
            preferences,
            saveSettings,
            resetSettings,
            
            // 性能测试
            showBenchmarkConfig,
            benchmarkTasks,
            runBenchmark,
            startBenchmark,
            
            // Toast
            toasts,
            
            // 计算属性
            themeClass,
            currentPageTitle,
            systemStatusClass,
            systemStatusText,
            currentPhase,
            loopStats,
            concurrentPercent,
            
            // 方法
            toggleNotifications,
            refreshAll,
            startSystem,
            stopSystem,
            formatTime,
            getStatusText,
            calculateExecutionTime,
            showToast
        };
    }
});

app.mount('#app');
