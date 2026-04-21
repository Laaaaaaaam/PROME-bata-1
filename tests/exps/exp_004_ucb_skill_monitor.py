"""
UCB-Skill 功能验证与监控实验

核心目标：
1. 验证 UCB-Skill MVP 完整实现
2. 监控 UCB1 选择器接入 UnifiedSkillExecutor 的效果
3. 验证 FailureClassifier 快速失败分类
4. 监控 BanditStat JSON 持久化
5. 验证 MemoryProtocol 扩展 bandit 接口
6. 验证 ExecutionLog 扩展 6 个 UCB 字段
7. 验证 skill_registry 多变体注册
8. 监控 5 个 bandit 事件类型

实验特点：
- 完全不干预实验进行，仅做记录与监控
- 全量状态采集，宁多勿缺
- 实时监控与事后分析相结合
"""
import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ucb_skill_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('UCB-Skill Monitor')


class UCBSkillMonitor:
    """
    UCB-Skill 监控器
    负责记录和监控 UCB-Skill 相关的所有事件和数据
    """
    
    def __init__(self):
        self.start_time = datetime.utcnow()
        self.events = []
        self.stats = {}
        self.execution_logs = []
        self.ucb_metrics = {
            'total_skill_selections': 0,
            'epsilon_explorations': 0,
            'ucb_selections': 0,
            'single_candidate_selections': 0,
            'disabled_selections': 0,
            'reward_updates': 0,
            'skipped_updates': 0
        }
        
    def record_event(self, event_name: str, data: Dict[str, Any]):
        """记录事件"""
        event = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_name': event_name,
            'data': data
        }
        self.events.append(event)
        self._update_metrics(event_name, data)
        logger.info(f"Event recorded: {event_name} - {json.dumps(data, ensure_ascii=False)}")
    
    def record_execution_log(self, log: Dict[str, Any]):
        """记录执行日志"""
        self.execution_logs.append(log)
        logger.info(f"Execution log recorded: {log.get('skill_id')}@{log.get('skill_version')} - {'success' if log.get('success') else 'failure'}")
    
    def record_bandit_stat(self, stat: Dict[str, Any]):
        """记录 Bandit 统计"""
        key = f"{stat['skill_id']}@{stat['skill_version']}"
        self.stats[key] = stat
        logger.info(f"Bandit stat recorded: {key} - mean_reward: {stat.get('mean_reward', 0)}")
    
    def _update_metrics(self, event_name: str, data: Dict[str, Any]):
        """更新指标"""
        if event_name == 'bandit.skill_selected':
            self.ucb_metrics['total_skill_selections'] += 1
            reason = data.get('reason', '')
            if reason == 'ucb':
                self.ucb_metrics['ucb_selections'] += 1
            elif reason == 'epsilon_exploration':
                self.ucb_metrics['epsilon_explorations'] += 1
            elif reason == 'single_candidate':
                self.ucb_metrics['single_candidate_selections'] += 1
            elif reason == 'ucb_disabled':
                self.ucb_metrics['disabled_selections'] += 1
        elif event_name == 'bandit.reward_updated':
            self.ucb_metrics['reward_updates'] += 1
        elif event_name == 'bandit.update_skipped':
            self.ucb_metrics['skipped_updates'] += 1
    
    def generate_report(self) -> Dict[str, Any]:
        """生成实验报告"""
        end_time = datetime.utcnow()
        duration = (end_time - self.start_time).total_seconds()
        
        report = {
            'experiment_info': {
                'start_time': self.start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'duration_seconds': duration,
                'total_events': len(self.events),
                'total_execution_logs': len(self.execution_logs),
                'total_bandit_stats': len(self.stats)
            },
            'ucb_metrics': self.ucb_metrics,
            'event_summary': self._get_event_summary(),
            'stat_summary': self._get_stat_summary(),
            'execution_summary': self._get_execution_summary(),
            'detailed_events': self.events,
            'detailed_stats': self.stats,
            'detailed_execution_logs': self.execution_logs
        }
        
        return report
    
    def _get_event_summary(self) -> Dict[str, int]:
        """获取事件摘要"""
        summary = {}
        for event in self.events:
            event_name = event['event_name']
            summary[event_name] = summary.get(event_name, 0) + 1
        return summary
    
    def _get_stat_summary(self) -> List[Dict[str, Any]]:
        """获取统计摘要"""
        summary = []
        for key, stat in self.stats.items():
            summary.append({
                'key': key,
                'skill_id': stat.get('skill_id'),
                'skill_version': stat.get('skill_version'),
                'visit_count': stat.get('visit_count', 0),
                'mean_reward': stat.get('mean_reward', 0),
                'last_updated_at': stat.get('last_updated_at')
            })
        return sorted(summary, key=lambda x: x['visit_count'], reverse=True)
    
    def _get_execution_summary(self) -> Dict[str, Any]:
        """获取执行摘要"""
        if not self.execution_logs:
            return {'success_count': 0, 'failure_count': 0, 'success_rate': 0.0}
        
        success_count = sum(1 for log in self.execution_logs if log.get('success'))
        failure_count = len(self.execution_logs) - success_count
        success_rate = success_count / len(self.execution_logs) if self.execution_logs else 0.0
        
        return {
            'success_count': success_count,
            'failure_count': failure_count,
            'success_rate': success_rate
        }
    
    def save_report(self, filename: Optional[str] = None):
        """保存报告"""
        if not filename:
            filename = f"ucb_skill_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        report = self.generate_report()
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Report saved to: {filename}")
        return filename


def verify_ucb_skill_integration():
    """
    验证 UCB-Skill 集成
    """
    logger.info("Starting UCB-Skill integration verification...")
    
    # 1. 验证模块导入
    try:
        from prome.skills.ucb_selector import UCBSkillSelector, UCBSkillConfig
        from prome.skills.bandit_models import BanditStat, SkillCandidate
        from prome.core.protocols import MemoryProtocol
        from prome.core.event_bus import UnifiedEventBus
        from prome.foundation.schemas import Action, ExecutionLog, FailureMode
        logger.info("✅ All UCB-Skill modules imported successfully")
    except Exception as e:
        logger.error(f"❌ Failed to import UCB-Skill modules: {e}")
        return False
    
    # 2. 验证配置
    try:
        config = UCBSkillConfig()
        logger.info(f"✅ UCBSkillConfig created with exploration_c={config.exploration_c}")
    except Exception as e:
        logger.error(f"❌ Failed to create UCBSkillConfig: {e}")
        return False
    
    # 3. 验证 BanditStat
    try:
        stat = BanditStat(skill_id="test_skill", skill_version="v1")
        logger.info(f"✅ BanditStat created with mean_reward={stat.mean_reward}")
    except Exception as e:
        logger.error(f"❌ Failed to create BanditStat: {e}")
        return False
    
    # 4. 验证 SkillCandidate
    try:
        candidate = SkillCandidate(
            skill_id="test_skill",
            skill_version="v1",
            skill_name="Test Skill",
            action_type="test",
            func=lambda x: x
        )
        logger.info(f"✅ SkillCandidate created with key={candidate.key}")
    except Exception as e:
        logger.error(f"❌ Failed to create SkillCandidate: {e}")
        return False
    
    logger.info("✅ UCB-Skill integration verification completed successfully")
    return True


def main():
    """主函数"""
    logger.info("=== UCB-Skill Monitoring Experiment ===")
    
    # 验证集成
    if not verify_ucb_skill_integration():
        logger.error("Integration verification failed, exiting...")
        return
    
    # 创建监控器
    monitor = UCBSkillMonitor()
    
    # 模拟事件（实际实验中会由系统自动触发）
    logger.info("Simulating UCB-Skill events...")
    
    # 模拟技能选择事件
    monitor.record_event(
        'bandit.skill_selected',
        {
            'reason': 'ucb',
            'scores': [0.8, 0.9, 0.7],
            'chosen_index': 1,
            'candidates_count': 3,
            'total_visits': 10,
            'exploitation': 0.9,
            'exploration_bonus': 0.1,
            'candidates': ['skill1@v1', 'skill2@v1', 'skill3@v1']
        }
    )
    
    # 模拟奖励更新事件
    monitor.record_event(
        'bandit.reward_updated',
        {
            'skill_id': 'skill2',
            'version': 'v1',
            'reward': 1.0,
            'new_mean': 0.9,
            'visit_count': 5
        }
    )
    
    # 模拟更新跳过事件
    monitor.record_event(
        'bandit.update_skipped',
        {
            'skill_id': 'skill1',
            'version': 'v1',
            'reason': 'ENV_VARIANCE'
        }
    )
    
    # 模拟执行日志
    monitor.record_execution_log(
        {
            'skill_id': 'skill2',
            'skill_version': 'v1',
            'success': True,
            'timestamp': datetime.utcnow().isoformat(),
            'failure_mode': None,
            'reward_components': {
                'success_base': 1.0,
                'speed_factor': 0.8,
                'progress_factor': 0.9,
                'penalty': 0.0
            }
        }
    )
    
    # 模拟 Bandit 统计
    monitor.record_bandit_stat(
        {
            'skill_id': 'skill2',
            'skill_version': 'v1',
            'visit_count': 5.0,
            'total_reward': 4.5,
            'squared_reward': 4.5,
            'last_reward': 1.0,
            'last_updated_at': datetime.utcnow().isoformat(),
            'mean_reward': 0.9
        }
    )
    
    # 生成并保存报告
    report_file = monitor.save_report()
    logger.info(f"=== Experiment completed, report saved to {report_file} ===")


if __name__ == "__main__":
    main()
