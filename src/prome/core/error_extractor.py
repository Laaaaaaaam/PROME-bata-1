"""
错误特征提取和向量化模块
用于从执行日志中提取错误特征并生成向量表示
"""
import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from collections import Counter

from ..foundation.schemas import ExecutionLog

logger = logging.getLogger(__name__)


class ErrorFeatureExtractor:
    """
    错误特征提取器
    从执行日志中提取关键特征用于向量化和检索
    """
    
    def __init__(self):
        self.error_patterns = {
            'timeout': [
                r'timeout', r'timed out', r'time out',
                r'execution time exceeded', r'deadline exceeded'
            ],
            'parameter_error': [
                r'invalid parameter', r'parameter error', r'wrong parameter',
                r'missing parameter', r'incorrect parameter', r'parameter validation failed'
            ],
            'not_found': [
                r'not found', r'does not exist', r'no such',
                r'missing', r'unavailable', r'cannot find'
            ],
            'permission_error': [
                r'permission denied', r'access denied', r'unauthorized',
                r'forbidden', r'not allowed', r'insufficient permissions'
            ],
            'network_error': [
                r'connection failed', r'network error', r'connection refused',
                r'network unreachable', r'connection timeout', r'socket error'
            ],
            'resource_error': [
                r'out of memory', r'insufficient resources', r'resource exhausted',
                r'memory limit exceeded', r'disk full', r'quota exceeded'
            ],
            'state_error': [
                r'invalid state', r'illegal state', r'state error',
                r'unexpected state', r'state transition failed'
            ],
            'execution_error': [
                r'execution failed', r'runtime error', r'exception',
                r'error occurred', r'failed to execute'
            ]
        }
        
        self.context_keywords = {
            'environment': ['environment', 'location', 'setting', 'context'],
            'object': ['object', 'target', 'item', 'entity'],
            'action': ['action', 'operation', 'task', 'execution'],
            'parameter': ['parameter', 'argument', 'input', 'config'],
            'result': ['result', 'output', 'outcome', 'feedback']
        }
    
    def extract_features(self, log: ExecutionLog) -> Dict[str, Any]:
        """
        从执行日志中提取错误特征
        
        Args:
            log: 执行日志
            
        Returns:
            特征字典
        """
        features = {
            'error_id': str(log.log_id),
            'timestamp': log.timestamp.isoformat(),
            'skill_name': log.action.skill_name,
            'parameters': log.action.parameters,
            'success': log.success,
            'error_type': 'unknown',
            'error_category': 'unknown',
            'error_keywords': [],
            'error_context': {},
            'severity': 'medium',
            'error_signature': ''
        }
        
        if log.success:
            features['error_type'] = 'none'
            features['severity'] = 'none'
            return features
        
        error_text = self._combine_error_text(log)
        
        features['error_type'] = self._classify_error_type(error_text)
        features['error_category'] = self._categorize_error(error_text)
        features['error_keywords'] = self._extract_keywords(error_text)
        features['error_context'] = self._extract_context(log)
        features['severity'] = self._assess_severity(log)
        features['error_signature'] = self._generate_signature(log)
        
        logger.info(f"提取错误特征: 类型={features['error_type']}, 类别={features['error_category']}, 严重性={features['severity']}")
        
        return features
    
    def create_searchable_text(self, log: ExecutionLog) -> str:
        """
        创建用于向量检索的可搜索文本
        
        Args:
            log: 执行日志
            
        Returns:
            可搜索文本
        """
        features = self.extract_features(log)
        
        searchable_parts = [
            f"技能: {log.action.skill_name}",
            f"错误类型: {features['error_type']}",
            f"错误类别: {features['error_category']}",
            f"严重性: {features['severity']}",
            f"参数: {log.action.parameters}",
            f"预期结果: {log.expected_outcome}",
            f"实际反馈: {log.actual_feedback}",
            f"错误信息: {log.error_delta}",
            f"关键词: {', '.join(features['error_keywords'])}"
        ]
        
        return " | ".join(searchable_parts)
    
    def create_error_summary(self, log: ExecutionLog) -> str:
        """
        创建错误摘要
        
        Args:
            log: 执行日志
            
        Returns:
            错误摘要
        """
        features = self.extract_features(log)
        
        summary = f"""
        错误摘要:
        - 技能: {log.action.skill_name}
        - 错误类型: {features['error_type']}
        - 严重性: {features['severity']}
        - 错误信息: {log.error_delta}
        - 参数: {log.action.parameters}
        - 时间: {log.timestamp.isoformat()}
        """
        
        return summary.strip()
    
    def _combine_error_text(self, log: ExecutionLog) -> str:
        """合并所有错误相关文本"""
        parts = []
        
        if log.error_delta:
            parts.append(log.error_delta)
        
        if log.actual_feedback and isinstance(log.actual_feedback, dict):
            if 'error' in log.actual_feedback:
                parts.append(str(log.actual_feedback['error']))
            if 'message' in log.actual_feedback:
                parts.append(str(log.actual_feedback['message']))
        
        if log.expected_outcome:
            parts.append(log.expected_outcome)
        
        return " ".join(parts)
    
    def _classify_error_type(self, error_text: str) -> str:
        """分类错误类型"""
        error_lower = error_text.lower()
        
        for error_type, patterns in self.error_patterns.items():
            for pattern in patterns:
                if re.search(pattern, error_lower):
                    return error_type
        
        return 'unknown'
    
    def _categorize_error(self, error_text: str) -> str:
        """错误类别分类"""
        error_lower = error_text.lower()
        
        if any(word in error_lower for word in ['critical', 'fatal', 'crash', 'system']):
            return 'critical'
        elif any(word in error_lower for word in ['error', 'failed', 'exception']):
            return 'error'
        elif any(word in error_lower for word in ['warning', 'warn', 'deprecated']):
            return 'warning'
        else:
            return 'info'
    
    def _extract_keywords(self, error_text: str) -> List[str]:
        """提取关键词"""
        words = re.findall(r'\b[a-zA-Z]{3,}\b', error_text.lower())
        
        stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'out'}
        filtered_words = [word for word in words if word not in stop_words]
        
        word_counts = Counter(filtered_words)
        
        return [word for word, count in word_counts.most_common(10)]
    
    def _extract_context(self, log: ExecutionLog) -> Dict[str, Any]:
        """提取错误上下文"""
        context = {}
        
        if log.pre_state and log.pre_state.features:
            context['pre_state'] = log.pre_state.features
        
        if log.post_state and log.post_state.features:
            context['post_state'] = log.post_state.features
        
        if log.action.parameters:
            context['parameters'] = log.action.parameters
        
        return context
    
    def _assess_severity(self, log: ExecutionLog) -> str:
        """评估错误严重性"""
        if not log.error_delta:
            return 'low'
        
        error_lower = log.error_delta.lower()
        
        critical_keywords = ['critical', 'fatal', 'crash', 'system failure', 'data loss']
        high_keywords = ['error', 'failed', 'exception', 'timeout', 'unavailable']
        medium_keywords = ['warning', 'deprecated', 'retry', 'temporary']
        
        if any(keyword in error_lower for keyword in critical_keywords):
            return 'critical'
        elif any(keyword in error_lower for keyword in high_keywords):
            return 'high'
        elif any(keyword in error_lower for keyword in medium_keywords):
            return 'medium'
        else:
            return 'low'
    
    def _generate_signature(self, log: ExecutionLog) -> str:
        """生成错误签名（用于快速匹配）"""
        error_type = self._classify_error_type(self._combine_error_text(log))
        skill_name = log.action.skill_name
        
        param_keys = sorted(log.action.parameters.keys()) if log.action.parameters else []
        param_signature = "_".join(param_keys)
        
        return f"{skill_name}_{error_type}_{param_signature}"
    
    def compare_errors(self, log1: ExecutionLog, log2: ExecutionLog) -> float:
        """
        比较两个错误的相似度
        
        Args:
            log1: 第一个执行日志
            log2: 第二个执行日志
            
        Returns:
            相似度分数 (0-1)
        """
        features1 = self.extract_features(log1)
        features2 = self.extract_features(log2)
        
        score = 0.0
        
        if features1['skill_name'] == features2['skill_name']:
            score += 0.3
        
        if features1['error_type'] == features2['error_type']:
            score += 0.3
        
        if features1['error_signature'] == features2['error_signature']:
            score += 0.2
        
        keywords1 = set(features1['error_keywords'])
        keywords2 = set(features2['error_keywords'])
        if keywords1 and keywords2:
            keyword_similarity = len(keywords1 & keywords2) / len(keywords1 | keywords2)
            score += 0.2 * keyword_similarity
        
        return min(score, 1.0)
    
    def get_error_pattern_suggestions(self, error_type: str) -> List[str]:
        """
        根据错误类型获取处理建议
        
        Args:
            error_type: 错误类型
            
        Returns:
            处理建议列表
        """
        suggestions = {
            'timeout': [
                '增加超时时间限制',
                '优化执行流程以提高效率',
                '检查网络连接状态',
                '分批处理大量数据'
            ],
            'parameter_error': [
                '验证参数格式和类型',
                '检查参数范围和约束',
                '提供默认参数值',
                '添加参数验证逻辑'
            ],
            'not_found': [
                '检查目标是否存在',
                '验证路径或标识符',
                '更新引用资源',
                '添加资源存在性检查'
            ],
            'permission_error': [
                '检查用户权限设置',
                '验证访问控制列表',
                '请求必要的权限',
                '使用管理员权限执行'
            ],
            'network_error': [
                '检查网络连接',
                '重试连接',
                '使用备用网络路径',
                '增加连接超时时间'
            ],
            'resource_error': [
                '释放不必要的资源',
                '增加系统资源',
                '优化资源使用效率',
                '实施资源配额管理'
            ],
            'state_error': [
                '验证当前状态',
                '重置到已知状态',
                '检查状态转换逻辑',
                '添加状态验证检查'
            ],
            'execution_error': [
                '检查执行环境',
                '验证依赖项',
                '添加异常处理',
                '记录详细日志'
            ],
            'unknown': [
                '收集更多错误信息',
                '检查系统日志',
                '联系技术支持',
                '尝试重现错误'
            ]
        }
        
        return suggestions.get(error_type, suggestions['unknown'])
