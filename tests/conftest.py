import os
import sys
import tempfile

sys.path.insert(0, "src")

from proofgrid.db.session import init_engine, session_local, Base
from proofgrid.db.models import ToolCall  # ensure ToolCall is registered with Base.metadata
from proofgrid.orchestration.engine import WorkflowEngine


def setup_function(function):
    db_path = os.path.join(tempfile.gettempdir(), f"proofgrid_test_{id(function)}.sqlite")
    # Remove all SQLite-related files (main, WAL, SHM)
    for suffix in ("", "-wal", "-shm"):
        p = db_path + suffix
        if os.path.exists(p):
            os.remove(p)
    engine = init_engine(f"sqlite:///{db_path}")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def engine_session():
    return session_local()()


def make_engine():
    return WorkflowEngine(session=engine_session())
