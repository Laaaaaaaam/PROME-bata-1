import numpy as np
from pathlib import Path


def generate_test_image(
    width: int = 640, 
    height: int = 480,
    with_text: bool = False,
    seed: int = 42
) -> np.ndarray:
    np.random.seed(seed)
    img = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
    
    if with_text:
        cv2 = _try_import_cv2()
        if cv2:
            cv2.rectangle(img, (50, 50), (200, 100), (255, 0, 0), -1)
            cv2.rectangle(img, (250, 50), (400, 100), (0, 255, 0), -1)
            cv2.putText(img, "Button", (70, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(img, "Click", (270, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    
    return img


def generate_test_images(count: int = 10, seed: int = 42) -> list:
    images = []
    for i in range(count):
        img = generate_test_image(seed=seed + i)
        images.append(img)
    return images


def generate_identical_images(count: int = 5) -> list:
    img = generate_test_image()
    return [img.copy() for _ in range(count)]


def _try_import_cv2():
    try:
        import cv2
        return cv2
    except ImportError:
        return None


def save_test_image(img: np.ndarray, path: str):
    cv2 = _try_import_cv2()
    if cv2:
        cv2.imwrite(path, img)


if __name__ == "__main__":
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    
    for i, img in enumerate(generate_test_images(5)):
        save_test_image(img, str(output_dir / f"test_image_{i}.png"))
    
    print(f"Generated 5 test images in {output_dir}")
