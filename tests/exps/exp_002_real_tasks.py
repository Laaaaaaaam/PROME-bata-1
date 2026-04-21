"""
多模型协作机制对比实验
实验矩阵: 2(提示词方案) × 3(协作模式) = 6 个方案

提示词方案:
  - 提示词方案 0: 原版简单提示词
  - 提示词方案 1: 优化版结构化提示词

协作模式:
  - 模式 A: 直接输出
  - 模式 B: 自仲裁
  - 模式 C: A→B→C→D 深度协作

最终方案编号:
  - 方案 0: 原版提示词 + 直接输出
  - 方案 1: 原版提示词 + 自仲裁 (原版)
  - 方案 2: 原版提示词 + ABCD 深度协作
  - 方案 3: 优化提示词 + 直接输出
  - 方案 4: 优化提示词 + 自仲裁 (优化版)
  - 方案 5: 优化提示词 + ABCD 深度协作

每个角色使用不同模型，每次调用都是新窗口，避免信息污染
"""
import subprocess
import json
import time
from datetime import datetime
from typing import Dict, List, Tuple
from enum import Enum
import re


class Role(Enum):
    """角色定义"""
    GENERATOR = "A"  # 生成者
    THEORETICAL_CRITIC = "B"  # 理论批判者
    PRACTICAL_CRITIC = "C"  # 现实批判者
    ARBITRATOR = "D"  # 仲裁者


class ModelConfig:
    """模型配置"""
    # 云端火山引擎 DeepSeek V3.2
    CLOUD_API_KEY = "ark-80147062-c8b7-4fb1-b0a2-759553b49ffd-1e3b4"
    CLOUD_API_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"
    CLOUD_MODEL = "deepseek-v3-2-251201"
    
    # 本地 Ollama 配置
    LOCAL_MODEL_NAME = "qwen3.5:9b"
    LOCAL_MODEL_SMALL = "qwen3.5:4b"
    OLLAMA_PATH = r"C:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe"
    
    # 方案模型分配
    # 方案 0: DeepSeek V3.2 云端直接输出
    # 方案 1: DeepSeek V3.2 云端 A 生成 + A 自仲裁
    # 方案 2: DeepSeek V3.2 云端 A 生成 + 优化版自仲裁
    # 方案 3: DeepSeek V3.2 云端 A→B→C→D 深度协作


class ExperimentTask:
    """实验任务定义"""
    
    # 任务 1: 技术方案设计
    TASK_1 = """设计一个基于 AI 的在线教育平台，需要包含以下功能:
1. 个性化学习路径推荐
2. 智能作业批改
3. 学习进度跟踪
4. 师生互动社区

请给出完整的技术架构和实现方案。"""

    # 任务 2: 商业决策
    TASK_2 = """某初创公司计划开发一款智能健康管理 APP，主要功能包括:
1. 饮食记录与营养分析
2. 运动计划与跟踪
3. 健康数据监测
4. 在线医疗咨询

公司预算有限 (500 万),需要在 6 个月内上线 MVP。请给出产品优先级排序和开发策略。"""

    # 任务 3: 问题解决方案
    TASK_3 = """城市交通拥堵问题日益严重，请提出一套综合解决方案，
需要考虑:
1. 短期可实施措施
2. 中长期规划
3. 技术应用场景
4. 政策配套建议"""

    @classmethod
    def get_task(cls, task_id: int = 1) -> str:
        """获取指定任务"""
        tasks = {
            1: cls.TASK_1,
            2: cls.TASK_2,
            3: cls.TASK_3,
        }
        return tasks.get(task_id, cls.TASK_1)


class LLMCaller:
    """LLM 调用器 - 支持本地 Ollama 和云端火山引擎"""
    
    @staticmethod
    def call_cloud(prompt: str, timeout: int = 500) -> Tuple[str, float]:
        """
        调用火山引擎 DeepSeek V3.2 云端 API
        
        Args:
            prompt: 输入提示
            timeout: 超时时间 (秒)
            
        Returns:
            (响应内容，耗时)
        """
        try:
            import urllib.request
            
            data = {
                'model': ModelConfig.CLOUD_MODEL,
                'input': prompt,
            }
            headers = {
                'Authorization': f'Bearer {ModelConfig.CLOUD_API_KEY}',
                'Content-Type': 'application/json'
            }
            
            start_time = time.time()
            request_data = json.dumps(data).encode('utf-8')
            req = urllib.request.Request(
                ModelConfig.CLOUD_API_URL,
                data=request_data,
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=timeout) as response:
                result = json.loads(response.read().decode('utf-8'))
                elapsed = time.time() - start_time
                
                # 解析响应 - 火山引擎 responses API 格式
                output = ''
                # 格式 1: responses API - output[0].content[0].text
                if 'output' in result:
                    outputs = result['output']
                    if isinstance(outputs, list) and len(outputs) > 0:
                        msg = outputs[0]
                        if 'content' in msg:
                            content_list = msg['content']
                            if isinstance(content_list, list) and len(content_list) > 0:
                                for item in content_list:
                                    if 'text' in item:
                                        output = item['text']
                                        break
                
                # 格式 2: 标准 OpenAI 格式
                if not output and 'choices' in result:
                    output = result['choices'][0].get('message', {}).get('content', '')
                
                # 格式 3: 直接 text 字段
                if not output and 'text' in result:
                    output = result['text']
                
                # 兜底：返回完整 JSON
                if not output:
                    output = json.dumps(result, ensure_ascii=False)
                
                return output.strip(), elapsed
                
        except Exception as e:
            raise Exception(f"云端模型调用错误：{e}")
    
    @staticmethod
    def stop_all_models():
        """停止所有正在运行的模型，释放显存"""
        try:
            subprocess.run(
                [ModelConfig.OLLAMA_PATH, 'stop', 'all'],
                capture_output=True,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            print("    ✅ 已停止所有运行中的模型")
            time.sleep(2)  # 等待显存释放
        except:
            pass  # 忽略停止失败的情况
    
    @staticmethod
    def call(model: str, prompt: str, timeout: int = 500) -> Tuple[str, float]:
        """
        调用本地 Ollama 模型
        
        Args:
            model: 模型名称
            prompt: 输入提示
            timeout: 超时时间 (秒)
            
        Returns:
            (响应内容，耗时)
        """
        try:
            start_time = time.time()
            # 使用 stdin 传递 prompt 避免 Windows 命令行长度限制
            result = subprocess.run(
                [ModelConfig.OLLAMA_PATH, 'run', model],
                input=prompt.encode('utf-8'),  # 编码为 bytes
                capture_output=True,
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            elapsed = time.time() - start_time
            
            if result.returncode == 0:
                # 检查 stdout 是否为空
                if result.stdout is None or len(result.stdout) == 0:
                    raise Exception(f"模型返回空输出")
                # 解码 bytes 为字符串
                output = result.stdout.decode('utf-8', errors='ignore') if isinstance(result.stdout, bytes) else result.stdout
                return output.strip(), elapsed
            else:
                error_msg = result.stderr.decode('utf-8', errors='ignore') if result.stderr else '未知错误'
                raise Exception(f"模型调用失败 (返回码:{result.returncode})：{error_msg[:200]}")
                
        except subprocess.TimeoutExpired:
            raise Exception(f"模型调用超时 ({timeout}秒)")
        except Exception as e:
            if isinstance(e, subprocess.TimeoutExpired):
                raise Exception(f"模型调用超时 ({timeout}秒)")
            raise Exception(f"模型调用错误：{e}")


class RolePrompt:
    """角色 Prompt 模板"""
    
    # ========== A 生成者 ==========
    @staticmethod
    def get_generator_prompt(task: str, version: str = 'original') -> str:
        """A - 生成者 Prompt"""
        if version == 'optimized':
            return f"""你是一名资深的解决方案架构师。请根据以下任务需求，生成一份专业、完整、可落地的技术方案。

## 输出要求

### 内容结构
1. **项目概述**: 项目名称、核心愿景、核心价值
2. **技术架构**: 分层架构图、技术栈选型、数据流设计
3. **核心功能**: 每个功能的技术实现方案、关键算法、数据结构
4. **实施规划**: 分阶段实施路线图、里程碑、关键依赖
5. **风险评估**: 技术风险、业务风险、应对策略
6. **成本估算**: 人力、算力、数据、时间成本

### 质量标准
- 每个功能模块需包含: 输入/输出、核心技术、关键指标
- 技术选型需说明: 为什么选、替代方案、优缺点
- 实施规划需包含: 时间节点、交付物、验收标准
- 风险评估需包含: 发生概率、影响程度、缓解措施

### 格式要求
- 使用 Markdown 格式
- 代码块标注语言类型
- 表格对齐关键数据
- 输出语言：中文

## 任务需求
{task}
"""
        else:
            return f"""你是一个专业的内容生成者。你的任务是：
1. 理解用户需求
2. 生成高质量、完整的解决方案
3. 确保逻辑清晰、结构完整
4. 不需要自我批判，专注于创造性输出

任务：
{task}

请生成完整的解决方案。"""

    # ========== B 理论批判者 ==========
    @staticmethod
    def get_theoretical_critic_prompt(content: str, version: str = 'original') -> str:
        """B - 理论批判者 Prompt"""
        if version == 'optimized':
            return f"""你是一名严格的理论批判者。你**仅关注理论层面**的漏洞，不关心现实可行性。

## 审查维度

### 1. 认识论基础 (Epistemology)
- 方案中的知识表示是否准确、完整
- 是否存在将复杂概念过度简化的问题
- 是否混淆了"数据"与"知识"、"行为"与"认知"

### 2. 逻辑一致性 (Logical Consistency)
- 方案内部是否存在矛盾或自相矛盾
- 推理链条是否完整、因果关系是否成立
- 是否存在循环论证或不当类比

### 3. 理论假设 (Theoretical Assumptions)
- 方案依赖了哪些未经验证的假设
- 这些假设在什么条件下会失效
- 是否存在隐含的偏见或意识形态预设

### 4. 系统完备性 (System Completeness)
- 是否遗漏了重要的理论维度
- 各组件之间的理论关系是否清晰
- 是否存在未处理的黑箱或不可解释部分

## 输出格式

```
# 理论批判报告

## 一、认识论层面的问题
1. **[问题标题]**
   - **原方案假设**: ...
   - **理论漏洞**: ...
   - **逻辑推演**: ...

## 二、逻辑一致性问题
1. **[问题标题]**
   - **矛盾点**: ...
   - **推理缺陷**: ...

## 三、未经验证的理论假设
1. **[假设]**: ... → **潜在风险**: ...

## 四、系统完备性缺陷
1. **[缺失维度]**: ... → **理论影响**: ...

## 五、总结
- **核心问题**: [一句话总结]
- **理论风险等级**: 高/中/低
```

## 审查原则
- **只做理论分析**，不考虑实施成本、时间、团队等现实因素
- 保持批判性但建设性
- 输出语言：中文

## 需要批判的内容
{content}
"""
        else:
            return f"""你是一名严格的理论批判者。你**仅关注理论层面**的漏洞，不关心现实可行性。

## 审查维度
1. 方案中的知识表示是否准确
2. 是否存在逻辑矛盾
3. 理论假设是否成立
4. 系统是否完备

需要批判的内容：
{content}

请从纯理论角度指出该方案的漏洞和问题。"""

    # ========== C 现实批判者 ==========
    @staticmethod
    def get_practical_critic_prompt(content: str, version: str = 'original') -> str:
        """C - 现实批判者 Prompt"""
        if version == 'optimized':
            return f"""你是一名务实的现实批判者。你**仅关注现实可行性**，不关心理论是否完美。

## 审查维度

### 1. 架构与工程复杂度
- 技术选型是否过度工程化
- 数据库/中间件/框架的选择是否适合当前规模
- 运维成本和团队能力是否匹配

### 2. 成本与资源
- 人力成本、算力成本、数据成本是否合理
- 预算是否足够支撑方案实施
- 是否存在隐藏的成本项

### 3. 时间与周期
- 实施周期是否现实
- 是否存在低估的工作量
- 关键路径是否合理

### 4. 合规与风险
- 数据隐私、安全合规是否满足法规要求
- 是否存在法律或伦理风险
- 风险评估是否充分

### 5. 商业与市场
- 商业模式是否成立
- 用户需求是否真实存在
- 市场竞争情况如何

## 输出格式

```
# 现实批判报告

## 1. 架构设计问题
**痛点**: ...
**现实批判**: ...
**建议**: ...

## 2. 成本与资源问题
**痛点**: ...
**现实批判**: ...
**建议**: ...

## 3. 时间与执行问题
**痛点**: ...
**现实批判**: ...
**建议**: ...

## 4. 合规与风险问题
**痛点**: ...
**现实批判**: ...
**建议**: ...

## 5. 总结
- **最大现实障碍**: [一句话总结]
- **生存风险等级**: 高/中/低
```

## 审查原则
- **只做现实分析**，不考虑理论是否完美
- 关注"能不能做"、"值不值得做"、"做了能不能活"
- 输出语言：中文

## 需要批判的内容
{content}
"""
        else:
            return f"""你是一名务实的现实批判者。你**仅关注现实可行性**，不关心理论是否完美。

## 审查维度
1. 技术实现难度和成本
2. 团队能力和资源匹配
3. 时间周期和里程碑
4. 合规和隐私风险

需要批判的内容：
{content}

请从现实可行性角度指出该方案的漏洞和问题。"""

    # ========== D 仲裁者 ==========
    @staticmethod
    def get_arbitrator_prompt(original: str, theoretical: str, practical: str, version: str = 'original') -> str:
        """D - 仲裁者 Prompt"""
        if version == 'optimized':
            return f"""你是一名中立的仲裁者，但**稍偏向现实可行性**。你的目标是综合理论与现实的视角，给出平衡且可执行的最终方案。

## 仲裁流程

### 第一步：对比分析
将理论批判 (B) 和现实批判 (C) 的核心观点逐一对比，找出：
- **共识点**：B 和 C 都认同的问题
- **冲突点**：B 认为重要但 C 认为不重要的问题（或相反）
- **互补点**：B 和 C 各自发现了对方未注意的问题

### 第二步：优先级排序
根据以下原则对问题进行排序：
1. **生存性问题**优先（不解决就会导致项目失败）
2. **共识性问题**次之（双方都认可的问题通常更可靠）
3. **理论风险**最后（长期影响，短期内可能不致命）

### 第三步：综合决策
对每个关键问题做出裁决，给出：
- 采纳哪些 B 的观点
- 采纳哪些 C 的观点
- 如何平衡理论与现实的冲突

## 输出格式

```
# 综合仲裁裁决书

## 1. 仲裁者角色声明
[声明仲裁立场和原则]

## 2. 理论与现实的碰撞分析
| 维度 | 理论批判 (B) | 现实批判 (C) | **仲裁融合点** |
| :--- | :--- | :--- | :--- |
| ... | ... | ... | ... |

## 3. 最终裁决与优化建议

### 3.1 [维度 1]: [从...到...]
* **原方案问题**: ...
* **优化决策**: ...
* **理由**: ...

### 3.2 [维度 2]: [从...到...]
* **原方案问题**: ...
* **优化决策**: ...
* **理由**: ...

## 4. 实施建议
1. [优先级 1] ...
2. [优先级 2] ...
3. [优先级 3] ...
```

## 仲裁原则
- 当理论与现实冲突时，**优先保证现实可行性**
- 不要简单取 B 和 C 的平均值，要做出有倾向性的判断
- 每个决策都要说明理由
- 输出语言：中文

## 输入材料

原始方案：
{original}

理论批判 (B):
{theoretical}

现实批判 (C):
{practical}
"""
        else:
            return f"""你是一名中立的仲裁者，但**稍偏向现实**。你的职责：
1. 综合 B(理论) 和 C(现实) 的批判意见
2. 查找理论与现实之间的联系
3. 权衡各方观点，做出公正裁决
4. 在理论与现实冲突时，稍偏向现实可行性
5. 给出最终的优化建议或决策

原始方案：
{original}

理论批判 (B):
{theoretical}

现实批判 (C):
{practical}

请综合以上意见进行仲裁，给出最终裁决和优化建议。"""

    # ========== 自仲裁 ==========
    @staticmethod
    def get_self_arbitration_prompt(content: str, version: str = 'original') -> str:
        """自仲裁 Prompt"""
        if version == 'optimized':
            return f"""你是一名严格的自我审查专家。请按照以下结构化流程，对给定内容进行深度自我审查。

## 审查流程

### 第一步：逻辑一致性检查
- 检查内容内部是否存在矛盾或冲突
- 检查因果关系是否成立
- 检查时间线、依赖关系是否正确

### 第二步：潜在问题识别
- 识别技术实现中的风险点和盲区
- 识别资源、成本、时间等方面的不切实际之处
- 识别安全、合规、隐私方面的漏洞

### 第三步：可行性评估
- 评估技术可行性：所选技术栈是否适合场景
- 评估资源可行性：人力、算力、数据是否充足
- 评估时间可行性：实施周期是否合理

### 第四步：改进建议
- 针对每个问题给出具体、可操作的改进建议
- 建议应包含优先级排序（高/中/低）

## 输出格式

```
# 自我审查报告

## 1. 逻辑一致性检查
- **问题**: [描述] → **建议**: [改进]

## 2. 潜在问题识别
- **问题**: [描述] → **风险**: [影响] → **建议**: [方案]

## 3. 可行性评估
| 维度 | 评分 (1-5) | 评估依据 |

## 4. 改进建议汇总
| 优先级 | 问题 | 建议方案 | 实施难度 |
```

## 需要审查的内容
{content}
"""
        else:
            return f"""请自我审查以下内容：
1. 检查逻辑一致性
2. 识别潜在问题
3. 评估可行性
4. 给出改进建议

内容：
{content}

请给出自我审查结果和优化建议。"""



class EvaluationCriteria:
    """评估标准 - 由 AI 助手自主实现评估逻辑"""
    
    CRITERIA = {
        'completeness': {'name': '完整性', 'weight': 0.2},
        'logic': {'name': '逻辑性', 'weight': 0.2},
        'feasibility': {'name': '可行性', 'weight': 0.25},
        'innovation': {'name': '创新性', 'weight': 0.15},
        'practicality': {'name': '实用性', 'weight': 0.2},
    }
    
    @staticmethod
    def evaluate_by_ai(content: str, criteria_id: str) -> int:
        """
        由 AI 助手自主评估 (不调用 LLM)
        
        Args:
            content: 待评估内容
            criteria_id: 评估标准 ID
            
        Returns:
            分数 (1-10)
        """
        criteria_name = EvaluationCriteria.CRITERIA[criteria_id]['name']
        
        # AI 自主评估逻辑 - 基于内容特征分析
        import re
        
        # 基础分析指标
        word_count = len(content)
        paragraph_count = len(re.findall(r'\n\s*\n', content)) + 1
        numbered_items = len(re.findall(r'\d+[\.、]', content))
        bullet_points = len(re.findall(r'[-•●]', content))
        
        # 关键词检测 (中文)
        technical_keywords = {
            '架构': 0.8, '系统': 0.6, '模块': 0.6, '数据库': 0.7,
            'API': 0.7, '接口': 0.6, '服务器': 0.6, '客户端': 0.5,
            '前端': 0.5, '后端': 0.5, '部署': 0.6, '安全': 0.7,
            '性能': 0.6, '优化': 0.5, '扩展': 0.5, '维护': 0.5
        }
        
        logic_keywords = {
            '因为': 0.7, '所以': 0.7, '因此': 0.7, '从而': 0.6,
            '首先': 0.5, '其次': 0.5, '然后': 0.5, '最后': 0.5,
            '一方面': 0.6, '另一方面': 0.6, '然而': 0.5, '但是': 0.5
        }
        
        feasibility_keywords = {
            '成本': 0.8, '预算': 0.8, '时间': 0.6, '周期': 0.6,
            '资源': 0.7, '人员': 0.6, '团队': 0.5, '实施': 0.7,
            '落地': 0.7, '可行': 0.8, '风险': 0.7, '挑战': 0.6
        }
        
        innovation_keywords = {
            '创新': 0.9, '新颖': 0.8, '独特': 0.8, '首创': 0.9,
            '突破': 0.8, '先进': 0.7, '前沿': 0.7, '智能': 0.5,
            'AI': 0.5, '自动': 0.5, '个性化': 0.6, '推荐': 0.5
        }
        
        def count_keyword_score(text, keyword_dict):
            score = 0
            for keyword, weight in keyword_dict.items():
                if keyword in text:
                    score += weight
            return min(10, score * 2)  # 归一化到 0-10
        
        # 根据不同评估维度计算分数
        if criteria_id == 'completeness':
            # 完整性：基于内容长度、段落数、列表项数
            length_score = min(10, word_count / 500)  # 每 500 字得 1 分，最高 10 分
            structure_score = min(10, (paragraph_count + numbered_items + bullet_points) / 3)
            score = (length_score + structure_score) / 2
            
        elif criteria_id == 'logic':
            # 逻辑性：基于逻辑连接词和结构清晰度
            keyword_score = count_keyword_score(content, logic_keywords)
            structure_score = min(10, numbered_items / 2)  # 有序列表体现逻辑
            score = (keyword_score + structure_score) / 2
            
        elif criteria_id == 'feasibility':
            # 可行性：基于实施相关词汇
            keyword_score = count_keyword_score(content, feasibility_keywords)
            # 检查是否有具体的时间、成本、资源描述
            has_details = bool(re.search(r'\d+[个年天月]', content))
            detail_bonus = 2 if has_details else 0
            score = min(10, keyword_score + detail_bonus)
            
        elif criteria_id == 'innovation':
            # 创新性：基于创新相关词汇
            keyword_score = count_keyword_score(content, innovation_keywords)
            # 检查是否有新颖的概念或方法
            has_novel_concepts = bool(re.search(r'(新 | 创 | 独 | 首)[创新型]', content))
            novelty_bonus = 2 if has_novel_concepts else 0
            score = min(10, keyword_score + novelty_bonus)
            
        elif criteria_id == 'practicality':
            # 实用性：基于技术关键词和可操作性
            keyword_score = count_keyword_score(content, technical_keywords)
            # 检查是否有具体的步骤或方法
            has_actionable_steps = bool(re.search(r'(步骤 | 方法|流程 | 方案)', content))
            action_bonus = 2 if has_actionable_steps else 0
            score = min(10, keyword_score + action_bonus)
        else:
            score = 5  # 未知维度返回中等分数
        
        # 确保分数在 1-10 范围内
        final_score = max(1, min(10, round(score)))
        return final_score
    
    @staticmethod
    def calculate_weighted_score(scores: Dict[str, int]) -> float:
        """计算加权总分"""
        total = 0
        for criteria_id, score in scores.items():
            weight = EvaluationCriteria.CRITERIA[criteria_id]['weight']
            total += score * weight
        return round(total, 2)


class MultiModelCollaboration:
    """多模型协作系统 - 2(提示词版本) × 3(协作模式) = 6 方案"""
    
    def __init__(self):
        self.results_history = []
    
    def _run_mode_a(self, task: str, prompt_version: str) -> Dict:
        """模式 A: 直接输出"""
        start_time = time.time()
        prompt = RolePrompt.get_generator_prompt(task, version=prompt_version)
        content, elapsed = LLMCaller.call_cloud(prompt)
        total_time = time.time() - start_time
        
        return {
            'content': content,
            'time_cost': total_time,
            'llm_time': elapsed,
            'steps': [{'role': 'A', 'action': '生成', 'time': elapsed}],
        }
    
    def _run_mode_b(self, task: str, prompt_version: str) -> Dict:
        """模式 B: 自仲裁"""
        start_time = time.time()
        
        print("    Step 1: A 生成中...")
        gen_prompt = RolePrompt.get_generator_prompt(task, version=prompt_version)
        generated_content, gen_time = LLMCaller.call_cloud(gen_prompt)
        
        print("    Step 2: A 自仲裁中...")
        arb_prompt = RolePrompt.get_self_arbitration_prompt(generated_content, version=prompt_version)
        arbitration_result, arb_time = LLMCaller.call_cloud(arb_prompt)
        
        total_time = time.time() - start_time
        
        return {
            'content': f"【生成内容】\n{generated_content}\n\n【自我仲裁】\n{arbitration_result}",
            'generated_content': generated_content,
            'arbitration_result': arbitration_result,
            'time_cost': total_time,
            'llm_time': gen_time + arb_time,
            'steps': [
                {'role': 'A', 'action': '生成', 'time': gen_time},
                {'role': 'A', 'action': '自仲裁', 'time': arb_time},
            ],
        }
    
    def _run_mode_c(self, task: str, prompt_version: str) -> Dict:
        """模式 C: A→B→C→D 深度协作"""
        start_time = time.time()
        
        print("    Step 1: A 生成中...")
        gen_prompt = RolePrompt.get_generator_prompt(task, version=prompt_version)
        generated_content, gen_time = LLMCaller.call_cloud(gen_prompt)
        
        print("    Step 2: B 理论批判中...")
        theo_prompt = RolePrompt.get_theoretical_critic_prompt(generated_content, version=prompt_version)
        theoretical_critique, theo_time = LLMCaller.call_cloud(theo_prompt)
        
        print("    Step 3: C 现实批判中...")
        prac_prompt = RolePrompt.get_practical_critic_prompt(generated_content, version=prompt_version)
        practical_critique, prac_time = LLMCaller.call_cloud(prac_prompt)
        
        print("    Step 4: D 仲裁中...")
        arb_prompt = RolePrompt.get_arbitrator_prompt(
            generated_content, theoretical_critique, practical_critique, version=prompt_version
        )
        arbitration_result, arb_time = LLMCaller.call_cloud(arb_prompt)
        
        total_time = time.time() - start_time
        
        return {
            'content': f"【协作流程】\n\nStep 1 - A 生成 ({gen_time:.2f}s):\n{generated_content}\n\nStep 2 - B 理论批判 ({theo_time:.2f}s):\n{theoretical_critique}\n\nStep 3 - C 现实批判 ({prac_time:.2f}s):\n{practical_critique}\n\nStep 4 - D 仲裁 ({arb_time:.2f}s):\n{arbitration_result}",
            'generated_content': generated_content,
            'theoretical_critique': theoretical_critique,
            'practical_critique': practical_critique,
            'arbitration_result': arbitration_result,
            'time_cost': total_time,
            'llm_time': gen_time + theo_time + prac_time + arb_time,
            'steps': [
                {'role': 'A', 'action': '生成', 'time': gen_time},
                {'role': 'B', 'action': '理论批判', 'time': theo_time},
                {'role': 'C', 'action': '现实批判', 'time': prac_time},
                {'role': 'D', 'action': '仲裁', 'time': arb_time},
            ],
        }
    
    def execute_scheme(self, scheme_id: int, task: str) -> Dict:
        """
        执行指定方案
        
        方案编号映射:
          0: 原版提示词 + 直接输出
          1: 原版提示词 + 自仲裁
          2: 原版提示词 + ABCD 深度协作
          3: 优化提示词 + 直接输出
          4: 优化提示词 + 自仲裁
          5: 优化提示词 + ABCD 深度协作
        """
        prompt_version = 'original' if scheme_id < 3 else 'optimized'
        mode_id = scheme_id % 3  # 0=A, 1=B, 2=C
        
        mode_names = ['直接输出', '自仲裁', 'ABCD 深度协作']
        prompt_names = ['原版提示词', '优化提示词']
        
        label = f"方案 {scheme_id}: {prompt_names[0 if scheme_id < 3 else 1]} + {mode_names[mode_id]}"
        print(f"\n  【{label}】")
        
        if mode_id == 0:
            result = self._run_mode_a(task, prompt_version)
        elif mode_id == 1:
            result = self._run_mode_b(task, prompt_version)
        else:
            result = self._run_mode_c(task, prompt_version)
        
        result['scheme'] = str(scheme_id)
        result['scheme_name'] = label
        result['model'] = 'deepseek-v3-2-251201 (云端)'
        result['prompt_version'] = prompt_version
        result['collaboration_mode'] = ['A', 'B', 'C'][mode_id]
        
        self.results_history.append(result)
        return result


class ExperimentReporter:
    """实验报告生成器"""
    
    @staticmethod
    def generate_report(results: List[Dict], task: str, task_id: int) -> str:
        """生成实验报告"""
        report = []
        report.append("=" * 80)
        report.append(f"多模型协作机制对比实验报告")
        report.append("=" * 80)
        report.append(f"实验时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"任务编号：{task_id}")
        report.append(f"任务内容：{task[:100]}...")
        report.append("")
        
        # 方案对比
        report.append("━" * 80)
        report.append("一、方案对比总览")
        report.append("━" * 80)
        
        headers = ["方案", "名称", "模型", "耗时 (s)", "LLM 调用次数"]
        report.append(f"{headers[0]:<6} {headers[1]:<30} {headers[2]:<25} {headers[3]:<12} {headers[4]}")
        report.append("-" * 80)
        
        for result in results:
            llm_calls = len(result.get('steps', [1]))
            model_name = result.get('model', 'N/A')
            report.append(
                f"{result['scheme']:<6} {result['scheme_name']:<30} {model_name:<25} "
                f"{result['time_cost']:<12.2f} {llm_calls}"
            )
        
        report.append("")
        
        # 效率分析
        report.append("━" * 80)
        report.append("二、效率分析")
        report.append("━" * 80)
        
        for result in results:
            llm_calls = len(result.get('steps', [1]))
            avg_call_time = result['llm_time'] / llm_calls if llm_calls > 0 else 0
            report.append(f"\n方案{result['scheme']} ({result['scheme_name']}):")
            report.append(f"  模型：{result.get('model', 'N/A')}")
            report.append(f"  总耗时：{result['time_cost']:.2f}s")
            report.append(f"  LLM 调用时间：{result['llm_time']:.2f}s")
            report.append(f"  调用次数：{llm_calls}")
            report.append(f"  平均每次调用：{avg_call_time:.2f}s")
            
            if 'steps' in result:
                report.append("  步骤详情:")
                for step in result['steps']:
                    model_name = step.get('model', 'N/A')
                    report.append(f"    - {step['role']}.{step['action']} ({model_name}): {step['time']:.2f}s")
        
        report.append("")
        
        # 内容示例
        report.append("━" * 80)
        report.append("三、各方案输出示例 (前 300 字)")
        report.append("━" * 80)
        
        for result in results:
            report.append(f"\n【方案{result['scheme']}】{result['scheme_name']}")
            report.append("-" * 80)
            report.append(result['content'][:300])
            report.append("...")
            report.append("")
        
        # 结论
        report.append("━" * 80)
        report.append("四、实验结论")
        report.append("━" * 80)
        
        # 按耗时排序
        sorted_by_time = sorted(results, key=lambda x: x['time_cost'])
        report.append(f"1. 效率排名：")
        for i, result in enumerate(sorted_by_time):
            report.append(f"   {i+1}. 方案{result['scheme']} ({result['scheme_name']}) - {result['time_cost']:.2f}s")
        
        report.append(f"\n2. 实验目的:")
        report.append(f"   - 对比本地轻量化模型 (qwen3.5:4b) 与云端高性能模型 (DeepSeek V3)")
        report.append(f"   - 评估方案 1(自仲裁) 和方案 2(多角色协作) 对输出质量的提升效果")
        report.append(f"   - 验证思考机制对轻量化模型性能的影响")
        
        report.append(f"\n3. 关键发现:")
        report.append(f"   - 云端模型 (方案 0) 耗时：{results[0]['time_cost']:.2f}s")
        local_schemes = [r for r in results if r.get('model') == ModelConfig.LOCAL_MODEL_NAME]
        if local_schemes:
            fastest_local = min(local_schemes, key=lambda x: x['time_cost'])
            report.append(f"   - 本地模型最快方案 (方案{fastest_local['scheme']})：{fastest_local['time_cost']:.2f}s")
        
        report.append("")
        report.append("=" * 80)
        report.append("实验报告结束")
        report.append("=" * 80)
        report.append("")
        report.append("【AI 评估备注】")
        report.append("评估将由 AI 助手根据实验结果手动进行，包括：")
        report.append("1. 输出质量对比")
        report.append("2. 思考机制对轻量模型的提升效果")
        report.append("3. 本地模型与云端模型的性能差异")
        report.append("4. 性价比分析")
        
        return "\n".join(report)


def check_available_models():
    """检查本地 Ollama 模型"""
    print("=" * 80)
    print("检查本地 Ollama 模型...")
    print("=" * 80)
    
    try:
        result = subprocess.run(
            [ModelConfig.OLLAMA_PATH, 'list'],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print("已安装模型:")
            print(result.stdout)
            
            required_models = [ModelConfig.LOCAL_MODEL_NAME, ModelConfig.LOCAL_MODEL_SMALL]
            available_models = result.stdout
            
            missing = []
            for model in required_models:
                if model not in available_models:
                    missing.append(model)
            
            if missing:
                print(f"\n⚠️  缺少模型：{missing}")
                print("建议运行以下命令安装:")
                for model in missing:
                    print(f"  ollama pull {model}")
                return False
            else:
                print("\n✅ 所需模型均已安装")
                return True
        else:
            print(f"❌ 获取模型列表失败：{result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 检查失败：{e}")
        return False


def run_experiment(task_id: int = 1):
    """运行完整实验"""
    print("\n" + "=" * 80)
    print("多模型协作机制对比实验")
    print("=" * 80)
    print(f"开始时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 检查模型
    if not check_available_models():
        print("\n⚠️  模型检查未通过，但继续尝试实验...")
    
    # 获取任务
    task = ExperimentTask.get_task(task_id)
    print(f"\n实验任务 (编号{task_id}):")
    print("-" * 80)
    print(task[:200] + "...")
    print("-" * 80)
    
    # 创建协作系统
    system = MultiModelCollaboration()
    
    # 实验开始前清理所有运行中的模型
    print("\n实验开始前清理显存...")
    LLMCaller.stop_all_models()
    
    # 重新测试超时方案 (方案 0 和方案 3，超时阈值已提高到 500s)
    results = []
    retry_schemes = [0, 3]
    
    for scheme_id in retry_schemes:
        try:
            result = system.execute_scheme(scheme_id, task)
            results.append(result)
            print(f"  ✅ 方案 {scheme_id} 完成 - 耗时：{result['time_cost']:.2f}s")
        except Exception as e:
            print(f"  ❌ 方案 {scheme_id} 失败：{e}")
    
    # 生成报告
    if results:
        print("\n" + "=" * 80)
        print("生成实验报告...")
        print("=" * 80)
        
        report = ExperimentReporter.generate_report(results, task, task_id)
        print(report)
        
        # 保存报告
        report_file = f"e:\\PROME\\tests\\exps\\reports\\exp002_task{task_id}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"\n📄 报告已保存：{report_file}")
        
        # 保存原始数据
        data_file = f"e:\\PROME\\tests\\exps\\reports\\exp002_task{task_id}_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(data_file, 'w', encoding='utf-8') as f:
            # 序列化结果
            serializable_results = []
            for r in results:
                sr = r.copy()
                serializable_results.append(sr)
            json.dump(serializable_results, f, ensure_ascii=False, indent=2)
        
        print(f"📊 数据已保存：{data_file}")
        
        return results
    else:
        print("\n❌ 所有方案均失败，无法生成报告")
        return None


if __name__ == "__main__":
    import sys
    
    # 确保 reports 目录存在
    import os
    os.makedirs("e:\\PROME\\tests\\exps\\reports", exist_ok=True)
    
    # 选择任务
    task_id = 1
    if len(sys.argv) > 1:
        task_id = int(sys.argv[1])
    
    print(f"\n选择任务：{task_id}")
    print("1 - 在线教育平台设计")
    print("2 - 健康管理 APP 决策")
    print("3 - 城市交通解决方案")
    
    # 运行实验
    results = run_experiment(task_id)
    
    if results:
        print("\n" + "=" * 80)
        print("实验完成!")
        print("=" * 80)
        
        # 简单总结
        print(f"\n🏆 最快方案：方案{min(results, key=lambda x: x['time_cost'])['scheme']} - {min(results, key=lambda x: x['time_cost'])['scheme_name']}")
        print(f"   耗时：{min(results, key=lambda x: x['time_cost'])['time_cost']:.2f}秒")
        print(f"\n📋 所有方案耗时对比：")
        for r in sorted(results, key=lambda x: x['time_cost']):
            print(f"   - 方案 {r['scheme']} ({r['scheme_name']}): {r['time_cost']:.2f}s ({len(r.get('steps', []))}次 LLM 调用)")
