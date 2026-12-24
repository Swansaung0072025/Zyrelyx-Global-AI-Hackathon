import glob
import os
import sys
import tempfile
import uuid

import pytest

sys.path.insert(0, "src")

from proofgrid.db.session import init_engine, session_local, Base, get_engine
from proofgrid.orchestration.engine import WorkflowEngine


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Clear in-memory rate-limit counters between tests when the app is loaded."""
    app_module = sys.modules.get("proofgrid.api.app")
    if app_module is not None:
        app_module.reset_rate_limits()
    yield
    if app_module is not None:
        app_module.reset_rate_limits()


@pytest.fixture(autouse=True)
def fresh_db():
    """Give every test its own temporary SQLite database."""
    db_path = os.path.join(tempfile.gettempdir(), f"proofgrid_test_{uuid.uuid4().hex}.sqlite")
    for path in glob.glob(db_path + "*"):
        os.remove(path)
    init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=get_engine())
    yield


def engine_session():
    return session_local()()


def make_engine():
    return WorkflowEngine(session=engine_session())
