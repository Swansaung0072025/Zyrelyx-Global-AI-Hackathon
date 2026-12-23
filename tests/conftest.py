import os
import sys
import tempfile

sys.path.insert(0, "src")

from proofgrid.db.session import init_engine, session_local, Base, get_engine
from proofgrid.orchestration.engine import WorkflowEngine


def setup_function(function):
    db_path = os.path.join(tempfile.gettempdir(), f"proofgrid_test_{id(function)}.sqlite")
    if os.path.exists(db_path):
        os.remove(db_path)
    init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=get_engine())


def engine_session():
    return session_local()()


def make_engine():
    return WorkflowEngine(session=engine_session())
