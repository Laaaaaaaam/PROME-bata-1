import json
from pathlib import Path
from typing import Dict, List, Optional


class Annotator:
    DATASET_ROOT = Path("data/yolo/datasets")

    def __init__(self) -> None:
        self.DATASET_ROOT.mkdir(parents=True, exist_ok=True)

    def _validate_dataset_name(self, name: str) -> Path:
        safe_name = name.replace("..", "").replace("/", "").replace("\\", "")
        if safe_name != name or not name or name.startswith("."):
            raise ValueError(f"Invalid dataset name: {name}")
        dataset_path = (self.DATASET_ROOT / name).resolve()
        try:
            dataset_path.relative_to(self.DATASET_ROOT.resolve())
        except ValueError:
            raise ValueError(f"Path traversal detected: {name}")
        return dataset_path

    def save_annotation(
        self, dataset: str, img_name: str, boxes: List[Dict[str, float]]
    ) -> Path:
        dataset_path = self._validate_dataset_name(dataset)
        lb_dir = dataset_path / "labels"
        lb_dir.mkdir(parents=True, exist_ok=True)

        safe_name = Path(img_name).name
        if safe_name != img_name or "/" in img_name or "\\" in img_name:
            raise ValueError(f"Invalid image name: {img_name}")

        stem = Path(img_name).stem
        for c in stem:
            if c in "/\\:*?\"<>|":
                raise ValueError(f"Invalid image name: {img_name}")

        txt_path = lb_dir / f"{stem}.txt"

        lines = []
        for b in boxes:
            cls = int(b.get("cls", 0))
            x = float(b.get("x", 0))
            y = float(b.get("y", 0))
            w = float(b.get("w", 0))
            h = float(b.get("h", 0))

            for val, name in [(x, "x"), (y, "y"), (w, "w"), (h, "h")]:
                if not (0 <= val <= 1):
                    raise ValueError(f"{name} must be in [0, 1], got {val}")

            lines.append(f"{cls} {x:.6f} {y:.6f} {w:.6f} {h:.6f}")

        txt_path.write_text("\n".join(lines))
        return txt_path

    def load_annotation(self, dataset: str, img_name: str) -> List[Dict[str, float]]:
        dataset_path = self._validate_dataset_name(dataset)
        txt_path = dataset_path / "labels" / f"{Path(img_name).stem}.txt"

        if not txt_path.exists():
            return []

        boxes = []
        for line in txt_path.read_text().strip().split("\n"):
            if not line.strip():
                continue
            parts = line.strip().split()
            if len(parts) >= 5:
                boxes.append({
                    "cls": int(parts[0]),
                    "x": float(parts[1]),
                    "y": float(parts[2]),
                    "w": float(parts[3]),
                    "h": float(parts[4]),
                })
        return boxes

    def list_images(
        self, dataset: str, page: int = 1, size: int = 20
    ) -> Dict[str, object]:
        dataset_path = self._validate_dataset_name(dataset)
        img_dir = dataset_path / "images"

        if not img_dir.exists():
            return {"items": [], "total": 0, "page": page, "size": size, "has_more": False}

        valid_extensions = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
        all_images = sorted([
            f.name for f in img_dir.iterdir()
            if f.is_file() and f.suffix.lower() in valid_extensions
        ])

        total = len(all_images)
        start = (page - 1) * size
        end = start + size
        items = all_images[start:end]

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "has_more": end < total,
        }

    def create_dataset(self, name: str, classes: List[str]) -> Path:
        dataset_path = self._validate_dataset_name(name)

        if dataset_path.exists():
            raise ValueError(f"Dataset already exists: {name}")

        (dataset_path / "images").mkdir(parents=True, exist_ok=True)
        (dataset_path / "labels").mkdir(parents=True, exist_ok=True)

        yaml_content = f"""path: {dataset_path}
train: images
val: images
nc: {len(classes)}
names: {classes}
"""
        yaml_path = dataset_path / "dataset.yaml"
        yaml_path.write_text(yaml_content)

        return dataset_path

    def list_datasets(self) -> List[Dict[str, object]]:
        if not self.DATASET_ROOT.exists():
            return []

        datasets = []
        for d in self.DATASET_ROOT.iterdir():
            if d.is_dir() and (d / "dataset.yaml").exists():
                yaml_path = d / "dataset.yaml"
                classes = []
                try:
                    content = yaml_path.read_text()
                    for line in content.split("\n"):
                        if line.startswith("names:"):
                            names_part = line.split(":", 1)[1].strip()
                            if names_part.startswith("["):
                                classes = json.loads(names_part.replace("'", '"'))
                            break
                except Exception:
                    logger.warning("YAML解析失败", exc_info=True)

                img_count = len(list((d / "images").glob("*"))) if (d / "images").exists() else 0
                label_count = len(list((d / "labels").glob("*.txt"))) if (d / "labels").exists() else 0

                datasets.append({
                    "name": d.name,
                    "classes": classes,
                    "image_count": img_count,
                    "label_count": label_count,
                })

        return sorted(datasets, key=lambda x: x["name"])

    def get_dataset_info(self, name: str) -> Optional[Dict[str, object]]:
        dataset_path = self._validate_dataset_name(name)

        if not dataset_path.exists():
            return None

        yaml_path = dataset_path / "dataset.yaml"
        classes = []
        if yaml_path.exists():
            try:
                content = yaml_path.read_text()
                for line in content.split("\n"):
                    if line.startswith("names:"):
                        names_part = line.split(":", 1)[1].strip()
                        if names_part.startswith("["):
                            classes = json.loads(names_part.replace("'", '"'))
                        break
            except Exception:
                pass

        img_count = len(list((dataset_path / "images").glob("*"))) if (dataset_path / "images").exists() else 0
        label_count = len(list((dataset_path / "labels").glob("*.txt"))) if (dataset_path / "labels").exists() else 0

        return {
            "name": name,
            "classes": classes,
            "image_count": img_count,
            "label_count": label_count,
        }

    def delete_dataset(self, name: str) -> bool:
        import shutil

        dataset_path = self._validate_dataset_name(name)

        if not dataset_path.exists():
            return False

        shutil.rmtree(dataset_path)
        return True
