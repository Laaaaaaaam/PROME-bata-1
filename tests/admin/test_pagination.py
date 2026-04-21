import os
import sys
import tempfile

import pytest


class TestExePagination:
    def test_exe_pagination_page1(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            for i in range(150):
                exe_path = os.path.join(tmpdir, f"game{i:03d}.exe")
                with open(exe_path, "w") as f:
                    f.write("test")

            old_env = os.environ.get("PROME_ALLOWED_EXE")
            os.environ["PROME_ALLOWED_EXE"] = tmpdir
            try:
                if "prome.admin.launcher" in sys.modules:
                    del sys.modules["prome.admin.launcher"]
                from prome.admin.launcher import launcher, CACHE
                CACHE.clear()

                import asyncio
                result = asyncio.run(launcher.list_exes(page=1, size=50))
                
                assert len(result["items"]) == 50
                assert result["total"] == 150
                assert result["page"] == 1
                assert result["has_more"] is True
            finally:
                if old_env:
                    os.environ["PROME_ALLOWED_EXE"] = old_env
                else:
                    os.environ.pop("PROME_ALLOWED_EXE", None)

    def test_exe_pagination_page2(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            for i in range(150):
                exe_path = os.path.join(tmpdir, f"game{i:03d}.exe")
                with open(exe_path, "w") as f:
                    f.write("test")

            old_env = os.environ.get("PROME_ALLOWED_EXE")
            os.environ["PROME_ALLOWED_EXE"] = tmpdir
            try:
                if "prome.admin.launcher" in sys.modules:
                    del sys.modules["prome.admin.launcher"]
                from prome.admin.launcher import launcher, CACHE
                CACHE.clear()

                import asyncio
                result = asyncio.run(launcher.list_exes(page=2, size=50))
                
                assert len(result["items"]) == 50
                assert result["total"] == 150
                assert result["page"] == 2
                assert result["has_more"] is True
            finally:
                if old_env:
                    os.environ["PROME_ALLOWED_EXE"] = old_env
                else:
                    os.environ.pop("PROME_ALLOWED_EXE", None)

    def test_exe_pagination_last_page(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            for i in range(120):
                exe_path = os.path.join(tmpdir, f"game{i:03d}.exe")
                with open(exe_path, "w") as f:
                    f.write("test")

            old_env = os.environ.get("PROME_ALLOWED_EXE")
            os.environ["PROME_ALLOWED_EXE"] = tmpdir
            try:
                if "prome.admin.launcher" in sys.modules:
                    del sys.modules["prome.admin.launcher"]
                from prome.admin.launcher import launcher, CACHE
                CACHE.clear()

                import asyncio
                result = asyncio.run(launcher.list_exes(page=3, size=50))
                
                assert len(result["items"]) == 20
                assert result["total"] == 120
                assert result["has_more"] is False
            finally:
                if old_env:
                    os.environ["PROME_ALLOWED_EXE"] = old_env
                else:
                    os.environ.pop("PROME_ALLOWED_EXE", None)

    def test_exe_search_filter(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            for i in range(100):
                exe_path = os.path.join(tmpdir, f"game{i:03d}.exe")
                with open(exe_path, "w") as f:
                    f.write("test")
            for i in range(50):
                exe_path = os.path.join(tmpdir, f"app{i:03d}.exe")
                with open(exe_path, "w") as f:
                    f.write("test")

            old_env = os.environ.get("PROME_ALLOWED_EXE")
            os.environ["PROME_ALLOWED_EXE"] = tmpdir
            try:
                if "prome.admin.launcher" in sys.modules:
                    del sys.modules["prome.admin.launcher"]
                from prome.admin.launcher import launcher, CACHE
                CACHE.clear()

                import asyncio
                result = asyncio.run(launcher.list_exes(page=1, size=50, q="game"))
                
                assert len(result["items"]) == 50
                assert result["total"] == 100
                assert all("game" in item.lower() for item in result["items"])
            finally:
                if old_env:
                    os.environ["PROME_ALLOWED_EXE"] = old_env
                else:
                    os.environ.pop("PROME_ALLOWED_EXE", None)

    def test_exe_caching(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            for i in range(60):
                exe_path = os.path.join(tmpdir, f"game{i:03d}.exe")
                with open(exe_path, "w") as f:
                    f.write("test")

            old_env = os.environ.get("PROME_ALLOWED_EXE")
            os.environ["PROME_ALLOWED_EXE"] = tmpdir
            try:
                if "prome.admin.launcher" in sys.modules:
                    del sys.modules["prome.admin.launcher"]
                from prome.admin.launcher import launcher, CACHE
                CACHE.clear()

                import asyncio
                import time
                
                start = time.time()
                result1 = asyncio.run(launcher.list_exes(page=1, size=50))
                first_time = time.time() - start
                
                start = time.time()
                result2 = asyncio.run(launcher.list_exes(page=1, size=50))
                second_time = time.time() - start
                
                assert result1 == result2
                assert second_time < first_time or second_time < 0.01
            finally:
                if old_env:
                    os.environ["PROME_ALLOWED_EXE"] = old_env
                else:
                    os.environ.pop("PROME_ALLOWED_EXE", None)
