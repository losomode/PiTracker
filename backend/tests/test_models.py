"""Tests for database models."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Location, Pi, Service, ServiceType, ServiceStatus


@pytest.fixture
def db_session():
    """Create a test database session."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def test_create_location(db_session):
    """Test creating a location."""
    location = Location(name="Test Location", description="Test description")
    db_session.add(location)
    db_session.commit()
    db_session.refresh(location)
    
    assert location.id is not None
    assert location.name == "Test Location"
    assert location.description == "Test description"
    assert location.created_at is not None
    assert location.updated_at is not None


def test_create_pi(db_session):
    """Test creating a Pi."""
    location = Location(name="Test Location")
    db_session.add(location)
    db_session.commit()
    db_session.refresh(location)
    
    pi = Pi(
        hostname="test-pi",
        ip_address="192.168.1.100",
        mac_address="AA:BB:CC:DD:EE:FF",
        location_id=location.id,
        online_status=True
    )
    db_session.add(pi)
    db_session.commit()
    db_session.refresh(pi)
    
    assert pi.id is not None
    assert pi.hostname == "test-pi"
    assert pi.ip_address == "192.168.1.100"
    assert pi.mac_address == "AA:BB:CC:DD:EE:FF"
    assert pi.online_status is True
    assert pi.location_id == location.id


def test_create_service(db_session):
    """Test creating a service."""
    location = Location(name="Test Location")
    db_session.add(location)
    db_session.commit()
    db_session.refresh(location)
    
    pi = Pi(
        hostname="test-pi",
        ip_address="192.168.1.100",
        location_id=location.id
    )
    db_session.add(pi)
    db_session.commit()
    db_session.refresh(pi)
    
    service = Service(
        pi_id=pi.id,
        name="test-service",
        type=ServiceType.DOCKER,
        status=ServiceStatus.RUNNING,
        docker_image="test:latest",
        auto_start_enabled=True
    )
    db_session.add(service)
    db_session.commit()
    db_session.refresh(service)
    
    assert service.id is not None
    assert service.name == "test-service"
    assert service.type == ServiceType.DOCKER
    assert service.status == ServiceStatus.RUNNING
    assert service.docker_image == "test:latest"
    assert service.auto_start_enabled is True


def test_pi_location_relationship(db_session):
    """Test Pi-Location relationship."""
    location = Location(name="Test Location")
    pi = Pi(hostname="test-pi", ip_address="192.168.1.100", location=location)
    
    db_session.add(location)
    db_session.commit()
    
    assert pi.location == location
    assert location.pis[0] == pi


def test_pi_service_relationship(db_session):
    """Test Pi-Service relationship."""
    location = Location(name="Test Location")
    pi = Pi(hostname="test-pi", ip_address="192.168.1.100", location=location)
    service = Service(
        name="test-service",
        type=ServiceType.SYSTEMD,
        status=ServiceStatus.RUNNING,
        pi=pi
    )
    
    db_session.add(location)
    db_session.commit()
    
    assert service.pi == pi
    assert pi.services[0] == service


def test_cascade_delete_pi_services(db_session):
    """Test that deleting a Pi cascades to its services."""
    location = Location(name="Test Location")
    pi = Pi(hostname="test-pi", ip_address="192.168.1.100", location=location)
    service = Service(
        name="test-service",
        type=ServiceType.DOCKER,
        status=ServiceStatus.RUNNING,
        pi=pi
    )
    
    db_session.add(location)
    db_session.commit()
    
    pi_id = pi.id
    service_id = service.id
    
    # Delete the Pi
    db_session.delete(pi)
    db_session.commit()
    
    # Verify service is also deleted
    assert db_session.query(Service).filter(Service.id == service_id).first() is None
