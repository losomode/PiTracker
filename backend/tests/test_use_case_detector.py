"""Tests for use case detector service."""

import pytest
from app.services.use_case_detector import detect_use_cases


def test_detect_pihole():
    """Test Pi-hole detection."""
    services = [
        {"name": "pihole-FTL.service", "status": "running"},
    ]
    containers = []
    ports = {"53", "80"}
    
    results = detect_use_cases(services, containers, ports)
    
    assert len(results) > 0
    pihole = next((r for r in results if r["name"] == "Pi-hole"), None)
    assert pihole is not None
    assert pihole["confidence"] >= 0.30


def test_detect_home_assistant():
    """Test Home Assistant detection."""
    services = [
        {"name": "homeassistant.service", "status": "running"},
    ]
    containers = []
    ports = {"8123"}
    
    results = detect_use_cases(services, containers, ports)
    
    hass = next((r for r in results if r["name"] == "Home Assistant"), None)
    assert hass is not None


def test_detect_docker_nginx():
    """Test Nginx detection via Docker."""
    services = []
    containers = [
        {"name": "nginx", "image": "nginx:alpine", "status": "running"},
    ]
    ports = {"80", "443"}
    
    results = detect_use_cases(services, containers, ports)
    
    nginx = next((r for r in results if r["name"] == "Nginx Web Server"), None)
    assert nginx is not None


def test_empty_inputs():
    """Test with no services or containers."""
    results = detect_use_cases([], [], set())
    
    assert isinstance(results, list)
    assert len(results) == 0


def test_multiple_detections():
    """Test detecting multiple use cases."""
    services = [
        {"name": "pihole-FTL.service", "status": "running"},
        {"name": "nginx.service", "status": "running"},
    ]
    containers = []
    ports = {"53", "80", "443"}
    
    results = detect_use_cases(services, containers, ports)
    
    assert len(results) >= 2
    names = {r["name"] for r in results}
    assert "Pi-hole" in names
    assert "Nginx Web Server" in names


def test_confidence_filtering():
    """Test that low-confidence results are filtered."""
    results = detect_use_cases([], [], set())
    
    # All results should meet minimum threshold
    for result in results:
        assert result["confidence"] >= 0.30


def test_docker_host_detection():
    """Test Docker Host detection."""
    services = [
        {"name": "docker.service", "status": "running"},
    ]
    containers = [
        {"name": "container1", "image": "alpine", "status": "running"},
    ]
    ports = set()
    
    results = detect_use_cases(services, containers, ports)
    
    docker = next((r for r in results if r["name"] == "Docker Host"), None)
    assert docker is not None


def test_plex_detection():
    """Test Plex detection."""
    services = [
        {"name": "plexmediaserver.service", "status": "running"},
    ]
    containers = []
    ports = {"32400"}
    
    results = detect_use_cases(services, containers, ports)
    
    plex = next((r for r in results if r["name"] == "Plex Media Server"), None)
    assert plex is not None


def test_invalid_service_data():
    """Test handling malformed service data."""
    services = [
        {"name": None},  # Missing name
        {"status": "running"},  # Missing name
        {},  # Empty dict
    ]
    containers = []
    ports = set()
    
    # Should not crash
    results = detect_use_cases(services, containers, ports)
    assert isinstance(results, list)


def test_stopped_services_ignored():
    """Test that stopped services are not detected."""
    services = [
        {"name": "nginx.service", "status": "stopped"},
    ]
    containers = []
    ports = set()
    
    results = detect_use_cases(services, containers, ports)
    
    # Should not detect nginx since it's stopped
    nginx = next((r for r in results if r["name"] == "Nginx Web Server"), None)
    assert nginx is None
