import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool


from main import app
from core.database import get_session as get_db_session


@pytest.fixture(name="db_session", scope="function")
def session_fixture():
    """
    Creates a fresh, completely isolated in-memory SQLite database instance.
    The StaticPool configuration ensures all test queries reuse the same connection.
    """
    # 'sqlite://' with no path string initializes a pure in-memory footprint
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    # Generate the table schemas based on your loaded SQLModel class models
    SQLModel.metadata.create_all(engine)

    # Hand a dynamic transactional session hook over to the testing modules
    with Session(engine) as session:
        yield session

    # Teardown: Completely drop all structural entities after the individual test finishes
    SQLModel.metadata.drop_all(engine)


@pytest.fixture(name="client")
def client_fixture(db_session: Session):
    """
    Overrides the core production database session with the fake SQLite session
    and returns a clean FastAPI TestClient wrapper.
    """
    def _get_test_db_override():
        yield db_session

    # Swap your real production Postgres route dependency with our fake SQLite lock
    app.dependency_overrides[get_db_session] = _get_test_db_override

    with TestClient(app) as test_client:
        yield test_client

    # Clean up the dependency override cache mapping post-test execution
    app.dependency_overrides.clear()
