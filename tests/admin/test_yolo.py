import base64
import os
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from prome.admin.app import app
from prome.admin.yolo_annotator import Annotator


class TestYoloAnnotator:
    def test_create_dataset(self, master_key: str, tmp_path: Path) -> None:
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"

        result = annotator.create_dataset("test_ds", ["card", "button", "enemy"])
        assert result.exists()
        assert (result / "images").exists()
        assert (result / "labels").exists()
        assert (result / "dataset.yaml").exists()

    def test_save_annotation(self, master_key: str, tmp_path: Path) -> None:
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("test_ds", ["card", "button"])

        boxes = [
            {"cls": 0, "x": 0.5, "y": 0.5, "w": 0.1, "h": 0.1},
            {"cls": 1, "x": 0.25, "y": 0.25, "w": 0.2, "h": 0.2},
        ]
        annotator.save_annotation("test_ds", "test_image.jpg", boxes)

        label_file = tmp_path / "datasets" / "test_ds" / "labels" / "test_image.txt"
        assert label_file.exists()

        lines = label_file.read_text().strip().split("\n")
        assert len(lines) == 2

        for line in lines:
            parts = line.split()
            assert len(parts) == 5
            for p in parts[1:]:
                float(p)

    def test_annotate_format(self, master_key: str, tmp_path: Path) -> None:
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("format_test", ["a", "b", "c"])

        boxes = [
            {"cls": 0, "x": 0.123456, "y": 0.234567, "w": 0.345678, "h": 0.456789},
        ]
        annotator.save_annotation("format_test", "img.png", boxes)

        label_file = tmp_path / "datasets" / "format_test" / "labels" / "img.txt"
        content = label_file.read_text()
        parts = content.strip().split()
        assert len(parts) == 5
        assert parts[0] == "0"
        assert float(parts[1]) == pytest.approx(0.123456, rel=1e-5)
        assert float(parts[2]) == pytest.approx(0.234567, rel=1e-5)
        assert float(parts[3]) == pytest.approx(0.345678, rel=1e-5)
        assert float(parts[4]) == pytest.approx(0.456789, rel=1e-5)

    def test_path_traversal_dataset(self, master_key: str, tmp_path: Path) -> None:
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("safe_ds", ["a"])

        with pytest.raises(ValueError, match="Invalid dataset name"):
            annotator._validate_dataset_name("../../etc")

        with pytest.raises(ValueError, match="Invalid dataset name"):
            annotator._validate_dataset_name("../other")

        with pytest.raises(ValueError, match="Invalid dataset name"):
            annotator._validate_dataset_name("..\\windows")

    def test_annotation_coordinate_validation(self, master_key: str, tmp_path: Path) -> None:
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("coord_test", ["a"])

        with pytest.raises(ValueError, match="must be in"):
            annotator.save_annotation("coord_test", "img.jpg", [{"cls": 0, "x": 1.5, "y": 0.5, "w": 0.1, "h": 0.1}])

        with pytest.raises(ValueError, match="must be in"):
            annotator.save_annotation("coord_test", "img.jpg", [{"cls": 0, "x": -0.1, "y": 0.5, "w": 0.1, "h": 0.1}])


class TestYoloUpload:
    def test_upload_malicious_svg(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        ds_name = f"malicious_test_{uuid.uuid4().hex[:8]}"
        create_resp = client.post(
            "/admin/yolo/dataset",
            data={"name": ds_name, "classes": "a,b,c"},
            headers=headers,
        )
        assert create_resp.status_code in [status.HTTP_303_SEE_OTHER, status.HTTP_200_OK]

        svg_content = b'''<?xml version="1.0"?>
<svg xmlns="http://www.w3.org/2000/svg">
    <script>alert('xss')</script>
</svg>'''

        resp = client.post(
            "/admin/yolo/upload",
            data={"dataset": ds_name},
            files={"file": ("test.svg", svg_content, "image/svg+xml")},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_upload_malicious_script_in_image(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        ds_name = f"script_test_{uuid.uuid4().hex[:8]}"
        client.post(
            "/admin/yolo/dataset",
            data={"name": ds_name, "classes": "a"},
            headers=headers,
        )

        malicious_content = b"Some content with <script>alert('xss')</script> embedded"

        resp = client.post(
            "/admin/yolo/upload",
            data={"dataset": ds_name},
            files={"file": ("test.jpg", malicious_content, "image/jpeg")},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_upload_valid_image(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        ds_name = f"valid_upload_test_{uuid.uuid4().hex[:8]}"
        client.post(
            "/admin/yolo/dataset",
            data={"name": ds_name, "classes": "card,button"},
            headers=headers,
        )

        valid_png = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00'
            b'\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
        )

        resp = client.post(
            "/admin/yolo/upload",
            data={"dataset": ds_name},
            files={"file": ("test.png", valid_png, "image/png")},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_200_OK


class TestYoloPathTraversal:
    def test_path_traversal_in_dataset_name(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        resp = client.post(
            "/admin/yolo/dataset",
            data={"name": "../../etc", "classes": "a"},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_path_traversal_in_upload(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        valid_png = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00'
            b'\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
        )

        resp = client.post(
            "/admin/yolo/upload",
            data={"dataset": "../../etc"},
            files={"file": ("test.png", valid_png, "image/png")},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_path_traversal_in_annotate(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        resp = client.post(
            "/admin/yolo/annotate",
            data={
                "dataset": "../../etc",
                "img": "test.jpg",
                "boxes": '[{"cls":0,"x":0.5,"y":0.5,"w":0.1,"h":0.1}]',
            },
            headers=headers,
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST


class TestYoloIntegration:
    def test_full_annotation_workflow(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        ds_name = f"workflow_test_{uuid.uuid4().hex[:8]}"
        create_resp = client.post(
            "/admin/yolo/dataset",
            data={"name": ds_name, "classes": "card,button,enemy"},
            headers=headers,
        )
        assert create_resp.status_code in [status.HTTP_303_SEE_OTHER, status.HTTP_200_OK]

        valid_png = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00'
            b'\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
        )

        upload_resp = client.post(
            "/admin/yolo/upload",
            data={"dataset": ds_name},
            files={"file": ("game_screen.png", valid_png, "image/png")},
            headers=headers,
        )
        assert upload_resp.status_code == status.HTTP_200_OK

        annotate_resp = client.post(
            "/admin/yolo/annotate",
            data={
                "dataset": ds_name,
                "img": "game_screen.png",
                "boxes": '[{"cls":0,"x":0.25,"y":0.25,"w":0.1,"h":0.1},{"cls":1,"x":0.5,"y":0.5,"w":0.2,"h":0.15}]',
            },
            headers=headers,
        )
        assert annotate_resp.status_code == status.HTTP_200_OK

        label_path = Path(f"data/yolo/datasets/{ds_name}/labels/game_screen.txt")
        assert label_path.exists()

        content = label_path.read_text()
        lines = content.strip().split("\n")
        assert len(lines) == 2

        for line in lines:
            parts = line.split()
            assert len(parts) == 5
