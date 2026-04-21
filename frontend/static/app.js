// Prome Agent System - 前端交互逻辑

document.addEventListener('DOMContentLoaded', function() {
    const messageInput = document.getElementById('messageInput');
    const sendBtn = document.getElementById('sendBtn');
    const messageList = document.getElementById('messageList');
    const settingsBtn = document.getElementById('settingsBtn');
    const settingsPanel = document.getElementById('settingsPanel');
    const closeSettings = document.getElementById('closeSettings');
    const modelSelect = document.getElementById('modelSelect');
    const apiKeyInput = document.getElementById('apiKeyInput');
    const toggleApiKey = document.getElementById('toggleApiKey');
    const apiKeyStatus = document.getElementById('apiKeyStatus');
    const saveSettings = document.getElementById('saveSettings');

    // 自动调整文本框高度
    messageInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 120) + 'px';
        sendBtn.disabled = !this.value.trim();
    });

    // 发送按钮点击事件
    sendBtn.addEventListener('click', sendMessage);

    // 回车发送消息（Shift+Enter 换行）
    messageInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // 设置按钮点击事件
    settingsBtn.addEventListener('click', function() {
        settingsPanel.classList.toggle('show');
        loadCurrentSettings();
    });

    // 关闭设置面板
    closeSettings.addEventListener('click', function() {
        settingsPanel.classList.remove('show');
    });

    // 点击面板外部关闭
    document.addEventListener('click', function(e) {
        if (!settingsPanel.contains(e.target) && !settingsBtn.contains(e.target)) {
            settingsPanel.classList.remove('show');
        }
    });

    // 切换API密钥显示/隐藏
    toggleApiKey.addEventListener('click', function() {
        const type = apiKeyInput.getAttribute('type');
        apiKeyInput.setAttribute('type', type === 'password' ? 'text' : 'password');
        toggleApiKey.textContent = type === 'password' ? '👁️‍🗨️' : '👁️';
    });

    // 保存设置
    saveSettings.addEventListener('click', async function() {
        const model = modelSelect.value;
        const apiKey = apiKeyInput.value;

        // 验证API密钥
        if (apiKey && !validateApiKey(apiKey, model)) {
            showStatus('API密钥格式不正确', 'error');
            return;
        }

        try {
            // 调用后端API保存设置
            const response = await fetch('/api/settings', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ model, api_key: apiKey })
            });

            if (!response.ok) {
                throw new Error('保存设置失败');
            }

            const data = await response.json();

            if (data.success) {
                showStatus('设置保存成功', 'success');
                setTimeout(() => {
                    settingsPanel.classList.remove('show');
                }, 1000);
            } else {
                showStatus(data.error || '保存设置失败', 'error');
            }

        } catch (error) {
            console.error('Error:', error);
            showStatus('保存设置时发生错误', 'error');
        }
    });

    // 验证API密钥
    function validateApiKey(apiKey, model) {
        if (model.includes('gpt')) {
            // OpenAI API密钥格式验证
            return apiKey.startsWith('sk-') && apiKey.length > 20;
        } else if (model.includes('glm')) {
            // 智谱AI API密钥格式验证
            return apiKey.length > 10;
        }
        return true;
    }

    // 显示状态消息
    function showStatus(message, type) {
        apiKeyStatus.textContent = message;
        apiKeyStatus.className = `status-message ${type}`;
        
        setTimeout(() => {
            apiKeyStatus.textContent = '';
            apiKeyStatus.className = 'status-message';
        }, 3000);
    }

    // 加载当前设置
    async function loadCurrentSettings() {
        try {
            const response = await fetch('/api/settings', {
                method: 'GET'
            });

            if (response.ok) {
                const data = await response.json();
                if (data.model) {
                    modelSelect.value = data.model;
                }
                // 不自动填充API密钥，出于安全考虑
            }
        } catch (error) {
            console.error('Error loading settings:', error);
        }
    }

    // 发送消息函数
    async function sendMessage() {
        const message = messageInput.value.trim();
        if (!message) return;

        // 显示用户消息
        addMessage(message, 'user');
        
        // 清空输入框
        messageInput.value = '';
        messageInput.style.height = 'auto';
        sendBtn.disabled = true;

        // 显示加载指示器
        showTypingIndicator();

        try {
            // 调用后端 API
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message: message })
            });

            if (!response.ok) {
                throw new Error('Network response was not ok');
            }

            const data = await response.json();

            // 移除加载指示器
            removeTypingIndicator();

            // 显示 AI 回复
            addMessage(data.response, 'system');
            
        } catch (error) {
            console.error('Error:', error);
            removeTypingIndicator();
            addMessage('抱歉，发生了错误。请稍后重试。', 'system');
        }

        // 滚动到底部
        scrollToBottom();
    }

    // 添加消息到列表
    function addMessage(content, type) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}-message`;
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = type === 'user' ? '👤' : '🤖';

        const bubble = document.createElement('div');
        bubble.className = `message-bubble ${type}`;
        
        // 处理换行
        bubble.innerHTML = content.replace(/\n/g, '<br>');

        messageDiv.appendChild(avatar);
        messageDiv.appendChild(bubble);
        
        messageList.appendChild(messageDiv);
        scrollToBottom();
    }

    // 显示加载指示器
    function showTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.id = 'typing-indicator';
        typingDiv.className = 'message system-message';
        
        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = '🤖';

        const bubble = document.createElement('div');
        bubble.className = 'message-bubble system';
        
        const indicator = document.createElement('div');
        indicator.className = 'typing-indicator';
        indicator.innerHTML = '<span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span>';
        
        bubble.appendChild(indicator);
        typingDiv.appendChild(avatar);
        typingDiv.appendChild(bubble);
        
        messageList.appendChild(typingDiv);
        scrollToBottom();
    }

    // 移除加载指示器
    function removeTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.remove();
        }
    }

    // 滚动到底部
    function scrollToBottom() {
        messageList.scrollTop = messageList.scrollHeight;
    }

    // Mac 风格窗口控制按钮功能
    setupTrafficLights();
});

function setupTrafficLights() {
    const redLight = document.querySelector('.light.red');
    const yellowLight = document.querySelector('.light.yellow');
    const greenLight = document.querySelector('.light.green');

    if (redLight) {
        redLight.addEventListener('click', () => {
            console.log('Close window');
            window.close();
        });
    }

    if (yellowLight) {
        yellowLight.addEventListener('click', () => {
            console.log('Minimize window');
            // 在实际应用中可以最小化窗口
        });
    }

    if (greenLight) {
        greenLight.addEventListener('click', () => {
            console.log('Maximize window');
            // 在实际应用中可以最大化窗口
            toggleFullscreen();
        });
    }
}

function toggleFullscreen() {
    if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch(err => {
            console.log(`Error attempting to enable fullscreen: ${err.message}`);
        });
    } else {
        document.exitFullscreen();
    }
}
