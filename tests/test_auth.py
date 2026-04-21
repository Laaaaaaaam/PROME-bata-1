import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import aiohttp

from prome_claw.auth import (
    AuthMethod,
    AuthError,
    AuthContext,
    AuthConfig,
    IAuthAdapter,
    APIKeyAdapter,
    OAuth2Adapter,
    JWTAdapter,
)
from prome_claw.monitor import MetricsImpl, MetricsConfig, MetricsBackend


class TestAuthConfig:
    def test_default_config(self):
        config = AuthConfig()
        assert config.method == AuthMethod.API_KEY
        assert config.api_key is None
        assert config.api_key_header == "X-API-Key"
    
    def test_api_key_config_from_yaml(self):
        yaml_config = {
            "method": "api_key",
            "api_key": "test-key-123",
            "api_key_header": "X-Custom-Key",
        }
        config = AuthConfig.from_yaml(yaml_config)
        assert config.method == AuthMethod.API_KEY
        assert config.api_key == "test-key-123"
        assert config.api_key_header == "X-Custom-Key"
    
    def test_oauth2_config_from_yaml(self):
        yaml_config = {
            "method": "oauth2",
            "oauth2": {
                "client_id": "test-client",
                "client_secret": "test-secret",
                "token_url": "https://oauth.example.com/token",
                "scope": "read write",
                "refresh_before_seconds": 600,
            },
        }
        config = AuthConfig.from_yaml(yaml_config)
        assert config.method == AuthMethod.OAUTH2
        assert config.oauth2_client_id == "test-client"
        assert config.oauth2_client_secret == "test-secret"
        assert config.oauth2_token_url == "https://oauth.example.com/token"
        assert config.oauth2_scope == "read write"
        assert config.oauth2_refresh_before_seconds == 600
    
    def test_jwt_config_from_yaml(self):
        yaml_config = {
            "method": "jwt",
            "jwt": {
                "secret": "my-secret-key",
                "algorithm": "HS512",
                "expiry_seconds": 7200,
                "issuer": "prome-claw",
                "audience": "prome-api",
            },
        }
        config = AuthConfig.from_yaml(yaml_config)
        assert config.method == AuthMethod.JWT
        assert config.jwt_secret == "my-secret-key"
        assert config.jwt_algorithm == "HS512"
        assert config.jwt_expiry_seconds == 7200
        assert config.jwt_issuer == "prome-claw"
        assert config.jwt_audience == "prome-api"


class TestAuthContext:
    def test_is_expired_not_expired(self):
        context = AuthContext(
            user_id="test-user",
            expires_at=datetime.utcnow() + timedelta(hours=1),
        )
        assert not context.is_expired()
    
    def test_is_expired_already_expired(self):
        context = AuthContext(
            user_id="test-user",
            expires_at=datetime.utcnow() - timedelta(hours=1),
        )
        assert context.is_expired()
    
    def test_is_expired_no_expiry(self):
        context = AuthContext(user_id="test-user")
        assert not context.is_expired()
    
    def test_should_refresh_within_threshold(self):
        context = AuthContext(
            user_id="test-user",
            expires_at=datetime.utcnow() + timedelta(minutes=2),
        )
        assert context.should_refresh(refresh_before_seconds=300)
    
    def test_should_refresh_not_within_threshold(self):
        context = AuthContext(
            user_id="test-user",
            expires_at=datetime.utcnow() + timedelta(hours=1),
        )
        assert not context.should_refresh(refresh_before_seconds=300)
    
    def test_to_dict(self):
        expires_at = datetime.utcnow() + timedelta(hours=1)
        context = AuthContext(
            user_id="test-user",
            access_token="test-token",
            refresh_token="test-refresh",
            expires_at=expires_at,
            scopes=["read", "write"],
            metadata={"key": "value"},
        )
        result = context.to_dict()
        assert result["user_id"] == "test-user"
        assert result["access_token"] == "test-token"
        assert result["refresh_token"] == "test-refresh"
        assert result["expires_at"] is not None
        assert result["scopes"] == ["read", "write"]
        assert result["metadata"] == {"key": "value"}


class TestAPIKeyAdapter:
    @pytest.fixture
    def config(self):
        return AuthConfig(
            method=AuthMethod.API_KEY,
            api_key="test-api-key-123",
        )
    
    @pytest.fixture
    def metrics(self):
        impl = MetricsImpl()
        impl._backend = Mock()
        return impl
    
    @pytest.mark.asyncio
    async def test_authenticate_success(self, config, metrics):
        adapter = APIKeyAdapter(config, metrics)
        context = await adapter.authenticate({"api_key": "test-api-key-123"})
        assert context.user_id == "default"
        assert context.access_token == "test-api-key-123"
        assert "read" in context.scopes
        assert "write" in context.scopes
    
    @pytest.mark.asyncio
    async def test_authenticate_missing_key(self, config):
        adapter = APIKeyAdapter(config)
        with pytest.raises(AuthError) as exc_info:
            await adapter.authenticate({})
        assert exc_info.value.error_type == "missing_credentials"
    
    @pytest.mark.asyncio
    async def test_authenticate_invalid_key(self, config):
        adapter = APIKeyAdapter(config)
        with pytest.raises(AuthError) as exc_info:
            await adapter.authenticate({"api_key": "invalid-key"})
        assert exc_info.value.error_type == "invalid_credentials"
    
    @pytest.mark.asyncio
    async def test_authorize_success(self, config):
        adapter = APIKeyAdapter(config)
        context = await adapter.authenticate({"api_key": "test-api-key-123"})
        result = await adapter.authorize(context, "/api/read/resource")
        assert result is True
    
    @pytest.mark.asyncio
    async def test_authorize_insufficient_scope(self, config):
        adapter = APIKeyAdapter(config)
        adapter.register_key("admin-key", "admin-user", ["read"])
        context = await adapter.authenticate({"api_key": "admin-key"})
        result = await adapter.authorize(context, "/api/write/resource")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_authorize_missing_token(self, config):
        adapter = APIKeyAdapter(config)
        context = AuthContext(user_id="test-user")
        result = await adapter.authorize(context, "/api/read/resource")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_refresh_token(self, config):
        adapter = APIKeyAdapter(config)
        context = await adapter.authenticate({"api_key": "test-api-key-123"})
        refreshed = await adapter.refresh_token(context)
        assert refreshed.access_token == context.access_token
    
    @pytest.mark.asyncio
    async def test_validate_token_success(self, config):
        adapter = APIKeyAdapter(config)
        context = await adapter.validate_token("test-api-key-123")
        assert context.user_id == "default"
        assert context.access_token == "test-api-key-123"
    
    @pytest.mark.asyncio
    async def test_validate_token_invalid(self, config):
        adapter = APIKeyAdapter(config)
        with pytest.raises(AuthError) as exc_info:
            await adapter.validate_token("invalid-key")
        assert exc_info.value.error_type == "invalid_token"
    
    @pytest.mark.asyncio
    async def test_register_and_unregister_key(self, config):
        adapter = APIKeyAdapter(config)
        adapter.register_key("new-key", "new-user", ["admin"])
        context = await adapter.authenticate({"api_key": "new-key"})
        assert context.user_id == "new-user"
        assert "admin" in context.scopes
        
        adapter.unregister_key("new-key")
        with pytest.raises(AuthError):
            await adapter.authenticate({"api_key": "new-key"})


class TestOAuth2Adapter:
    @pytest.fixture
    def config(self):
        return AuthConfig(
            method=AuthMethod.OAUTH2,
            oauth2_client_id="test-client-id",
            oauth2_client_secret="test-client-secret",
            oauth2_token_url="https://oauth.example.com/token",
            oauth2_scope="read write",
            oauth2_refresh_before_seconds=300,
        )
    
    @pytest.fixture
    def mock_token_response(self):
        return {
            "access_token": "test-access-token",
            "refresh_token": "test-refresh-token",
            "expires_in": 3600,
            "token_type": "Bearer",
            "scope": "read write",
        }
    
    @pytest.mark.asyncio
    async def test_client_credentials_flow(self, config, mock_token_response):
        adapter = OAuth2Adapter(config)
        
        with patch.object(adapter, '_request_token', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_token_response
            
            context = await adapter.authenticate({"grant_type": "client_credentials"})
            
            assert context.user_id == "test-client-id"
            assert context.access_token == "test-access-token"
            assert context.refresh_token == "test-refresh-token"
            assert not context.is_expired()
            assert "read" in context.scopes
            assert "write" in context.scopes
    
    @pytest.mark.asyncio
    async def test_authorization_code_flow(self, config, mock_token_response):
        adapter = OAuth2Adapter(config)
        
        mock_token_response["user_id"] = "user-123"
        
        with patch.object(adapter, '_request_token', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_token_response
            
            context = await adapter.authenticate({
                "grant_type": "authorization_code",
                "code": "auth-code-123",
                "redirect_uri": "https://app.example.com/callback",
            })
            
            assert context.user_id == "user-123"
            assert context.access_token == "test-access-token"
    
    @pytest.mark.asyncio
    async def test_refresh_token_flow(self, config, mock_token_response):
        adapter = OAuth2Adapter(config)
        
        mock_token_response["access_token"] = "new-access-token"
        mock_token_response["refresh_token"] = "new-refresh-token"
        
        with patch.object(adapter, '_request_token', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_token_response
            
            old_context = AuthContext(
                user_id="user-123",
                refresh_token="old-refresh-token",
            )
            
            new_context = await adapter.refresh_token(old_context)
            
            assert new_context.access_token == "new-access-token"
            assert new_context.refresh_token == "new-refresh-token"
    
    @pytest.mark.asyncio
    async def test_authorize_success(self, config, mock_token_response):
        adapter = OAuth2Adapter(config)
        
        with patch.object(adapter, '_request_token', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_token_response
            
            context = await adapter.authenticate({"grant_type": "client_credentials"})
            result = await adapter.authorize(context, "/api/resource")
            assert result is True
    
    @pytest.mark.asyncio
    async def test_authorize_expired_token(self, config):
        adapter = OAuth2Adapter(config)
        
        context = AuthContext(
            user_id="test-user",
            access_token="test-token",
            expires_at=datetime.utcnow() - timedelta(hours=1),
        )
        
        result = await adapter.authorize(context, "/api/resource")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_validate_token_cached(self, config, mock_token_response):
        adapter = OAuth2Adapter(config)
        
        with patch.object(adapter, '_request_token', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_token_response
            
            context = await adapter.authenticate({"grant_type": "client_credentials"})
            
            validated = await adapter.validate_token(context.access_token)
            assert validated.access_token == context.access_token
    
    @pytest.mark.asyncio
    async def test_auto_refresh_if_needed(self, config, mock_token_response):
        adapter = OAuth2Adapter(config)
        
        mock_token_response["access_token"] = "new-access-token"
        
        with patch.object(adapter, '_request_token', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_token_response
            
            context = AuthContext(
                user_id="test-user",
                access_token="old-token",
                refresh_token="refresh-token",
                expires_at=datetime.utcnow() + timedelta(minutes=2),
            )
            
            refreshed = await adapter.auto_refresh_if_needed(context)
            assert refreshed.access_token == "new-access-token"


class TestJWTAdapter:
    @pytest.fixture
    def config(self):
        return AuthConfig(
            method=AuthMethod.JWT,
            jwt_secret="my-secret-key-for-testing",
            jwt_algorithm="HS256",
            jwt_expiry_seconds=3600,
            jwt_issuer="prome-claw",
            jwt_audience="prome-api",
        )
    
    @pytest.mark.asyncio
    async def test_authenticate_success(self, config):
        adapter = JWTAdapter(config)
        
        context = await adapter.authenticate({
            "user_id": "user-123",
            "scopes": ["read", "write"],
        })
        
        assert context.user_id == "user-123"
        assert context.access_token is not None
        assert not context.is_expired()
        assert "read" in context.scopes
        assert "write" in context.scopes
    
    @pytest.mark.asyncio
    async def test_authenticate_missing_user_id(self, config):
        adapter = JWTAdapter(config)
        
        with pytest.raises(AuthError) as exc_info:
            await adapter.authenticate({})
        assert exc_info.value.error_type == "missing_user_id"
    
    @pytest.mark.asyncio
    async def test_validate_token_success(self, config):
        adapter = JWTAdapter(config)
        
        auth_context = await adapter.authenticate({
            "user_id": "user-123",
            "scopes": ["read"],
        })
        
        validated = await adapter.validate_token(auth_context.access_token)
        
        assert validated.user_id == "user-123"
        assert "read" in validated.scopes
    
    @pytest.mark.asyncio
    async def test_validate_token_expired(self, config):
        adapter = JWTAdapter(config)
        
        expired_config = AuthConfig(
            method=AuthMethod.JWT,
            jwt_secret="my-secret-key-for-testing",
            jwt_algorithm="HS256",
            jwt_expiry_seconds=-1,
        )
        
        expired_adapter = JWTAdapter(expired_config)
        
        context = await expired_adapter.authenticate({"user_id": "user-123"})
        
        with pytest.raises(AuthError) as exc_info:
            await adapter.validate_token(context.access_token)
        assert exc_info.value.error_type == "token_expired"
    
    @pytest.mark.asyncio
    async def test_validate_token_invalid_signature(self, config):
        adapter = JWTAdapter(config)
        
        wrong_secret_config = AuthConfig(
            method=AuthMethod.JWT,
            jwt_secret="wrong-secret-key",
            jwt_algorithm="HS256",
        )
        
        wrong_adapter = JWTAdapter(wrong_secret_config)
        wrong_context = await wrong_adapter.authenticate({"user_id": "user-123"})
        
        with pytest.raises(AuthError) as exc_info:
            await adapter.validate_token(wrong_context.access_token)
        assert exc_info.value.error_type == "invalid_signature"
    
    @pytest.mark.asyncio
    async def test_authorize_success(self, config):
        adapter = JWTAdapter(config)
        
        context = await adapter.authenticate({
            "user_id": "user-123",
            "scopes": ["read", "write"],
        })
        
        result = await adapter.authorize(context, "/api/read/resource")
        assert result is True
    
    @pytest.mark.asyncio
    async def test_authorize_insufficient_scope(self, config):
        adapter = JWTAdapter(config)
        
        context = await adapter.authenticate({
            "user_id": "user-123",
            "scopes": ["read"],
        })
        
        result = await adapter.authorize(context, "/api/write/resource")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_refresh_token(self, config):
        adapter = JWTAdapter(config)
        
        context = await adapter.authenticate({
            "user_id": "user-123",
            "scopes": ["read"],
        })
        
        refreshed = await adapter.refresh_token(context)
        
        assert refreshed.user_id == "user-123"
        assert refreshed.access_token != context.access_token
        assert "read" in refreshed.scopes
    
    @pytest.mark.asyncio
    async def test_token_with_additional_claims(self, config):
        adapter = JWTAdapter(config)
        
        context = await adapter.authenticate({
            "user_id": "user-123",
            "scopes": ["read"],
            "claims": {
                "role": "admin",
                "department": "engineering",
            },
        })
        
        validated = await adapter.validate_token(context.access_token)
        
        assert validated.metadata.get("role") == "admin"
        assert validated.metadata.get("department") == "engineering"
    
    @pytest.mark.asyncio
    async def test_validate_token_with_issuer_check(self, config):
        adapter = JWTAdapter(config)
        
        context = await adapter.authenticate({"user_id": "user-123"})
        
        validated = await adapter.validate_token(context.access_token)
        assert validated.metadata.get("issuer") == "prome-claw"
    
    @pytest.mark.asyncio
    async def test_validate_token_wrong_issuer(self, config):
        adapter = JWTAdapter(config)
        
        wrong_issuer_config = AuthConfig(
            method=AuthMethod.JWT,
            jwt_secret="my-secret-key-for-testing",
            jwt_algorithm="HS256",
            jwt_issuer="wrong-issuer",
        )
        
        wrong_adapter = JWTAdapter(wrong_issuer_config)
        wrong_context = await wrong_adapter.authenticate({"user_id": "user-123"})
        
        with pytest.raises(AuthError) as exc_info:
            await adapter.validate_token(wrong_context.access_token)
        assert exc_info.value.error_type == "invalid_issuer"


class TestAuthAdapterIntegration:
    @pytest.fixture
    def metrics(self):
        impl = MetricsImpl()
        impl._backend = Mock()
        return impl
    
    @pytest.mark.asyncio
    async def test_api_key_with_metrics(self, metrics):
        config = AuthConfig(
            method=AuthMethod.API_KEY,
            api_key="test-key",
        )
        adapter = APIKeyAdapter(config, metrics)
        
        context = await adapter.authenticate({"api_key": "test-key"})
        assert context is not None
    
    @pytest.mark.asyncio
    async def test_oauth2_with_metrics(self, metrics):
        config = AuthConfig(
            method=AuthMethod.OAUTH2,
            oauth2_client_id="test-client",
            oauth2_client_secret="test-secret",
            oauth2_token_url="https://oauth.example.com/token",
        )
        adapter = OAuth2Adapter(config, metrics)
        
        mock_response = {
            "access_token": "test-token",
            "expires_in": 3600,
        }
        
        with patch.object(adapter, '_request_token', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            context = await adapter.authenticate({"grant_type": "client_credentials"})
            assert context is not None
    
    @pytest.mark.asyncio
    async def test_jwt_with_metrics(self, metrics):
        config = AuthConfig(
            method=AuthMethod.JWT,
            jwt_secret="test-secret",
        )
        adapter = JWTAdapter(config, metrics)
        
        context = await adapter.authenticate({"user_id": "test-user"})
        assert context is not None


class TestAuthError:
    def test_auth_error_creation(self):
        error = AuthError(
            message="Test error",
            error_type="test_error",
            severity="high",
        )
        assert error.message == "Test error"
        assert error.error_type == "test_error"
        assert error.severity == "high"
        assert str(error) == "Test error"
