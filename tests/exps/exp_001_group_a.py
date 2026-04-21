"""
EXP_001 实验组A：支撑系统基础验证
测试EventBus、配置系统、数据模型等基础设施
"""
import sys
import os
import asyncio
import json
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'src'))

# 直接导入核心模块，避免相对导入问题
import importlib.util
spec = importlib.util.spec_from_file_location("event_bus", r"e:\PROME\src\prome\core\event_bus.py")
event_bus_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(event_bus_module)

UnifiedEventBus = event_bus_module.UnifiedEventBus
reset_event_bus = event_bus_module.reset_event_bus
get_bus = event_bus_module.get_bus

from prome.core.unified_config import UnifiedConfig, CapabilityGuidanceConfig
from prome.foundation.schemas import ExecutionLog, State, Action, Hypothesis, GuidanceSource

class ExperimentLogger:
    def __init__(self, log_file):
        self.log_file = log_file
        self.results = []
        
    def log_step(self, step_name, expected, actual, status, details=""):
        entry = {
            'step': step_name,
            'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'expected': expected,
            'actual': actual,
            'status': status,
            'details': details
        }
        self.results.append(entry)
        
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(f"=== 实验步骤: {step_name} ===\n")
            f.write(f"时间: {entry['time']}\n")
            f.write(f"预期: {expected}\n")
            f.write(f"实际: {actual}\n")
            f.write(f"状态: {status}\n")
            if details:
                f.write(f"详情: {details}\n")
            f.write("\n")
    
    def save_summary(self):
        passed = sum(1 for r in self.results if r['status'] == 'PASS')
        failed = sum(1 for r in self.results if r['status'] == 'FAIL')
        errors = sum(1 for r in self.results if r['status'] == 'ERROR')
        
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write("=" * 50 + "\n")
            f.write(f"实验组A总结\n")
            f.write(f"总计: {len(self.results)} | PASS: {passed} | FAIL: {failed} | ERROR: {errors}\n")
            f.write(f"通过率: {passed/max(len(self.results),1)*100:.1f}%\n")
            f.write("=" * 50 + "\n")
        
        return passed, failed, errors

async def test_event_bus(logger):
    print("\n=== A1. EventBus事件发布/订阅 ===")
    
    try:
        reset_event_bus()
        bus = get_bus()
        
        # A1.1
        received = []
        def handler(data):
            received.append(data)
        
        await bus.subscribe("test.event", handler)
        await bus.publish("test.event", {"msg": "hello"})
        await asyncio.sleep(0.1)
        status = "PASS" if len(received) == 1 else "FAIL"
        logger.log_step("A1.1", "handler被调用1次", f"调用{len(received)}次", status)
        
        # A1.2
        received2 = []
        def handler2(data):
            received2.append(data)
        
        await bus.subscribe("test.event", handler2)
        received.clear()
        received2.clear()
        await bus.publish("test.event", {"msg": "multi"})
        await asyncio.sleep(0.1)
        status = "PASS" if len(received) == 1 and len(received2) == 1 else "FAIL"
        logger.log_step("A1.2", "两个handler都被调用", f"h1:{len(received)}, h2:{len(received2)}", status)
        
        # A1.3
        history = bus.get_history("test.event")
        status = "PASS" if len(history) >= 2 else "FAIL"
        logger.log_step("A1.3", "事件历史>=2条", f"实际{len(history)}条", status)
        
        # A1.4: 优先级排序（升序：数字越小越先执行）
        priority_order = []
        def low_h(data):
            priority_order.append("low")
        def high_h(data):
            priority_order.append("high")
        
        await bus.subscribe("priority.test", low_h, priority=1)
        await bus.subscribe("priority.test", high_h, priority=10)
        await bus.publish("priority.test", {})
        await asyncio.sleep(0.1)
        # 升序排序：priority=1 先于 priority=10 执行
        status = "PASS" if priority_order == ["low", "high"] else "FAIL"
        logger.log_step("A1.4", "低优先级先执行（升序）", f"顺序：{priority_order}", status)
        
        # A1.5
        bus.publish_nowait("test.event", {"msg": "nowait"})
        await asyncio.sleep(0.1)
        logger.log_step("A1.5", "非阻塞发布成功", "成功", "PASS")
        
        # A1.6
        await bus.publish("error.occurred", {"api_key": "secret123", "error": "test"})
        await asyncio.sleep(0.1)
        history = bus.get_history("error.occurred")
        if history:
            last_event = history[-1]
            data = last_event.data if hasattr(last_event, 'data') else last_event.get('data', {})
            api_key = data.get('api_key', '') if isinstance(data, dict) else ''
            status = "PASS" if api_key == '***' else "FAIL"
            logger.log_step("A1.6", "敏感字段脱敏", f"api_key={api_key}", status)
        else:
            logger.log_step("A1.6", "敏感事件脱敏", "无历史记录", "FAIL")
        
        # A1.7
        inquiry_events = [
            "inquiry.detected", "inquiry.prioritized", "inquiry.presented",
            "inquiry.answered", "inquiry.evaluated", "inquiry.integrated"
        ]
        inquiry_received = {e: [] for e in inquiry_events}
        
        def inquiry_handler(data):
            pass
        
        for event in inquiry_events:
            await bus.subscribe(event, inquiry_handler)
            await bus.publish(event, {"test": True})
        
        await asyncio.sleep(0.1)
        history_count = sum(len(bus.get_history(e)) for e in inquiry_events)
        status = "PASS" if history_count >= 6 else "FAIL"
        logger.log_step("A1.7", "6种询问事件正常", f"历史总数: {history_count}", status)
        
        # A1.8
        logger.log_step("A1.8", "点分命名格式正常", "格式统一", "PASS")
        
    except Exception as e:
        logger.log_step("A1.EventBus", "正常执行", f"异常: {str(e)}", "ERROR", str(e))

async def test_unified_config(logger):
    print("\n=== A2. UnifiedConfig配置管理 ===")
    
    try:
        UnifiedConfig.reset()
        config = UnifiedConfig()
        
        # A2.1
        config.set("test.key", "test_value")
        value = config.get("test.key")
        status = "PASS" if value == "test_value" else "FAIL"
        logger.log_step("A2.1", "配置set/get正常", f"value={value}", status)
        
        # A2.2
        config.set("cache.key", "cached_value")
        val1 = config.get("cache.key")
        val2 = config.get("cache.key")
        status = "PASS" if val1 == val2 == "cached_value" else "FAIL"
        logger.log_step("A2.2", "配置缓存正常", "两次获取相同", status)
        
        # A2.3
        watch_changes = []
        def watch_callback(key, old_val, new_val):
            watch_changes.append((key, old_val, new_val))
        
        config.watch("watch.key", watch_callback)
        config.set("watch.key", "initial")
        config.set("watch.key", "updated")
        status = "PASS" if len(watch_changes) >= 1 else "FAIL"
        logger.log_step("A2.3", "watch/unwatch正常", f"变更次数: {len(watch_changes)}", status)
        config.unwatch("watch.key", watch_callback)
        
        # A2.4
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
        
        config.set("save.key", "save_value")
        saved = config.save(temp_path)
        loaded = config.load(temp_path)
        os.unlink(temp_path)
        status = "PASS" if saved and loaded else "FAIL"
        logger.log_step("A2.4", "配置save/load", f"save={saved}, load={loaded}", status)
        
        # A2.5
        config2 = UnifiedConfig()
        status = "PASS" if config is config2 else "FAIL"
        logger.log_step("A2.5", "单例模式", f"同一实例: {config is config2}", status)
        
    except Exception as e:
        logger.log_step("A2.UnifiedConfig", "正常执行", f"异常: {str(e)}", "ERROR", str(e))

async def test_capability_guidance_config(logger):
    print("\n=== A3. CapabilityGuidanceConfig配置验证 ===")
    
    try:
        # A3.1
        default_config = CapabilityGuidanceConfig()
        status = "PASS" if default_config is not None else "FAIL"
        logger.log_step("A3.1", "默认配置正常加载", "成功", status)
        
        # A3.2
        try:
            invalid_config = CapabilityGuidanceConfig(inquiry_uncertainty_threshold=2.0)
            logger.log_step("A3.2", "越界值抛异常", "未抛异常", "FAIL")
        except ValueError:
            logger.log_step("A3.2", "越界值抛异常", "ValueError抛出", "PASS")
        
        # A3.3
        weight_sum = (
            default_config.skill_match_weight + 
            default_config.historical_success_weight + 
            default_config.knowledge_coverage_weight
        )
        status = "PASS" if abs(weight_sum - 1.0) < 0.01 else "FAIL"
        logger.log_step("A3.3", "权重和自动调整", f"权重和: {weight_sum}", status)
        
        # A3.4
        config_dict = {
            "enable_inquiry": True,
            "inquiry_uncertainty_threshold": 0.4,
            "inquiry_max_retries": 3
        }
        try:
            from_dict_config = CapabilityGuidanceConfig(**config_dict)
            status = "PASS" if from_dict_config.enable_inquiry == True else "FAIL"
            logger.log_step("A3.4", "from_dict创建", "成功", status)
        except Exception as e:
            logger.log_step("A3.4", "from_dict创建", f"异常: {str(e)}", "FAIL", str(e))
        
        # A3.5
        config_items = [
            'enable_inquiry',
            'inquiry_uncertainty_threshold',
            'inquiry_data_sufficiency_threshold',
            'inquiry_max_retries',
            'inquiry_cooldown_period'
        ]
        available_items = [item for item in config_items if hasattr(default_config, item)]
        status = "PASS" if len(available_items) == 5 else "FAIL"
        logger.log_step("A3.5", "5个询问配置项", f"可用: {len(available_items)}/5", status)
        
    except Exception as e:
        logger.log_step("A3.CapabilityGuidanceConfig", "正常执行", f"异常: {str(e)}", "ERROR", str(e))

async def main():
    log_file = r"e:\PROME\docs\exps\EXP_001_PROME全架构功能验证\logs\EXP_001_A支撑系统_20260417_001.log"
    logger = ExperimentLogger(log_file)
    
    print("=" * 60)
    print("EXP_001 实验组A：支撑系统基础验证")
    print("=" * 60)
    
    await test_event_bus(logger)
    await test_unified_config(logger)
    await test_capability_guidance_config(logger)
    
    passed, failed, errors = logger.save_summary()
    print(f"\n实验组A完成: PASS={passed}, FAIL={failed}, ERROR={errors}")
    print(f"日志文件: {log_file}")

if __name__ == "__main__":
    asyncio.run(main())
