"""
可视化分析工具
展示学习过程和结果
"""
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class PlotData:
    x: np.ndarray
    y: np.ndarray
    label: str = ""
    color: str = "blue"
    linestyle: str = "-"


class Visualizer:
    """
    可视化工具类
    支持文本和ASCII图形输出
    """
    
    @staticmethod
    def plot_learning_curve(
        rewards: List[float],
        title: str = "Learning Curve",
        window: int = 10,
        show_std: bool = True
    ) -> str:
        if not rewards:
            return "No data to plot"
        
        rewards = np.array(rewards)
        episodes = np.arange(len(rewards))
        
        smoothed = Visualizer._moving_average(rewards, window)
        
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f" {title}")
        lines.append(f"{'='*60}")
        
        max_reward = max(smoothed) if len(smoothed) > 0 else max(rewards)
        min_reward = min(smoothed) if len(smoothed) > 0 else min(rewards)
        reward_range = max_reward - min_reward if max_reward != min_reward else 1
        
        height = 15
        width = 50
        
        grid = [[' ' for _ in range(width)] for _ in range(height)]
        
        for i, r in enumerate(smoothed):
            x = int(i * (width - 1) / max(len(smoothed) - 1, 1))
            y = int((max_reward - r) / reward_range * (height - 1))
            y = max(0, min(height - 1, y))
            grid[y][x] = '*'
        
        lines.append(f"  Max: {max_reward:.2f}")
        for row in reversed(grid):
            lines.append(f"  |{''.join(row)}|")
        lines.append(f"  Min: {min_reward:.2f}")
        lines.append(f"  +{'-'*width}+")
        lines.append(f"  Episode: 0{' '*(width-20)}{len(rewards)}")
        
        lines.append(f"\n  Statistics:")
        lines.append(f"    Total Episodes: {len(rewards)}")
        lines.append(f"    Average Reward: {np.mean(rewards):.2f}")
        lines.append(f"    Final Avg (last {window}): {np.mean(rewards[-window:]):.2f}")
        lines.append(f"    Std Dev: {np.std(rewards):.2f}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def plot_comparison(
        results: Dict[str, List[float]],
        title: str = "Strategy Comparison",
        window: int = 10
    ) -> str:
        if not results:
            return "No data to compare"
        
        lines = []
        lines.append(f"\n{'='*70}")
        lines.append(f" {title}")
        lines.append(f"{'='*70}")
        
        all_rewards = []
        for rewards in results.values():
            all_rewards.extend(rewards)
        
        if not all_rewards:
            return "No data to compare"
        
        max_reward = max(all_rewards)
        min_reward = min(all_rewards)
        reward_range = max_reward - min_reward if max_reward != min_reward else 1
        
        max_len = max(len(r) for r in results.values())
        
        height = 20
        width = 60
        
        symbols = ['*', '#', '+', 'o', 'x', '@']
        colors = ['blue', 'green', 'red', 'yellow', 'purple', 'cyan']
        
        grid = [[' ' for _ in range(width)] for _ in range(height)]
        
        legend = []
        for i, (name, rewards) in enumerate(results.items()):
            symbol = symbols[i % len(symbols)]
            smoothed = Visualizer._moving_average(np.array(rewards), window)
            legend.append(f"  {symbol} {name}: avg={np.mean(rewards):.2f}")
            
            for j, r in enumerate(smoothed):
                x = int(j * (width - 1) / max(max_len - 1, 1))
                y = int((max_reward - r) / reward_range * (height - 1))
                y = max(0, min(height - 1, y))
                if grid[y][x] == ' ':
                    grid[y][x] = symbol
        
        lines.append(f"  Max Reward: {max_reward:.2f}")
        for row in reversed(grid):
            lines.append(f"  |{''.join(row)}|")
        lines.append(f"  Min Reward: {min_reward:.2f}")
        lines.append(f"  +{'-'*width}+")
        
        lines.append(f"\n  Legend:")
        lines.extend(legend)
        
        return '\n'.join(lines)
    
    @staticmethod
    def plot_action_distribution(
        action_counts: Dict[int, int],
        title: str = "Action Distribution"
    ) -> str:
        if not action_counts:
            return "No action data"
        
        lines = []
        lines.append(f"\n{'='*50}")
        lines.append(f" {title}")
        lines.append(f"{'='*50}")
        
        total = sum(action_counts.values())
        max_count = max(action_counts.values())
        bar_width = 30
        
        for action in sorted(action_counts.keys()):
            count = action_counts[action]
            bar_len = int(count / max_count * bar_width) if max_count > 0 else 0
            bar = '█' * bar_len
            pct = count / total * 100 if total > 0 else 0
            lines.append(f"  Action {action:2d}: {bar:<{bar_width}} {count:5d} ({pct:5.1f}%)")
        
        lines.append(f"\n  Total actions: {total}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def plot_exploration_rate(
        exploration_rates: List[float],
        title: str = "Exploration Rate Over Time"
    ) -> str:
        if not exploration_rates:
            return "No exploration data"
        
        lines = []
        lines.append(f"\n{'='*50}")
        lines.append(f" {title}")
        lines.append(f"{'='*50}")
        
        height = 10
        width = 40
        
        grid = [[' ' for _ in range(width)] for _ in range(height)]
        
        for i, rate in enumerate(exploration_rates):
            x = int(i * (width - 1) / max(len(exploration_rates) - 1, 1))
            y = int((1 - rate) * (height - 1))
            y = max(0, min(height - 1, y))
            grid[y][x] = '.'
        
        lines.append(f"  Rate: 1.0")
        for row in reversed(grid):
            lines.append(f"  |{''.join(row)}|")
        lines.append(f"  Rate: 0.0")
        lines.append(f"  +{'-'*width}+")
        
        avg_rate = np.mean(exploration_rates)
        final_rate = exploration_rates[-1]
        lines.append(f"\n  Average: {avg_rate:.2%}, Final: {final_rate:.2%}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def plot_hypothesis_priorities(
        priorities: List[Tuple[str, float]],
        title: str = "Hypothesis Priorities"
    ) -> str:
        if not priorities:
            return "No hypothesis data"
        
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f" {title}")
        lines.append(f"{'='*60}")
        
        max_score = max(p[1] for p in priorities) if priorities else 1
        bar_width = 30
        
        for i, (name, score) in enumerate(priorities[:10]):
            bar_len = int(score / max_score * bar_width) if max_score != 0 else 0
            bar = '█' * bar_len
            lines.append(f"  {i+1:2d}. {name[:20]:<20} {bar:<{bar_width}} {score:.4f}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def generate_report(
        experiment_results: Dict[str, Any],
        include_plots: bool = True
    ) -> str:
        lines = []
        lines.append("\n" + "=" * 70)
        lines.append(" REINFORCEMENT LEARNING EXPERIMENT REPORT")
        lines.append("=" * 70)
        
        lines.append(f"\nExperiment ID: {experiment_results.get('experiment_id', 'N/A')}")
        lines.append(f"Strategy: {experiment_results.get('strategy_name', 'N/A')}")
        lines.append(f"Environment: {experiment_results.get('environment_name', 'N/A')}")
        lines.append(f"Total Time: {experiment_results.get('total_time', 0):.2f}s")
        lines.append(f"Convergence Episode: {experiment_results.get('convergence_episode', -1)}")
        
        if 'final_metrics' in experiment_results:
            metrics = experiment_results['final_metrics']
            lines.append(f"\nFinal Metrics:")
            lines.append(f"  Cumulative Reward: {metrics.get('cumulative_reward', 0):.2f}")
            lines.append(f"  Total Steps: {metrics.get('total_steps', 0)}")
            lines.append(f"  Exploration Rate: {metrics.get('exploration_rate', 0):.2%}")
            lines.append(f"  Average Reward: {metrics.get('average_reward', 0):.4f}")
        
        if include_plots and 'episodes' in experiment_results:
            rewards = [e['total_reward'] for e in experiment_results['episodes']]
            lines.append(Visualizer.plot_learning_curve(rewards, "Training Progress"))
        
        lines.append("\n" + "=" * 70)
        
        return '\n'.join(lines)
    
    @staticmethod
    def _moving_average(data: np.ndarray, window: int) -> np.ndarray:
        if len(data) < window:
            return data
        
        weights = np.ones(window) / window
        return np.convolve(data, weights, mode='valid')


class MetricsTracker:
    """
    指标追踪器
    记录和分析训练过程中的各项指标
    """
    
    def __init__(self):
        self.episode_rewards: List[float] = []
        self.episode_lengths: List[int] = []
        self.exploration_rates: List[float] = []
        self.action_counts: Dict[int, int] = {}
        self.regret_history: List[float] = []
        self.timestamps: List[str] = []
    
    def record_episode(
        self,
        reward: float,
        length: int,
        exploration_rate: float,
        action_counts: Optional[Dict[int, int]] = None,
        regret: Optional[float] = None
    ):
        from datetime import datetime
        
        self.episode_rewards.append(reward)
        self.episode_lengths.append(length)
        self.exploration_rates.append(exploration_rate)
        self.timestamps.append(datetime.utcnow().isoformat())
        
        if action_counts:
            for action, count in action_counts.items():
                self.action_counts[action] = self.action_counts.get(action, 0) + count
        
        if regret is not None:
            self.regret_history.append(regret)
    
    def get_summary(self) -> Dict[str, Any]:
        if not self.episode_rewards:
            return {}
        
        return {
            "total_episodes": len(self.episode_rewards),
            "avg_reward": np.mean(self.episode_rewards),
            "std_reward": np.std(self.episode_rewards),
            "max_reward": np.max(self.episode_rewards),
            "min_reward": np.min(self.episode_rewards),
            "avg_length": np.mean(self.episode_lengths),
            "final_exploration_rate": self.exploration_rates[-1] if self.exploration_rates else 0,
            "total_regret": sum(self.regret_history) if self.regret_history else 0,
            "action_distribution": dict(self.action_counts)
        }
    
    def get_recent_performance(self, n: int = 100) -> Dict[str, float]:
        if len(self.episode_rewards) < n:
            return self.get_summary()
        
        recent_rewards = self.episode_rewards[-n:]
        recent_lengths = self.episode_lengths[-n:]
        
        return {
            "recent_avg_reward": np.mean(recent_rewards),
            "recent_std_reward": np.std(recent_rewards),
            "recent_avg_length": np.mean(recent_lengths),
            "trend": "improving" if np.mean(recent_rewards[-10:]) > np.mean(recent_rewards[:10]) else "declining"
        }
    
    def check_convergence(
        self,
        window: int = 50,
        threshold: float = 0.05
    ) -> Tuple[bool, int]:
        if len(self.episode_rewards) < window * 2:
            return False, -1
        
        for i in range(window, len(self.episode_rewards) - window):
            before = np.mean(self.episode_rewards[i-window:i])
            after = np.mean(self.episode_rewards[i:i+window])
            
            if abs(after - before) / (abs(before) + 1e-6) < threshold:
                return True, i
        
        return False, -1
    
    def export_to_csv(self, filepath: str) -> None:
        import csv
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['episode', 'reward', 'length', 'exploration_rate', 'timestamp'])
            
            for i in range(len(self.episode_rewards)):
                writer.writerow([
                    i + 1,
                    self.episode_rewards[i],
                    self.episode_lengths[i],
                    self.exploration_rates[i] if i < len(self.exploration_rates) else 0,
                    self.timestamps[i] if i < len(self.timestamps) else ''
                ])
        
        logger.info(f"指标已导出到: {filepath}")
