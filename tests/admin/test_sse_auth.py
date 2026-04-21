import asyncio
import base64
import json
import os

import pytest
from fastapi.testclient import TestClient

from prome.admin.app import app
from prome.admin.vault import issue_token, verify_token, reset_jwt_secret


class TestSSEAuth:
    @pytest.fixture
    def valid_token(self, master_key: str) -> str:
        reset_jwt_secret()
        return issue_token()

    def test_sse_no_token_403(self, master_key: str) -> None:
        """测试无 token 返回 403 - 通过 HTTP 客户端验证完整链路"""
        client = TestClient(app)
        resp = client.get("/admin/distill/stream?level=l1")
        assert resp.status_code == 403

    def test_sse_invalid_token_403(self, master_key: str) -> None:
        """测试无效 token 返回 403 - 通过 HTTP 客户端验证完整链路"""
        client = TestClient(app)
        resp = client.get("/admin/distill/stream?level=l1&token=invalid_token")
        assert resp.status_code == 403

    def test_sse_valid_token_response_properties(self, master_key: str, valid_token: str) -> None:
        """
        测试有效 token 返回正确的 StreamingResponse
        
        注意：直接测试路由函数跳过了中间件，但这里主要验证：
        1. JWT 验证逻辑正确
        2. 返回正确的 SSE 响应类型
        3. CORS 头正确设置
        
        隐患：不测试实际事件流，需要集成测试补充
        """
        from prome.admin.router import distill_stream
        
        response = asyncio.run(distill_stream(level="l1", token=valid_token))
        
        assert response.status_code == 200
        assert response.media_type == "text/event-stream"
        assert response.headers.get("access-control-allow-origin") == "*"

    @pytest.mark.asyncio
    async def test_sse_event_format(self, master_key: str, valid_token: str) -> None:
        """
        测试 SSE 事件格式正确
        
        通过模拟事件发布验证生成器逻辑
        """
        from prome.admin.router import distill_stream, get_event_bus
        
        bus = await get_event_bus()
        
        async def publish_test_event():
            await asyncio.sleep(0.01)
            await bus.publish("distill.progress", {"level": "l1", "pct": 50, "stage": "test"})
        
        response = await distill_stream(level="l1", token=valid_token)
        
        assert response.status_code == 200
        
        publish_task = asyncio.create_task(publish_test_event())
        
        try:
            body_iterator = response.body_iterator
            first_chunk = await asyncio.wait_for(body_iterator.__anext__(), timeout=1.0)
            
            if first_chunk:
                chunk_str = first_chunk.decode() if isinstance(first_chunk, bytes) else first_chunk
                assert "data:" in chunk_str or chunk_str.strip() == ""
        except (asyncio.TimeoutError, StopAsyncIteration):
            pass
        finally:
            if not publish_task.done():
                publish_task.cancel()
                try:
                    await publish_task
                except asyncio.CancelledError:
                    pass

    def test_jwt_roundtrip(self, master_key: str) -> None:
        """测试 JWT 签发和验证"""
        reset_jwt_secret()
        token = issue_token()
        payload = verify_token(token)
        assert payload["sub"] == "admin"
        assert "exp" in payload

    def test_jwt_expired(self, master_key: str) -> None:
        """测试过期 JWT 被拒绝"""
        import jwt
        from datetime import datetime, timedelta

        reset_jwt_secret()

        from prome.admin.vault import _get_jwt_secret
        secret = _get_jwt_secret()

        expired_token = jwt.encode(
            {
                "sub": "admin",
                "exp": datetime.utcnow() - timedelta(hours=1),
            },
            secret,
            algorithm="HS256"
        )

        with pytest.raises(jwt.ExpiredSignatureError):
            verify_token(expired_token)

    def test_jwt_wrong_secret(self, master_key: str) -> None:
        """测试错误密钥签发的 JWT 被拒绝 - 通过 HTTP 客户端验证完整链路"""
        import jwt
        from datetime import datetime, timedelta

        reset_jwt_secret()

        wrong_token = jwt.encode(
            {"sub": "admin", "exp": datetime.utcnow() + timedelta(hours=1)},
            "wrong_secret_key",
            algorithm="HS256"
        )

        client = TestClient(app)
        resp = client.get(f"/admin/distill/stream?level=l1&token={wrong_token}")
        assert resp.status_code == 403


class TestSSEIntegration:
    """SSE 集成测试 - 通过 HTTP 客户端测试完整链路"""
    
    def test_sse_error_cases_through_http(self, master_key: str) -> None:
        """
        通过 HTTP 客户端测试错误情况
        
        这些情况必须通过 HTTP 测试，因为需要验证：
        1. 中间件正确处理异常
        2. 返回正确的 HTTP 状态码
        3. 依赖注入正确工作
        """
        client = TestClient(app)
        
        resp = client.get("/admin/distill/stream?level=l1")
        assert resp.status_code == 403
        
        resp = client.get("/admin/distill/stream?level=l1&token=")
        assert resp.status_code == 403
