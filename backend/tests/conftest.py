"""Shared test fixtures and configuration."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app
from app.models import Pi, Location, Service, ServiceType, ServiceStatus

# Create test database engine (shared across all tests)
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables once at module level
Base.metadata.create_all(bind=engine)


def override_get_db():
    """Override database dependency for testing."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override dependency only for test client
@pytest.fixture(scope="session")
def test_client():
    """Create test client (session scope)."""
    # Override database dependency for tests only
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    # Clean up override after all tests
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def setup_database():
    """Setup test database before each test."""
    yield
    # Clean up data after each test
    db = TestingSessionLocal()
    try:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
    finally:
        db.close()


@pytest.fixture
def test_db():
    """Get a test database session."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def test_location(test_db):
    """Create a test location."""
    location = Location(name='Test Lab', subnet='192.168.1.0/24')
    test_db.add(location)
    test_db.commit()
    test_db.refresh(location)
    return location


@pytest.fixture
def test_pi(test_db, test_location):
    """Create a test Pi."""
    pi = Pi(
        hostname='testpi',
        ip_address='192.168.1.100',
        mac_address='B8:27:EB:12:34:56',
        location_id=test_location.id,
        ssh_port=22,
        ssh_username='pi'
    )
    test_db.add(pi)
    test_db.commit()
    test_db.refresh(pi)
    return pi


@pytest.fixture
def test_service(test_db, test_pi):
    """Create a test service."""
    service = Service(
        pi_id=test_pi.id,
        name='nginx',
        type=ServiceType.DOCKER,
        status=ServiceStatus.RUNNING
    )
    test_db.add(service)
    test_db.commit()
    test_db.refresh(service)
    return service
