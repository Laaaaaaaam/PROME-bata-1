import pytest
import pytest_asyncio
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from prome.perception import PerceptionPipeline, reset_pipeline


@pytest.fixture(autouse=True)
def reset_pipeline_singleton():
    reset_pipeline()
    yield
    reset_pipeline()


@pytest.fixture
def pipeline():
    return PerceptionPipeline()


@pytest.fixture
def sample_env():
    return ["desktop", "windows"]


@pytest.fixture
def sample_image():
    return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)


@pytest.fixture
def sample_image_small():
    return np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)


@pytest.fixture
def sample_boxes():
    return [(10, 10, 100, 50), (150, 150, 300, 200)]


@pytest.fixture
def sample_texts():
    return ["Button", None]


@pytest.fixture
def benchmark_iterations():
    return 20
