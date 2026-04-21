import base64
import os
from datetime import datetime, timedelta
from typing import Optional

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.fernet import Fernet

_MASTER_KEY_ENV = "PROME_MASTER_KEY"
_JWT_SECRET_ENV = "PROME_JWT_SECRET"
_KEY: Optional[bytes] = None
_FERNET: Optional[Fernet] = None
_JWT_SECRET: Optional[str] = None


def _get_master_key() -> bytes:
    master_b64 = os.environ.get(_MASTER_KEY_ENV)
    if not master_b64:
        raise ValueError(f"{_MASTER_KEY_ENV} environment variable not set")
    master = base64.b64decode(master_b64)
    if len(master) != 32:
        raise ValueError("MASTER_KEY must be 32 bytes")
    return master


def _init_key() -> bytes:
    global _KEY
    if _KEY is None:
        master = _get_master_key()
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"prome-v1",
            info=b"admin",
            backend=default_backend(),
        )
        _KEY = hkdf.derive(master)
    return _KEY


def _get_fernet() -> Fernet:
    global _FERNET
    if _FERNET is None:
        key = _init_key()
        fernet_key = base64.urlsafe_b64encode(key)
        _FERNET = Fernet(fernet_key)
    return _FERNET


def enc(plaintext: str) -> str:
    fernet = _get_fernet()
    return fernet.encrypt(plaintext.encode()).decode()


def dec(ciphertext: str) -> str:
    fernet = _get_fernet()
    return fernet.decrypt(ciphertext.encode()).decode()


def mask(key: str) -> str:
    if len(key) > 8:
        return key[:4] + "*" * (len(key) - 8) + key[-4:]
    return "****"


def _get_jwt_secret() -> str:
    global _JWT_SECRET
    if _JWT_SECRET is None:
        _JWT_SECRET = os.environ.get(_JWT_SECRET_ENV, "")
        if not _JWT_SECRET:
            master = _get_master_key()
            _JWT_SECRET = base64.b64encode(master).decode()
    return _JWT_SECRET


def issue_token(expiry_hours: int = 1) -> str:
    """
    Issue a JWT token for SSE authentication.
    
    Args:
        expiry_hours: Token expiry time in hours
        
    Returns:
        JWT token string
    """
    import jwt
    
    secret = _get_jwt_secret()
    payload = {
        "sub": "admin",
        "exp": datetime.utcnow() + timedelta(hours=expiry_hours),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def verify_token(token: str) -> dict:
    """
    Verify a JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded payload
        
    Raises:
        jwt.InvalidTokenError: If token is invalid
    """
    import jwt
    
    secret = _get_jwt_secret()
    return jwt.decode(token, secret, algorithms=["HS256"])


def reset_jwt_secret() -> None:
    global _JWT_SECRET
    _JWT_SECRET = None
