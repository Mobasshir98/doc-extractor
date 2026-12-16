import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SAMPLES = ROOT / "public" / "samples"


@pytest.fixture
def sample():
    def read(name):
        return (SAMPLES / name).read_bytes()

    return read
