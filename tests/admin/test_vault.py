import base64
import os

import pytest

from prome.admin import vault


class TestVaultRoundtrip:
    def test_enc_dec_roundtrip(self, master_key: str) -> None:
        plaintext = "sk-test-api-key-12345"
        ciphertext = vault.enc(plaintext)
        assert ciphertext != plaintext
        decrypted = vault.dec(ciphertext)
        assert decrypted == plaintext

    def test_enc_produces_different_ciphertext(self, master_key: str) -> None:
        vault._KEY = None
        vault._FERNET = None
        plaintext = "same-plaintext"
        c1 = vault.enc(plaintext)
        vault._KEY = None
        vault._FERNET = None
        c2 = vault.enc(plaintext)
        assert c1 != c2


class TestNoMasterRaises:
    def test_no_master_key_raises(self) -> None:
        old = os.environ.pop("PROME_MASTER_KEY", None)
        vault._KEY = None
        vault._FERNET = None
        try:
            with pytest.raises(ValueError, match="PROME_MASTER_KEY"):
                vault.enc("test")
        finally:
            if old:
                os.environ["PROME_MASTER_KEY"] = old

    def test_wrong_length_master_key_raises(self) -> None:
        old = os.environ.pop("PROME_MASTER_KEY", None)
        os.environ["PROME_MASTER_KEY"] = base64.b64encode(b"short").decode()
        vault._KEY = None
        vault._FERNET = None
        try:
            with pytest.raises(ValueError, match="32 bytes"):
                vault.enc("test")
        finally:
            if old:
                os.environ["PROME_MASTER_KEY"] = old
            else:
                os.environ.pop("PROME_MASTER_KEY", None)


class TestMaskLength:
    def test_mask_long_key(self) -> None:
        key = "sk-abcdefghijklmnop123456789"
        masked = vault.mask(key)
        assert masked.startswith("sk-a")
        assert masked.endswith("6789")
        assert "*" in masked
        assert len(masked) == len(key)

    def test_mask_short_key(self) -> None:
        key = "short"
        masked = vault.mask(key)
        assert masked == "****"

    def test_mask_exact_8_chars(self) -> None:
        key = "12345678"
        masked = vault.mask(key)
        assert masked == "****"

    def test_mask_9_chars(self) -> None:
        key = "123456789"
        masked = vault.mask(key)
        assert masked == "1234*6789"
