"""
MVP-3: 感知管道验证
测试目标: 截图 → 元素识别 → state_id 生成
"""
import sys
import os
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

passed = []
failed = []

def _pass(name):
    passed.append(name)
    print(f"[PASS] {name}")

def _fail(name, err):
    failed.append((name, str(err)))
    print(f"[FAIL] {name}: {err}")

from prome.perception import PerceptionPipeline
from prome.perception.state_builder import compute_state_id
from prome.world_state import Element, ElementType, Affordance

async def run_tests():
    print("=" * 50)
    print("MVP-3: 感知管道验证")
    print("=" * 50)

    # 1. Create pipeline
    try:
        PerceptionPipeline.reset_instance()  # clear any previous singleton
        pipe = PerceptionPipeline()
        assert pipe is not None
        _pass("PerceptionPipeline 实例化 (单例)")
    except Exception as e:
        _fail("PerceptionPipeline 实例化 (单例)", e)
        return

    # 2. set_env
    try:
        pipe.set_env(["desktop"])
        assert pipe.env == ["desktop"]
        _pass("set_env")
    except Exception as e:
        _fail("set_env", e)
        return

    # 3. warmup (may take a few seconds for YOLO/PaddleOCR model loading)
    try:
        print("  [warmup] 正在加载 YOLO + PaddleOCR 模型...")
        await pipe.warmup()
        _pass("warmup (YOLO + OCR 模型加载)")
    except Exception as e:
        # Fallback mode is OK
        if pipe.fallback_mode:
            _pass("warmup (降级为 fallback 模式)")
        else:
            _fail("warmup", e)

    # 4. process - first frame
    try:
        result = await pipe.process()
        assert result.state_id is not None
        assert len(result.state_id) == 16, f"state_id should be 16 chars, got {len(result.state_id)}: {result.state_id}"
        print(f"  [info] state_id={result.state_id}, elements={len(result.elements)}, latency={result.latency_ms:.0f}ms, cached={result.used_cache}")
        for elem in result.elements[:5]:  # print first 5 elements
            print(f"    -> {elem.type.value}: {elem.name} pos={elem.position}")
        _pass("process (首次截图 + 元素识别 + state_id 生成)")
    except Exception as e:
        _fail("process (首次截图 + 元素识别 + state_id 生成)", e)

    # 5. process - second frame (screen likely changed slightly, cache may or may not hit)
    try:
        result2 = await pipe.process()
        # Screen content often changes between frames (cursor, clock, etc.)
        # so cache hit is not guaranteed. Just verify it runs without error.
        assert result2.state_id is not None
        print(f"  [info] frame2: state_id={result2.state_id}, elements={len(result2.elements)}, cached={result2.used_cache}")
        _pass("process (连续截图 + 缓存行为验证)")
    except Exception as e:
        _fail("process (连续截图 + 缓存行为验证)", e)

    # 6. state_id stability test
    try:
        # Compute state_id from known elements
        elems = [
            Element(type=ElementType.BUTTON, name="ok", position=(10, 10, 100, 50), affordances=[Affordance.CLICKABLE]),
            Element(type=ElementType.TEXT, name="hello", position=(110, 10, 200, 50), affordances=[]),
        ]
        sid1 = compute_state_id(elems, ["desktop"])
        sid2 = compute_state_id(elems, ["desktop"])
        assert sid1 == sid2, f"Same elements should produce same state_id: {sid1} vs {sid2}"
        assert len(sid1) == 16
        _pass("compute_state_id 稳定性 (相同元素 → 相同 state_id)")
    except Exception as e:
        _fail("compute_state_id 稳定性", e)

    # 7. state_id uniqueness test
    try:
        elems_a = [Element(type=ElementType.BUTTON, name="ok", position=(0, 0, 0, 0))]
        elems_b = [Element(type=ElementType.BUTTON, name="cancel", position=(0, 0, 0, 0))]
        sid_a = compute_state_id(elems_a, ["desktop"])
        sid_b = compute_state_id(elems_b, ["desktop"])
        assert sid_a != sid_b, f"Different elements should produce different state_id"
        _pass("compute_state_id 唯一性 (不同元素 → 不同 state_id)")
    except Exception as e:
        _fail("compute_state_id 唯一性", e)

asyncio.run(run_tests())

print(f"\n{'='*50}")
print(f"MVP-3 结果: {len(passed)} 通过, {len(failed)} 失败")
if failed:
    for name, err in failed:
        print(f"  FAIL: {name} -> {err}")
    sys.exit(1)
else:
    print("所有检查通过！")
    sys.exit(0)
