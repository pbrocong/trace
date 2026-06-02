import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from traceapp.db import Base
from traceapp import models  # noqa: F401

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, future=True)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
