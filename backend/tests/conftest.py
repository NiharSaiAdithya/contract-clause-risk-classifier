import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import engine, get_db
from app.main import app
from app.models import Base

# ml/scripts/ isn't a package -- matches the sys.path pattern already used by
# backend/app/services/explain.py to import risk_rules.py, so test files can do the same.
ML_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "ml" / "scripts"
if str(ML_SCRIPTS_DIR) not in sys.path:
    sys.path.append(str(ML_SCRIPTS_DIR))


@pytest.fixture(scope="session", autouse=True)
def _ensure_schema():
    """Base.metadata.create_all is idempotent -- guarantees the schema matches current models
    without touching any existing data."""
    Base.metadata.create_all(engine)
    yield


@pytest.fixture()
def db_session():
    """Runs directly against the real dev database (contract_risk), isolated via the standard
    SQLAlchemy transactional-test pattern: bind to a connection-level transaction with savepoint
    support, roll back after every test -- route handlers' internal `db.commit()` calls only
    commit to a savepoint, so nothing here ever persists.

    A genuinely separate `contract_risk_test` database was tried first, but this Postgres 18 +
    psycopg2 install has a reproducible quirk: a second connection to a DIFFERENT database within
    the same process reliably fails auth, even though repeated connections to the SAME database
    (and fresh single connections to any other database in their own process) both work fine --
    a libpq/psycopg2/PG18 interaction, not a real credential issue. Rather than chase that further,
    tests run against the real dev DB with rollback-based isolation, which is a legitimate, common
    pattern on its own -- verified by checking real row counts are unchanged after a full test run.
    """
    connection = engine.connect()
    trans = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        trans.rollback()
        connection.close()


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()
