import pytest
import asyncio
from prome.core.event_bus import UnifiedEventBus, EventType, reset_event_bus


@pytest.fixture(autouse=True)
def reset_bus():
    """每个测试前后重置EventBus"""
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_inquiry_detected_event():
    """测试INQUIRY_DETECTED事件发布/订阅"""
    bus = UnifiedEventBus()
    received_events = []

    async def handler(data):
        received_events.append(data)

    await bus.subscribe(EventType.INQUIRY_DETECTED.value, handler)
    await bus.publish(
        EventType.INQUIRY_DETECTED.value,
        {
            "task_id": "test_001",
            "doubt_type": "AMBIGUOUS_STATE",
            "confidence": 0.45,
            "uncertainty": 0.55,
            "data_sufficiency": 0.3,
            "is_near_boundary": True,
        },
        source="test",
    )

    assert len(received_events) == 1
    assert received_events[0]["doubt_type"] == "AMBIGUOUS_STATE"
    assert received_events[0]["task_id"] == "test_001"


@pytest.mark.asyncio
async def test_inquiry_prioritized_event():
    """测试INQUIRY_PRIORITIZED事件"""
    bus = UnifiedEventBus()
    received_events = []

    async def handler(data):
        received_events.append(data)

    await bus.subscribe(EventType.INQUIRY_PRIORITIZED.value, handler)
    await bus.publish(
        EventType.INQUIRY_PRIORITIZED.value,
        {
            "inquiry_id": "inq_001",
            "task_id": "task_001",
            "priority": 0.85,
            "doubt_type": "AMBIGUOUS_STATE",
            "inquiry_title": "测试询问",
            "inquiry_description": "测试描述",
            "options": ["选项A", "选项B"],
            "recommended_option": "选项A",
        },
        source="test",
    )

    assert len(received_events) == 1
    assert received_events[0]["priority"] == 0.85


@pytest.mark.asyncio
async def test_inquiry_answered_event():
    """测试INQUIRY_ANSWERED事件"""
    bus = UnifiedEventBus()
    received_events = []

    async def handler(data):
        received_events.append(data)

    await bus.subscribe(EventType.INQUIRY_ANSWERED.value, handler)
    await bus.publish(
        EventType.INQUIRY_ANSWERED.value,
        {
            "inquiry_id": "inq_001",
            "task_id": "task_001",
            "user_answer": "选择选项A",
            "selected_option": "选项A",
            "response_time_seconds": 15.5,
            "user_confidence": 0.9,
        },
        source="test",
    )

    assert len(received_events) == 1
    assert received_events[0]["selected_option"] == "选项A"


@pytest.mark.asyncio
async def test_inquiry_evaluated_event():
    """测试INQUIRY_EVALUATED事件"""
    bus = UnifiedEventBus()
    received_events = []

    async def handler(data):
        received_events.append(data)

    await bus.subscribe(EventType.INQUIRY_EVALUATED.value, handler)
    await bus.publish(
        EventType.INQUIRY_EVALUATED.value,
        {
            "inquiry_id": "inq_001",
            "task_id": "task_001",
            "guidance_source": "USER_DIRECT",
            "guidance_confidence": 0.8,
            "evaluation_score": 0.9,
        },
        source="test",
    )

    assert len(received_events) == 1
    assert received_events[0]["guidance_source"] == "USER_DIRECT"


@pytest.mark.asyncio
async def test_inquiry_integrated_event():
    """测试INQUIRY_INTEGRATED事件"""
    bus = UnifiedEventBus()
    received_events = []

    async def handler(data):
        received_events.append(data)

    await bus.subscribe(EventType.INQUIRY_INTEGRATED.value, handler)
    await bus.publish(
        EventType.INQUIRY_INTEGRATED.value,
        {
            "inquiry_id": "inq_001",
            "task_id": "task_001",
            "integration_result": "accepted",
            "knowledge_updated": True,
            "trust_model_updated": True,
        },
        source="test",
    )

    assert len(received_events) == 1
    assert received_events[0]["integration_result"] == "accepted"


@pytest.mark.asyncio
async def test_sensitive_event_sanitization():
    """测试敏感事件脱敏 - INQUIRY_ANSWERED"""
    bus = UnifiedEventBus()

    await bus.publish(
        EventType.INQUIRY_ANSWERED.value,
        {
            "inquiry_id": "test_001",
            "user_answer": "use api_key: sk-12345",
            "api_key": "secret_key",
            "password": "admin123",
        },
        source="test",
    )

    history = bus.get_history(EventType.INQUIRY_ANSWERED.value)
    assert len(history) == 1
    data = history[0].data
    assert data["api_key"] == "***"
    assert data["password"] == "admin123"


@pytest.mark.asyncio
async def test_multiple_subscribers():
    """测试多个订阅者接收同一事件"""
    bus = UnifiedEventBus()
    received_1 = []
    received_2 = []

    async def handler1(data):
        received_1.append(data)

    async def handler2(data):
        received_2.append(data)

    await bus.subscribe(EventType.INQUIRY_DETECTED.value, handler1)
    await bus.subscribe(EventType.INQUIRY_DETECTED.value, handler2)

    await bus.publish(
        EventType.INQUIRY_DETECTED.value,
        {"task_id": "test_001", "doubt_type": "ACTION_SELECTION", "confidence": 0.5, "uncertainty": 0.5, "data_sufficiency": 0.5, "is_near_boundary": False},
        source="test",
    )

    assert len(received_1) == 1
    assert len(received_2) == 1


@pytest.mark.asyncio
async def test_event_history():
    """测试事件历史记录"""
    bus = UnifiedEventBus()

    await bus.publish(
        EventType.INQUIRY_DETECTED.value,
        {"task_id": "test_001", "doubt_type": "ACTION_SELECTION", "confidence": 0.5, "uncertainty": 0.5, "data_sufficiency": 0.5, "is_near_boundary": False},
        source="test",
    )
    await bus.publish(
        EventType.INQUIRY_ANSWERED.value,
        {"inquiry_id": "inq_001", "user_answer": "test"},
        source="test",
    )

    all_history = bus.get_history()
    assert len(all_history) == 2

    inquiry_history = bus.get_history(EventType.INQUIRY_DETECTED.value)
    assert len(inquiry_history) == 1


@pytest.mark.asyncio
async def test_event_dot_notation():
    """测试事件使用点分命名格式"""
    assert "." in EventType.INQUIRY_DETECTED.value
    assert "." in EventType.INQUIRY_PRIORITIZED.value
    assert "." in EventType.INQUIRY_PRESENTED.value
    assert "." in EventType.INQUIRY_ANSWERED.value
    assert "." in EventType.INQUIRY_EVALUATED.value
    assert "." in EventType.INQUIRY_INTEGRATED.value

    assert EventType.INQUIRY_DETECTED.value == "inquiry.detected"
    assert EventType.INQUIRY_ANSWERED.value == "inquiry.answered"
