#!/usr/bin/env python3
"""
Prome Agent System - Web 前端服务
提供微信风格的聊天界面，连接大模型 API
"""

import os
import sys
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

app = Flask(__name__, 
           template_folder='templates',
           static_folder='static')
CORS(app)

# 加载环境变量
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
except ImportError:
    pass


class PromeLLMClient:
    """Prome LLM 客户端，用于与后端系统交互"""
    
    def __init__(self):
        self.model = os.getenv('llm_model', 'glm-4-flash')
        self.api_key = os.getenv('llm_api_key', '')
        self.provider = None
        
        # 初始化 LLM 提供商
        if not self.api_key:
            print("警告: 未配置 llm_api_key，将使用模拟模式")
            return
            
        self._init_provider()
    
    def _init_provider(self):
        """初始化 LLM 提供商"""
        try:
            if "glm" in self.model.lower():
                import zhipuai
                zhipuai.api_key = self.api_key
                self.provider = "zhiyuan"
            elif "gpt" in self.model.lower():
                import openai
                openai.api_key = self.api_key
                self.provider = "openai"
            else:
                print(f"不支持的模型: {self.model}")
        except Exception as e:
            print(f"初始化 LLM 提供商失败: {e}")
    
    def generate(self, message: str) -> str:
        """生成回复"""
        if not self.api_key or not self.provider:
            return self._mock_response(message)
        
        try:
            prompt = f"""你是一个智能助手，名为 Prome AI。
用户的消息: {message}
请给出简洁、有用的回复。"""
            
            if self.provider == "zhiyuan":
                return self._generate_zhiyuan(prompt)
            elif self.provider == "openai":
                return self._generate_openai(prompt)
            
        except Exception as e:
            print(f"生成回复失败: {e}")
            return f"抱歉，生成回复时出错: {str(e)}"
    
    def _generate_zhiyuan(self, prompt: str) -> str:
        """使用智谱 AI 生成回复"""
        import zhipuai
        
        # 智谱 AI SDK v2.0+ 的新 API
        client = zhipuai.ZhipuAI(api_key=self.api_key)
        
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是一个有用的智能助手。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        return response.choices[0].message.content
    
    def _generate_openai(self, prompt: str) -> str:
        """使用 OpenAI 生成回复"""
        import openai
        
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "你是一个有用的智能助手。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        return response.choices[0].message.content
    
    def _mock_response(self, message: str) -> str:
        """模拟回复（用于测试）"""
        responses = [
            f"收到您的消息: {message}",
            f"我理解您想要: {message}。让我来帮您处理。",
            f"关于'{message}'，这是一个很好的问题。",
            f"正在处理您的请求: {message}...",
        ]
        
        import random
        return random.choice(responses)


# 初始化 LLM 客户端
llm_client = PromeLLMClient()


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """聊天 API 端点"""
    data = request.get_json()
    
    if not data or 'message' not in data:
        return jsonify({
            'success': False,
            'error': '缺少 message 参数'
        }), 400
    
    message = data['message']
    
    if not message.strip():
        return jsonify({
            'success': False,
            'error': '消息不能为空'
        }), 400
    
    try:
        # 调用 LLM 生成回复
        response = llm_client.generate(message)
        
        return jsonify({
            'success': True,
            'response': response
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({
        'status': 'ok',
        'model': llm_client.model,
        'provider': llm_client.provider or 'mock'
    })


@app.route('/api/settings', methods=['GET'])
def get_settings():
    """获取当前设置"""
    return jsonify({
        'model': llm_client.model,
        'provider': llm_client.provider or 'mock'
    })


@app.route('/api/settings', methods=['POST'])
def save_settings():
    """保存设置"""
    data = request.get_json()
    
    if not data:
        return jsonify({
            'success': False,
            'error': '缺少参数'
        }), 400
    
    model = data.get('model')
    api_key = data.get('api_key')
    
    if not model:
        return jsonify({
            'success': False,
            'error': '缺少model参数'
        }), 400
    
    try:
        # 保存设置到.env文件
        save_settings_to_env(model, api_key)
        
        # 重新初始化LLM客户端
        global llm_client
        llm_client = PromeLLMClient()
        
        return jsonify({
            'success': True,
            'message': '设置保存成功'
        })
    except Exception as e:
        print(f"保存设置失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


def save_settings_to_env(model, api_key):
    """保存设置到.env文件"""
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    
    env_content = {}
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    env_content[key.strip()] = value.strip()
    
    env_content['llm_model'] = model
    if api_key:
        env_content['llm_api_key'] = api_key
    
    with open(env_path, 'w', encoding='utf-8') as f:
        for key, value in env_content.items():
            f.write(f"{key}={value}\n")

from prome.memory.causal_chain import CausalChainAnalyzer
from prome.memory.skill_dependency import SkillDependencyGraph
from prome.core.schemas import CausalEntity, CausalRelation, SkillNode, SkillDependency
from uuid import uuid4

causal_analyzer = CausalChainAnalyzer()
skill_graph = SkillDependencyGraph()

@app.route('/knowledge-graph')
def knowledge_graph():
    """知识图谱可视化页面"""
    return render_template('knowledge_graph.html')

@app.route('/api/causal/entities', methods=['POST'])
def create_causal_entity():
    """创建因果实体"""
    try:
        data = request.get_json()
        entity = CausalEntity(**data)
        entity_id = causal_analyzer.create_entity(entity)
        
        if entity_id:
            return jsonify({'success': True, 'entity_id': entity_id})
        else:
            return jsonify({'success': False, 'error': 'Failed to create entity'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/causal/entities/<entity_id>', methods=['GET'])
def get_causal_entity(entity_id):
    """获取因果实体"""
    try:
        entity = causal_analyzer.get_entity(UUID(entity_id))
        if entity:
            return jsonify({'success': True, 'entity': entity})
        else:
            return jsonify({'success': False, 'error': 'Entity not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/causal/relations', methods=['POST'])
def create_causal_relation():
    """创建因果关系"""
    try:
        data = request.get_json()
        relation = CausalRelation(**data)
        relation_id = causal_analyzer.create_relation(relation)
        
        if relation_id:
            return jsonify({'success': True, 'relation_id': relation_id})
        else:
            return jsonify({'success': False, 'error': 'Failed to create relation'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/causal/paths', methods=['POST'])
def find_causal_paths():
    """查找因果路径"""
    try:
        data = request.get_json()
        start_id = UUID(data['start_entity_id'])
        end_id = UUID(data['end_entity_id'])
        max_depth = data.get('max_depth', 5)
        
        paths = causal_analyzer.find_causal_paths(start_id, end_id, max_depth)
        return jsonify({
            'success': True,
            'paths': [
                {
                    'path_id': str(path.path_id),
                    'entity_ids': [str(eid) for eid in path.entity_ids],
                    'relation_ids': [str(rid) for rid in path.relation_ids],
                    'total_weight': path.total_weight,
                    'path_length': path.path_length
                }
                for path in paths
            ]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/causal/impact/<entity_id>', methods=['GET'])
def assess_impact(entity_id):
    """评估影响"""
    try:
        depth = request.args.get('depth', 3, type=int)
        assessment = causal_analyzer.assess_impact(UUID(entity_id), depth)
        
        if assessment:
            return jsonify({
                'success': True,
                'assessment': {
                    'entity_id': str(assessment.entity_id),
                    'direct_impacts': assessment.direct_impacts,
                    'indirect_impacts': assessment.indirect_impacts,
                    'total_impact_score': assessment.total_impact_score,
                    'affected_entities_count': assessment.affected_entities_count
                }
            })
        else:
            return jsonify({'success': False, 'error': 'Assessment failed'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/causal/search', methods=['GET'])
def search_causal_entities():
    """搜索因果实体"""
    try:
        query = request.args.get('query', '')
        entity_type = request.args.get('type')
        limit = request.args.get('limit', 20, type=int)
        
        entities = causal_analyzer.search_entities(query, entity_type, limit)
        return jsonify({'success': True, 'entities': entities})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/causal/statistics', methods=['GET'])
def get_causal_statistics():
    """获取因果链统计信息"""
    try:
        stats = causal_analyzer.get_statistics()
        return jsonify({'success': True, 'statistics': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/nodes', methods=['POST'])
def create_skill_node():
    """创建技能节点"""
    try:
        data = request.get_json()
        skill = SkillNode(**data)
        skill_id = skill_graph.create_skill_node(skill)
        
        if skill_id:
            return jsonify({'success': True, 'skill_id': skill_id})
        else:
            return jsonify({'success': False, 'error': 'Failed to create skill node'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/nodes/<skill_id>', methods=['GET'])
def get_skill_node(skill_id):
    """获取技能节点"""
    try:
        skill = skill_graph.get_skill(UUID(skill_id))
        if skill:
            return jsonify({'success': True, 'skill': skill})
        else:
            return jsonify({'success': False, 'error': 'Skill not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/dependencies', methods=['POST'])
def create_skill_dependency():
    """创建技能依赖关系"""
    try:
        data = request.get_json()
        dependency = SkillDependency(**data)
        dependency_id = skill_graph.create_dependency(dependency)
        
        if dependency_id:
            return jsonify({'success': True, 'dependency_id': dependency_id})
        else:
            return jsonify({'success': False, 'error': 'Failed to create dependency'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/prerequisites/<skill_name>', methods=['GET'])
def identify_prerequisites(skill_name):
    """识别前置技能"""
    try:
        recursive = request.args.get('recursive', 'true').lower() == 'true'
        prerequisites = skill_graph.identify_prerequisites(skill_name, recursive)
        return jsonify({'success': True, 'prerequisites': prerequisites})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/learning-path', methods=['POST'])
def plan_learning_path():
    """规划学习路径"""
    try:
        data = request.get_json()
        current_skills = data['current_skills']
        target_skill = data['target_skill']
        
        path = skill_graph.plan_learning_path(current_skills, target_skill)
        
        if path:
            return jsonify({
                'success': True,
                'learning_path': {
                    'current_skills': path.current_skills,
                    'target_skill': path.target_skill,
                    'skill_sequence': path.skill_sequence,
                    'total_time_hours': path.total_time_hours,
                    'difficulty_level': path.difficulty_level,
                    'skill_gaps': path.skill_gaps
                }
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to plan learning path'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/gap-analysis', methods=['POST'])
def analyze_skill_gaps():
    """分析技能缺口"""
    try:
        data = request.get_json()
        current_skills = data['current_skills']
        target_skills = data['target_skills']
        
        analysis = skill_graph.analyze_skill_gaps(current_skills, target_skills)
        return jsonify({'success': True, 'analysis': analysis})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/hierarchy', methods=['GET'])
def get_skill_hierarchy():
    """获取技能层级结构"""
    try:
        category = request.args.get('category')
        hierarchy = skill_graph.get_skill_hierarchy(category)
        return jsonify({'success': True, 'hierarchy': hierarchy})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/search', methods=['GET'])
def search_skills():
    """搜索技能"""
    try:
        query = request.args.get('query', '')
        category = request.args.get('category')
        difficulty = request.args.get('difficulty')
        limit = request.args.get('limit', 20, type=int)
        
        skills = skill_graph.search_skills(query, category, difficulty, limit)
        return jsonify({'success': True, 'skills': skills})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/skills/statistics', methods=['GET'])
def get_skill_statistics():
    """获取技能图谱统计信息"""
    try:
        stats = skill_graph.get_statistics()
        return jsonify({'success': True, 'statistics': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    
    print("=" * 50)
    print("Prome Agent System - Web Frontend")
    print("=" * 50)
    print(f"访问地址: http://localhost:{port}")
    print(f"模型: {llm_client.model}")
    print(f"提供商: {llm_client.provider or '模拟模式'}")
    print("=" * 50)
    
    app.run(host='0.0.0.0', port=port, debug=debug)
