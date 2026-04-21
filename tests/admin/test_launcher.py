import os
import sys
import tempfile

import pytest


class TestPathTraversal:
    def test_path_traversal(self) -> None:
        from prome.admin.launcher import ProcessLauncher

        launcher = ProcessLauncher()
        malicious_path = "../../windows/system32/calc.exe"
        result = launcher._safe_path(malicious_path)
        assert result is None

    def test_path_traversal_raises_permission_error(self, master_key: str) -> None:
        from prome.admin.launcher import ProcessLauncher
        import asyncio

        launcher = ProcessLauncher()
        malicious_path = "../../windows/system32/calc.exe"
        
        with pytest.raises(PermissionError):
            asyncio.run(launcher.start(malicious_path))

    def test_path_traversal_returns_403(self, master_key: str, admin_pass: str) -> None:
        import base64
        from fastapi.testclient import TestClient
        from prome.admin.app import app

        client = TestClient(app, follow_redirects=False)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        resp = client.post(
            "/admin/launch/start",
            data={"exe_path": "../../windows/system32/calc.exe"},
            headers=headers,
        )
        assert resp.status_code == 403

    def test_non_exe_blocked(self, master_key: str) -> None:
        from prome.admin.launcher import ProcessLauncher

        launcher = ProcessLauncher()
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"test")
            temp_path = f.name
        try:
            result = launcher._safe_path(temp_path)
            assert result is None
        finally:
            os.unlink(temp_path)

    def test_nonexistent_path_blocked(self) -> None:
        from prome.admin.launcher import ProcessLauncher

        launcher = ProcessLauncher()
        result = launcher._safe_path("C:/nonexistent/path/game.exe")
        assert result is None

    def test_allowed_path_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            exe_path = os.path.join(tmpdir, "test.exe")
            with open(exe_path, "w") as f:
                f.write("test")

            old_env = os.environ.get("PROME_ALLOWED_EXE")
            os.environ["PROME_ALLOWED_EXE"] = tmpdir
            try:
                if "prome.admin.launcher" in sys.modules:
                    del sys.modules["prome.admin.launcher"]
                from prome.admin.launcher import ProcessLauncher

                launcher = ProcessLauncher()

                result = launcher._safe_path(exe_path)
                assert result is not None
            finally:
                if old_env:
                    os.environ["PROME_ALLOWED_EXE"] = old_env
                else:
                    os.environ.pop("PROME_ALLOWED_EXE", None)

    def test_list_exes_respects_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            old_env = os.environ.get("PROME_ALLOWED_EXE")
            os.environ["PROME_ALLOWED_EXE"] = tmpdir
            try:
                for i in range(250):
                    exe_path = os.path.join(tmpdir, f"game{i}.exe")
                    with open(exe_path, "w") as f:
                        f.write("test")

                if "prome.admin.launcher" in sys.modules:
                    del sys.modules["prome.admin.launcher"]
                from prome.admin.launcher import ProcessLauncher

                launcher = ProcessLauncher()

                import asyncio

                exes = asyncio.run(launcher.list_exes())
                assert len(exes) <= 200
            finally:
                if old_env:
                    os.environ["PROME_ALLOWED_EXE"] = old_env
                else:
                    os.environ.pop("PROME_ALLOWED_EXE", None)
