from pathlib import Path

import pytest

from prome.admin.yolo_annotator import Annotator


class TestAnnotatorCore:
    def test_create_dataset(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"

        result = annotator.create_dataset("test_ds", ["card", "button", "enemy"])

        assert result.exists()
        assert (result / "images").exists()
        assert (result / "labels").exists()
        assert (result / "dataset.yaml").exists()

        yaml_content = (result / "dataset.yaml").read_text()
        assert "nc: 3" in yaml_content
        assert "card" in yaml_content

    def test_create_dataset_already_exists(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("existing_ds", ["a"])

        with pytest.raises(ValueError, match="already exists"):
            annotator.create_dataset("existing_ds", ["b"])

    def test_save_annotation(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("annotate_test", ["card", "button"])

        boxes = [
            {"cls": 0, "x": 0.5, "y": 0.5, "w": 0.1, "h": 0.1},
            {"cls": 1, "x": 0.25, "y": 0.25, "w": 0.2, "h": 0.2},
        ]
        annotator.save_annotation("annotate_test", "test_image.jpg", boxes)

        label_file = tmp_path / "datasets" / "annotate_test" / "labels" / "test_image.txt"
        assert label_file.exists()

        lines = label_file.read_text().strip().split("\n")
        assert len(lines) == 2

        parts = lines[0].split()
        assert len(parts) == 5
        assert parts[0] == "0"

    def test_load_annotation(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("load_test", ["a", "b"])

        boxes = [{"cls": 0, "x": 0.5, "y": 0.5, "w": 0.1, "h": 0.1}]
        annotator.save_annotation("load_test", "img.png", boxes)

        loaded = annotator.load_annotation("load_test", "img.png")
        assert len(loaded) == 1
        assert loaded[0]["cls"] == 0
        assert loaded[0]["x"] == pytest.approx(0.5)

    def test_load_annotation_not_exists(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("empty_ds", ["a"])

        loaded = annotator.load_annotation("empty_ds", "nonexistent.jpg")
        assert loaded == []

    def test_list_images(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("img_list_test", ["a"])

        img_dir = tmp_path / "datasets" / "img_list_test" / "images"
        for i in range(5):
            (img_dir / f"img_{i}.jpg").write_bytes(b"fake image")

        result = annotator.list_images("img_list_test", page=1, size=3)

        assert result["total"] == 5
        assert len(result["items"]) == 3
        assert result["has_more"] is True

        result2 = annotator.list_images("img_list_test", page=2, size=3)
        assert len(result2["items"]) == 2
        assert result2["has_more"] is False

    def test_list_datasets(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("ds_a", ["a"])
        annotator.create_dataset("ds_b", ["b", "c"])

        datasets = annotator.list_datasets()

        assert len(datasets) == 2
        names = [d["name"] for d in datasets]
        assert "ds_a" in names
        assert "ds_b" in names

    def test_get_dataset_info(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("info_test", ["x", "y", "z"])

        img_dir = tmp_path / "datasets" / "info_test" / "images"
        (img_dir / "test.jpg").write_bytes(b"img")

        info = annotator.get_dataset_info("info_test")

        assert info is not None
        assert info["name"] == "info_test"
        assert len(info["classes"]) == 3
        assert info["image_count"] == 1

    def test_get_dataset_info_not_exists(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"

        info = annotator.get_dataset_info("nonexistent")
        assert info is None

    def test_delete_dataset(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("to_delete", ["a"])

        result = annotator.delete_dataset("to_delete")
        assert result is True
        assert not (tmp_path / "datasets" / "to_delete").exists()

    def test_delete_dataset_not_exists(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"

        result = annotator.delete_dataset("nonexistent")
        assert result is False


class TestAnnotatorSecurity:
    def test_path_traversal_dataset_name(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("safe", ["a"])

        with pytest.raises(ValueError, match="Invalid dataset name"):
            annotator._validate_dataset_name("../../etc")

        with pytest.raises(ValueError, match="Invalid dataset name"):
            annotator._validate_dataset_name("../other")

        with pytest.raises(ValueError, match="Invalid dataset name"):
            annotator._validate_dataset_name("..\\windows")

    def test_invalid_image_name(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("safe", ["a"])

        with pytest.raises(ValueError, match="Invalid image name"):
            annotator.save_annotation("safe", "img/../../../etc/passwd", [])

    def test_coordinate_out_of_range(self, tmp_path: Path):
        annotator = Annotator()
        annotator.DATASET_ROOT = tmp_path / "datasets"
        annotator.create_dataset("coord_test", ["a"])

        with pytest.raises(ValueError, match="must be in"):
            annotator.save_annotation("coord_test", "img.jpg", [{"cls": 0, "x": 1.5, "y": 0.5, "w": 0.1, "h": 0.1}])

        with pytest.raises(ValueError, match="must be in"):
            annotator.save_annotation("coord_test", "img.jpg", [{"cls": 0, "x": -0.1, "y": 0.5, "w": 0.1, "h": 0.1}])

        with pytest.raises(ValueError, match="must be in"):
            annotator.save_annotation("coord_test", "img.jpg", [{"cls": 0, "x": 0.5, "y": 0.5, "w": 1.5, "h": 0.1}])
