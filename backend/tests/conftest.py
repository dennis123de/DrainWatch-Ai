"""Pytest fixtures for isolated test database."""

import os
import tempfile
from pathlib import Path

_tmp_db = Path(tempfile.gettempdir()) / "drainwatch_pytest.db"
if _tmp_db.exists():
    _tmp_db.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.as_posix()}"
os.environ["DEMO_MODE"] = "mock"
os.environ["VISION_PROVIDER"] = "mock"
