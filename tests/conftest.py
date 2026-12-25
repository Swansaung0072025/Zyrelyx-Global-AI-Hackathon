import glob
import os
import sys
import tempfile
import uuid

# Set high workflow limit before any proofgrid module is imported, so the
# active-workflow cap doesn't interfere with fresh per-test databases.
os.environ.setdefault("PROOFGRID_MAX_WORKFLOWS", "1000")

import pytest

sys.path.insert(0, "src")

from proofgrid.db.session import Base, init_engine, session_local
from proofgrid.orchestration.engine import WorkflowEngine


@pytest.fixture(autouse=True)
def fresh_db():
    """Give every test its own temporary SQLite database."""
    db_path = os.path.join(tempfile.gettempdir(), f"proofgrid_test_{uuid.uuid4().hex}.sqlite")
    for path in glob.glob(db_path + "*"):
        try:
            os.remove(path)
        except OSError:
            pass
    engine = init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    yield


def engine_session():
    return session_local()()


def make_engine():
    return WorkflowEngine(session=engine_session())
