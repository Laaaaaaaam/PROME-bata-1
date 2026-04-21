class KnowledgeGraphVisualizer {
    constructor() {
        this.currentMode = 'causal';
        this.svg = d3.select('#graphCanvas');
        this.width = window.innerWidth - 300;
        this.height = window.innerHeight - 60;
        
        this.svg.attr('width', this.width).attr('height', this.height);
        
        this.g = this.svg.append('g');
        
        this.simulation = d3.forceSimulation()
            .force('link', d3.forceLink().id(d => d.id).distance(150))
            .force('charge', d3.forceManyBody().strength(-500))
            .force('center', d3.forceCenter(this.width / 2, this.height / 2))
            .force('collision', d3.forceCollide().radius(50));
        
        this.zoom = d3.zoom()
            .scaleExtent([0.1, 4])
            .on('zoom', (event) => {
                this.g.attr('transform', event.transform);
            });
        
        this.svg.call(this.zoom);
        
        this.nodes = [];
        this.links = [];
        
        this.initEventListeners();
        this.loadStatistics();
        this.loadGraphData();
    }
    
    initEventListeners() {
        document.querySelectorAll('.mode-tab').forEach(tab => {
            tab.addEventListener('click', (e) => {
                document.querySelectorAll('.mode-tab').forEach(t => t.classList.remove('active'));
                e.target.classList.add('active');
                this.currentMode = e.target.dataset.mode;
                this.switchMode();
            });
        });
        
        document.getElementById('createEntityBtn').addEventListener('click', () => this.createCausalEntity());
        document.getElementById('createRelationBtn').addEventListener('click', () => this.createCausalRelation());
        document.getElementById('createSkillBtn').addEventListener('click', () => this.createSkillNode());
        document.getElementById('findPathBtn').addEventListener('click', () => this.findCausalPath());
        document.getElementById('assessImpactBtn').addEventListener('click', () => this.assessImpact());
        document.getElementById('planPathBtn').addEventListener('click', () => this.planLearningPath());
        
        document.getElementById('zoomIn').addEventListener('click', () => this.zoomIn());
        document.getElementById('zoomOut').addEventListener('click', () => this.zoomOut());
        document.getElementById('resetView').addEventListener('click', () => this.resetView());
        document.getElementById('refreshGraph').addEventListener('click', () => this.loadGraphData());
        
        this.setupSearchInputs();
    }
    
    setupSearchInputs() {
        const sourceInput = document.getElementById('sourceEntity');
        const targetInput = document.getElementById('targetEntity');
        
        sourceInput.addEventListener('input', (e) => this.searchEntities(e.target.value, 'source'));
        targetInput.addEventListener('input', (e) => this.searchEntities(e.target.value, 'target'));
    }
    
    async searchEntities(query, type) {
        if (!query || query.length < 2) {
            document.getElementById(`${type}SearchResults`).style.display = 'none';
            return;
        }
        
        try {
            const endpoint = this.currentMode === 'causal' ? '/api/causal/search' : '/api/skills/search';
            const response = await fetch(`${endpoint}?query=${encodeURIComponent(query)}`);
            const data = await response.json();
            
            if (data.success) {
                this.displaySearchResults(data.entities || data.skills, type);
            }
        } catch (error) {
            console.error('Search error:', error);
        }
    }
    
    displaySearchResults(results, type) {
        const container = document.getElementById(`${type}SearchResults`);
        container.innerHTML = '';
        
        results.slice(0, 5).forEach(item => {
            const div = document.createElement('div');
            div.className = 'search-result-item';
            div.textContent = item.name;
            div.addEventListener('click', () => {
                document.getElementById(type === 'source' ? 'sourceEntity' : 'targetEntity').value = item.name;
                container.style.display = 'none';
            });
            container.appendChild(div);
        });
        
        container.style.display = results.length > 0 ? 'block' : 'none';
    }
    
    switchMode() {
        const causalPanel = document.getElementById('causalPanel');
        const relationPanel = document.getElementById('relationPanel');
        const skillPanel = document.getElementById('skillPanel');
        
        if (this.currentMode === 'causal') {
            causalPanel.style.display = 'block';
            relationPanel.style.display = 'block';
            skillPanel.style.display = 'none';
        } else {
            causalPanel.style.display = 'none';
            relationPanel.style.display = 'none';
            skillPanel.style.display = 'block';
        }
        
        this.loadStatistics();
        this.loadGraphData();
    }
    
    async loadStatistics() {
        const endpoint = this.currentMode === 'causal' ? '/api/causal/statistics' : '/api/skills/statistics';
        
        try {
            const response = await fetch(endpoint);
            const data = await response.json();
            
            if (data.success) {
                this.displayStatistics(data.statistics);
            }
        } catch (error) {
            console.error('Load statistics error:', error);
            document.getElementById('statsBox').innerHTML = '<div class="loading">加载失败</div>';
        }
    }
    
    displayStatistics(stats) {
        const statsBox = document.getElementById('statsBox');
        
        if (!stats.enabled) {
            statsBox.innerHTML = `
                <div class="stat-item">
                    <span class="stat-label">状态</span>
                    <span class="stat-value">Neo4j未连接</span>
                </div>
            `;
            return;
        }
        
        let html = '';
        
        if (this.currentMode === 'causal') {
            html = `
                <div class="stat-item">
                    <span class="stat-label">实体数量</span>
                    <span class="stat-value">${stats.entity_count || 0}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">关系数量</span>
                    <span class="stat-value">${stats.relation_count || 0}</span>
                </div>
            `;
        } else {
            html = `
                <div class="stat-item">
                    <span class="stat-label">技能数量</span>
                    <span class="stat-value">${stats.skill_count || 0}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">依赖关系</span>
                    <span class="stat-value">${stats.dependency_count || 0}</span>
                </div>
            `;
        }
        
        statsBox.innerHTML = html;
    }
    
    async loadGraphData() {
        try {
            let nodes = [];
            let links = [];
            
            if (this.currentMode === 'causal') {
                const response = await fetch('/api/causal/search?query=');
                const data = await response.json();
                
                if (data.success && data.entities) {
                    nodes = data.entities.map(e => ({
                        id: e.id,
                        name: e.name,
                        type: e.entity_type,
                        description: e.description
                    }));
                }
            } else {
                const response = await fetch('/api/skills/search?query=');
                const data = await response.json();
                
                if (data.success && data.skills) {
                    nodes = data.skills.map(s => ({
                        id: s.id,
                        name: s.name,
                        type: s.category,
                        level: s.level,
                        difficulty: s.difficulty
                    }));
                }
            }
            
            this.updateGraph(nodes, links);
        } catch (error) {
            console.error('Load graph data error:', error);
        }
    }
    
    updateGraph(nodes, links) {
        this.nodes = nodes;
        this.links = links;
        
        this.g.selectAll('*').remove();
        
        const link = this.g.append('g')
            .selectAll('line')
            .data(links)
            .enter().append('line')
            .attr('stroke', '#999')
            .attr('stroke-opacity', 0.6)
            .attr('stroke-width', d => Math.sqrt(d.weight || 1) * 2);
        
        const node = this.g.append('g')
            .selectAll('circle')
            .data(nodes)
            .enter().append('circle')
            .attr('r', 20)
            .attr('fill', d => this.getNodeColor(d))
            .attr('stroke', '#fff')
            .attr('stroke-width', 2)
            .call(this.drag())
            .on('click', (event, d) => this.showNodeInfo(d))
            .on('mouseover', (event, d) => this.showTooltip(event, d))
            .on('mouseout', () => this.hideTooltip());
        
        const label = this.g.append('g')
            .selectAll('text')
            .data(nodes)
            .enter().append('text')
            .attr('dy', 4)
            .attr('text-anchor', 'middle')
            .text(d => d.name.substring(0, 10))
            .style('font-size', '12px')
            .style('pointer-events', 'none');
        
        this.simulation
            .nodes(nodes)
            .on('tick', () => {
                link
                    .attr('x1', d => d.source.x)
                    .attr('y1', d => d.source.y)
                    .attr('x2', d => d.target.x)
                    .attr('y2', d => d.target.y);
                
                node
                    .attr('cx', d => d.x)
                    .attr('cy', d => d.y);
                
                label
                    .attr('x', d => d.x)
                    .attr('y', d => d.y + 30);
            });
        
        this.simulation.force('link').links(links);
        
        this.updateLegend();
    }
    
    getNodeColor(node) {
        if (this.currentMode === 'causal') {
            const colors = {
                'EVENT': '#FF6B6B',
                'STATE': '#4ECDC4',
                'CONDITION': '#FFE66D',
                'RESULT': '#95E1D3'
            };
            return colors[node.type] || '#999';
        } else {
            const colors = {
                'EASY': '#98D8C8',
                'MEDIUM': '#F7DC6F',
                'HARD': '#F39C12',
                'EXPERT': '#E74C3C'
            };
            return colors[node.difficulty] || '#999';
        }
    }
    
    updateLegend() {
        const legend = document.getElementById('legend');
        
        if (this.currentMode === 'causal') {
            legend.innerHTML = `
                <div style="font-weight:bold;margin-bottom:10px;">实体类型</div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#FF6B6B;"></div>
                    <span>事件</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#4ECDC4;"></div>
                    <span>状态</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#FFE66D;"></div>
                    <span>条件</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#95E1D3;"></div>
                    <span>结果</span>
                </div>
            `;
        } else {
            legend.innerHTML = `
                <div style="font-weight:bold;margin-bottom:10px;">难度等级</div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#98D8C8;"></div>
                    <span>简单</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#F7DC6F;"></div>
                    <span>中等</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#F39C12;"></div>
                    <span>困难</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background:#E74C3C;"></div>
                    <span>专家</span>
                </div>
            `;
        }
    }
    
    drag() {
        return d3.drag()
            .on('start', (event, d) => {
                if (!event.active) this.simulation.alphaTarget(0.3).restart();
                d.fx = d.x;
                d.fy = d.y;
            })
            .on('drag', (event, d) => {
                d.fx = event.x;
                d.fy = event.y;
            })
            .on('end', (event, d) => {
                if (!event.active) this.simulation.alphaTarget(0);
                d.fx = null;
                d.fy = null;
            });
    }
    
    showTooltip(event, d) {
        d3.select('body').append('div')
            .attr('class', 'tooltip')
            .attr('id', 'tooltip')
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px')
            .html(`<strong>${d.name}</strong><br>${d.description || d.type || ''}`);
    }
    
    hideTooltip() {
        d3.select('#tooltip').remove();
    }
    
    showNodeInfo(node) {
        const infoPanel = document.getElementById('nodeInfo');
        const details = document.getElementById('nodeDetails');
        
        let html = '';
        for (const [key, value] of Object.entries(node)) {
            if (key !== 'id' && key !== 'x' && key !== 'y' && key !== 'vx' && key !== 'vy' && key !== 'index') {
                html += `<div class="info-row"><span class="info-label">${key}:</span> ${value}</div>`;
            }
        }
        
        details.innerHTML = html;
        infoPanel.style.display = 'block';
    }
    
    async createCausalEntity() {
        const name = document.getElementById('entityName').value;
        const type = document.getElementById('entityType').value;
        const description = document.getElementById('entityDescription').value;
        
        if (!name) {
            alert('请输入实体名称');
            return;
        }
        
        try {
            const response = await fetch('/api/causal/entities', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    name: name,
                    entity_type: type,
                    description: description
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                alert('实体创建成功');
                document.getElementById('entityName').value = '';
                document.getElementById('entityDescription').value = '';
                this.loadGraphData();
                this.loadStatistics();
            } else {
                alert('创建失败: ' + data.error);
            }
        } catch (error) {
            console.error('Create entity error:', error);
            alert('创建失败');
        }
    }
    
    async createCausalRelation() {
        const source = document.getElementById('sourceEntity').value;
        const target = document.getElementById('targetEntity').value;
        const type = document.getElementById('relationType').value;
        const weight = parseFloat(document.getElementById('relationWeight').value);
        
        if (!source || !target) {
            alert('请输入源实体和目标实体');
            return;
        }
        
        try {
            const sourceData = await this.findEntityByName(source);
            const targetData = await this.findEntityByName(target);
            
            if (!sourceData || !targetData) {
                alert('未找到指定实体');
                return;
            }
            
            const response = await fetch('/api/causal/relations', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    source_entity_id: sourceData.id,
                    target_entity_id: targetData.id,
                    relation_type: type,
                    weight: weight
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                alert('关系创建成功');
                document.getElementById('sourceEntity').value = '';
                document.getElementById('targetEntity').value = '';
                this.loadGraphData();
            } else {
                alert('创建失败: ' + data.error);
            }
        } catch (error) {
            console.error('Create relation error:', error);
            alert('创建失败');
        }
    }
    
    async findEntityByName(name) {
        const response = await fetch(`/api/causal/search?query=${encodeURIComponent(name)}`);
        const data = await response.json();
        
        if (data.success && data.entities) {
            return data.entities.find(e => e.name === name);
        }
        return null;
    }
    
    async createSkillNode() {
        const name = document.getElementById('skillName').value;
        const category = document.getElementById('skillCategory').value;
        const level = parseInt(document.getElementById('skillLevel').value);
        const difficulty = document.getElementById('skillDifficulty').value;
        const description = document.getElementById('skillDescription').value;
        
        if (!name || !category) {
            alert('请输入技能名称和类别');
            return;
        }
        
        try {
            const response = await fetch('/api/skills/nodes', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    name: name,
                    category: category,
                    level: level,
                    difficulty: difficulty,
                    description: description
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                alert('技能创建成功');
                document.getElementById('skillName').value = '';
                document.getElementById('skillCategory').value = '';
                document.getElementById('skillDescription').value = '';
                this.loadGraphData();
                this.loadStatistics();
            } else {
                alert('创建失败: ' + data.error);
            }
        } catch (error) {
            console.error('Create skill error:', error);
            alert('创建失败');
        }
    }
    
    async findCausalPath() {
        const start = document.getElementById('pathStart').value;
        const end = document.getElementById('pathEnd').value;
        
        if (!start || !end) {
            alert('请输入起点和终点实体');
            return;
        }
        
        try {
            const startData = await this.findEntityByName(start);
            const endData = await this.findEntityByName(end);
            
            if (!startData || !endData) {
                alert('未找到指定实体');
                return;
            }
            
            const response = await fetch('/api/causal/paths', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    start_entity_id: startData.id,
                    end_entity_id: endData.id,
                    max_depth: 5
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                alert(`找到 ${data.paths.length} 条路径`);
                console.log('Paths:', data.paths);
            } else {
                alert('查找失败: ' + data.error);
            }
        } catch (error) {
            console.error('Find path error:', error);
            alert('查找失败');
        }
    }
    
    async assessImpact() {
        const entityName = document.getElementById('impactEntity').value;
        
        if (!entityName) {
            alert('请输入实体名称');
            return;
        }
        
        try {
            const entityData = await this.findEntityByName(entityName);
            
            if (!entityData) {
                alert('未找到指定实体');
                return;
            }
            
            const response = await fetch(`/api/causal/impact/${entityData.id}?depth=3`);
            const data = await response.json();
            
            if (data.success) {
                const assessment = data.assessment;
                alert(`影响评估完成:\n直接影响: ${assessment.direct_impacts.length}\n间接影响: ${assessment.indirect_impacts.length}\n总影响评分: ${assessment.total_impact_score.toFixed(2)}`);
            } else {
                alert('评估失败: ' + data.error);
            }
        } catch (error) {
            console.error('Assess impact error:', error);
            alert('评估失败');
        }
    }
    
    async planLearningPath() {
        const currentSkills = document.getElementById('currentSkills').value.split(',').map(s => s.trim()).filter(s => s);
        const targetSkill = document.getElementById('targetSkill').value;
        
        if (!targetSkill) {
            alert('请输入目标技能');
            return;
        }
        
        try {
            const response = await fetch('/api/skills/learning-path', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    current_skills: currentSkills,
                    target_skill: targetSkill
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                const path = data.learning_path;
                alert(`学习路径规划完成:\n需要学习: ${path.skill_sequence.join(' → ')}\n预计时间: ${path.total_time_hours.toFixed(1)} 小时\n难度: ${path.difficulty_level}`);
            } else {
                alert('规划失败: ' + data.error);
            }
        } catch (error) {
            console.error('Plan learning path error:', error);
            alert('规划失败');
        }
    }
    
    zoomIn() {
        this.svg.transition().call(this.zoom.scaleBy, 1.3);
    }
    
    zoomOut() {
        this.svg.transition().call(this.zoom.scaleBy, 0.7);
    }
    
    resetView() {
        this.svg.transition().call(this.zoom.transform, d3.zoomIdentity);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.kgVisualizer = new KnowledgeGraphVisualizer();
});
