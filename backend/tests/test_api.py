"""Integration tests for API endpoints."""

import pytest


# ============================================================================
# Health Check Tests
# ============================================================================

def test_root_endpoint(test_client):
    """Test root endpoint."""
    response = test_client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "PiTracker API"
    assert "version" in data


def test_health_check(test_client):
    """Test health check endpoint."""
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# ============================================================================
# Location API Tests
# ============================================================================

def test_create_location(test_client):
    """Test creating a location."""
    response = test_client.post(
        "/api/locations",
        json={"name": "Test Location", "description": "Test description"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Location"
    assert data["description"] == "Test description"
    assert "id" in data


def test_create_location_with_subnet(test_client):
    """Test creating a location with subnet."""
    response = test_client.post(
        "/api/locations",
        json={"name": "Test Location", "subnet": "192.168.1.0/24"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["subnet"] == "192.168.1.0/24"


def test_list_locations(test_client):
    """Test listing locations."""
    # Create some locations
    test_client.post("/api/locations", json={"name": "Location 1"})
    test_client.post("/api/locations", json={"name": "Location 2"})
    
    response = test_client.get("/api/locations")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_get_location(test_client):
    """Test getting a specific location."""
    # Create location
    create_response = test_client.post(
        "/api/locations",
        json={"name": "Test Location"}
    )
    location_id = create_response.json()["id"]
    
    # Get location
    response = test_client.get(f"/api/locations/{location_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == location_id
    assert data["name"] == "Test Location"


def test_update_location(test_client):
    """Test updating a location."""
    # Create location
    create_response = test_client.post(
        "/api/locations",
        json={"name": "Old Name"}
    )
    location_id = create_response.json()["id"]
    
    # Update location
    response = test_client.put(
        f"/api/locations/{location_id}",
        json={"name": "New Name", "description": "Updated"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Name"
    assert data["description"] == "Updated"


def test_delete_location(test_client):
    """Test deleting a location."""
    # Create location
    create_response = test_client.post(
        "/api/locations",
        json={"name": "To Delete"}
    )
    location_id = create_response.json()["id"]
    
    # Delete location
    response = test_client.delete(f"/api/locations/{location_id}")
    assert response.status_code == 204
    
    # Verify deleted
    response = test_client.get(f"/api/locations/{location_id}")
    assert response.status_code == 404


def test_cannot_delete_location_with_pis(test_client):
    """Test that location with Pis cannot be deleted."""
    # Create location and Pi
    location_response = test_client.post(
        "/api/locations",
        json={"name": "Has Pis"}
    )
    location_id = location_response.json()["id"]
    
    test_client.post(
        "/api/pis",
        json={
            "hostname": "test-pi",
            "ip_address": "192.168.1.100",
            "location_id": location_id
        }
    )
    
    # Try to delete location
    response = test_client.delete(f"/api/locations/{location_id}")
    assert response.status_code == 400
    assert "Cannot delete location" in response.json()["detail"]


# ============================================================================
# Pi API Tests
# ============================================================================

def test_create_pi(test_client):
    """Test creating a Pi."""
    # Create location first
    location_response = test_client.post(
        "/api/locations",
        json={"name": "Test Location"}
    )
    location_id = location_response.json()["id"]
    
    # Create Pi
    response = test_client.post(
        "/api/pis",
        json={
            "hostname": "test-pi",
            "ip_address": "192.168.1.100",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "location_id": location_id,
            "notes": "Test Pi"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["hostname"] == "test-pi"
    assert data["ip_address"] == "192.168.1.100"
    assert data["location_id"] == location_id


def test_list_pis(test_client):
    """Test listing Pis."""
    # Create location and Pis
    location_response = test_client.post("/api/locations", json={"name": "Test"})
    location_id = location_response.json()["id"]
    
    test_client.post(
        "/api/pis",
        json={"hostname": "pi-1", "ip_address": "192.168.1.100", "location_id": location_id}
    )
    test_client.post(
        "/api/pis",
        json={"hostname": "pi-2", "ip_address": "192.168.1.101", "location_id": location_id}
    )
    
    response = test_client.get("/api/pis")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_filter_pis_by_location(test_client):
    """Test filtering Pis by location."""
    # Create two locations
    loc1 = test_client.post("/api/locations", json={"name": "Location 1"}).json()
    loc2 = test_client.post("/api/locations", json={"name": "Location 2"}).json()
    
    # Create Pis in different locations
    test_client.post(
        "/api/pis",
        json={"hostname": "pi-1", "ip_address": "192.168.1.100", "location_id": loc1["id"]}
    )
    test_client.post(
        "/api/pis",
        json={"hostname": "pi-2", "ip_address": "192.168.1.101", "location_id": loc2["id"]}
    )
    
    # Filter by location 1
    response = test_client.get(f"/api/pis?location_id={loc1['id']}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["hostname"] == "pi-1"


def test_search_pis(test_client):
    """Test searching Pis by hostname or IP."""
    # Create location and Pis
    location_response = test_client.post("/api/locations", json={"name": "Test"})
    location_id = location_response.json()["id"]
    
    test_client.post(
        "/api/pis",
        json={"hostname": "media-server", "ip_address": "192.168.1.100", "location_id": location_id}
    )
    test_client.post(
        "/api/pis",
        json={"hostname": "web-server", "ip_address": "192.168.1.101", "location_id": location_id}
    )
    
    # Search by hostname
    response = test_client.get("/api/pis?search=media")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["hostname"] == "media-server"
    
    # Search by IP
    response = test_client.get("/api/pis?search=101")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["ip_address"] == "192.168.1.101"


def test_get_pi_with_services(test_client):
    """Test getting a Pi with its services."""
    # Create location and Pi
    location_response = test_client.post("/api/locations", json={"name": "Test"})
    location_id = location_response.json()["id"]
    
    pi_response = test_client.post(
        "/api/pis",
        json={"hostname": "test-pi", "ip_address": "192.168.1.100", "location_id": location_id}
    )
    pi_id = pi_response.json()["id"]
    
    # Get Pi (should include empty services list)
    response = test_client.get(f"/api/pis/{pi_id}")
    assert response.status_code == 200
    data = response.json()
    assert "services" in data
    assert isinstance(data["services"], list)


def test_update_pi(test_client):
    """Test updating a Pi."""
    # Create location and Pi
    location_response = test_client.post("/api/locations", json={"name": "Test"})
    location_id = location_response.json()["id"]
    
    pi_response = test_client.post(
        "/api/pis",
        json={"hostname": "old-name", "ip_address": "192.168.1.100", "location_id": location_id}
    )
    pi_id = pi_response.json()["id"]
    
    # Update Pi
    response = test_client.put(
        f"/api/pis/{pi_id}",
        json={"hostname": "new-name"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["hostname"] == "new-name"


def test_delete_pi(test_client):
    """Test deleting a Pi."""
    # Create location and Pi
    location_response = test_client.post("/api/locations", json={"name": "Test"})
    location_id = location_response.json()["id"]
    
    pi_response = test_client.post(
        "/api/pis",
        json={"hostname": "to-delete", "ip_address": "192.168.1.100", "location_id": location_id}
    )
    pi_id = pi_response.json()["id"]
    
    # Delete Pi
    response = test_client.delete(f"/api/pis/{pi_id}")
    assert response.status_code == 204
    
    # Verify deleted
    response = test_client.get(f"/api/pis/{pi_id}")
    assert response.status_code == 404


# ============================================================================
# Service API Tests
# ============================================================================

def test_list_services_for_pi(test_client):
    """Test listing services for a Pi."""
    # Create location and Pi
    location_response = test_client.post("/api/locations", json={"name": "Test"})
    location_id = location_response.json()["id"]
    
    pi_response = test_client.post(
        "/api/pis",
        json={"hostname": "test-pi", "ip_address": "192.168.1.100", "location_id": location_id}
    )
    pi_id = pi_response.json()["id"]
    
    # List services (should be empty)
    response = test_client.get(f"/api/services/pi/{pi_id}")
    assert response.status_code == 200
    assert response.json() == []


def test_update_location_missing_fields(test_client):
    """Test updating location with partial data."""
    # Create location
    location = test_client.post(
        "/api/locations",
        json={"name": "Original Name", "description": "Original Desc"}
    ).json()
    
    # Update only name
    response = test_client.put(
        f"/api/locations/{location['id']}",
        json={"name": "Updated Name"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Name"
    assert data["description"] == "Original Desc"  # Should retain original


def test_create_pi_with_invalid_location(test_client):
    """Test creating Pi with nonexistent location fails."""
    response = test_client.post(
        "/api/pis",
        json={"hostname": "test-pi", "ip_address": "192.168.1.100", "location_id": 9999}
    )
    assert response.status_code == 400
    assert "Location" in response.json()["detail"]


def test_get_nonexistent_resources(test_client):
    """Test getting nonexistent resources returns 404."""
    assert test_client.get("/api/locations/9999").status_code == 404
    assert test_client.get("/api/pis/9999").status_code == 404
    assert test_client.get("/api/services/9999").status_code == 404


def test_update_location_not_found(test_client):
    """Test updating non-existent location returns 404."""
    response = test_client.put("/api/locations/9999", json={"name": "test"})
    assert response.status_code == 404


def test_delete_location_not_found(test_client):
    """Test deleting non-existent location returns 404."""
    response = test_client.delete("/api/locations/9999")
    assert response.status_code == 404


def test_create_pi_with_duplicate_mac(test_client):
    """Test creating Pi with duplicate MAC merges IPs."""
    location = test_client.post("/api/locations", json={"name": "Test"}).json()
    
    # Create first Pi
    pi1 = test_client.post(
        "/api/pis",
        json={"hostname": "pi1", "ip_address": "192.168.1.100", "mac_address": "AA:BB:CC:DD:EE:FF", "location_id": location["id"]}
    ).json()
    
    # Create second Pi with same MAC, different IP
    pi2_response = test_client.post(
        "/api/pis",
        json={"hostname": "pi2", "ip_address": "192.168.1.101", "mac_address": "AA:BB:CC:DD:EE:FF", "location_id": location["id"]}
    )
    
    assert pi2_response.status_code == 201
    pi2 = pi2_response.json()
    # Should return same Pi ID
    assert pi2["id"] == pi1["id"]
    # New IP should be added to additional_ips
    assert "192.168.1.101" in pi2.get("additional_ips", [])


def test_create_pi_with_duplicate_ip_fails(test_client):
    """Test creating Pi with duplicate IP fails."""
    location = test_client.post("/api/locations", json={"name": "Test"}).json()
    
    # Create first Pi
    test_client.post(
        "/api/pis",
        json={"hostname": "pi1", "ip_address": "192.168.1.100", "location_id": location["id"]}
    )
    
    # Try to create second Pi with same IP
    response = test_client.post(
        "/api/pis",
        json={"hostname": "pi2", "ip_address": "192.168.1.100", "location_id": location["id"]}
    )
    
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_update_pi_with_invalid_location_fails(test_client):
    """Test updating Pi with invalid location fails."""
    location = test_client.post("/api/locations", json={"name": "Test"}).json()
    pi = test_client.post(
        "/api/pis",
        json={"hostname": "pi1", "ip_address": "192.168.1.100", "location_id": location["id"]}
    ).json()
    
    response = test_client.put(
        f"/api/pis/{pi['id']}",
        json={"location_id": 9999}
    )
    
    assert response.status_code == 400
    assert "Location" in response.json()["detail"]


def test_filter_pis_by_online_status(test_client):
    """Test filtering Pis by online status."""
    location = test_client.post("/api/locations", json={"name": "Test"}).json()
    
    # Create Pi (default offline)
    test_client.post(
        "/api/pis",
        json={"hostname": "pi1", "ip_address": "192.168.1.100", "location_id": location["id"]}
    )
    
    # Filter for offline
    response = test_client.get("/api/pis?online_status=false")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    
    # Filter for online
    response = test_client.get("/api/pis?online_status=true")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 0


def test_update_pi_duplicate_ip_fails(test_client):
    """Test updating Pi to an existing IP fails."""
    location = test_client.post("/api/locations", json={"name": "Test"}).json()
    
    # Create two Pis
    pi1 = test_client.post(
        "/api/pis",
        json={"hostname": "pi1", "ip_address": "192.168.1.100", "location_id": location["id"]}
    ).json()
    
    pi2 = test_client.post(
        "/api/pis",
        json={"hostname": "pi2", "ip_address": "192.168.1.101", "location_id": location["id"]}
    ).json()
    
    # Try to update pi2 to pi1's IP
    response = test_client.put(
        f"/api/pis/{pi2['id']}",
        json={"ip_address": "192.168.1.100"}
    )
    
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_get_pi_not_found(test_client):
    """Test getting non-existent Pi returns 404."""
    response = test_client.get("/api/pis/9999")
    assert response.status_code == 404


def test_update_pi_not_found(test_client):
    """Test updating non-existent Pi returns 404."""
    response = test_client.put("/api/pis/9999", json={"hostname": "test"})
    assert response.status_code == 404


def test_delete_pi_not_found(test_client):
    """Test deleting non-existent Pi returns 404."""
    response = test_client.delete("/api/pis/9999")
    assert response.status_code == 404


def test_list_services_for_nonexistent_pi(test_client):
    """Test listing services for non-existent Pi returns 404."""
    response = test_client.get("/api/services/pi/9999")
    assert response.status_code == 404


def test_update_service_not_found(test_client):
    """Test updating non-existent service returns 404."""
    response = test_client.put("/api/services/9999", json={"status": "running"})
    assert response.status_code == 404


def test_delete_service_not_found(test_client):
    """Test deleting non-existent service returns 404."""
    response = test_client.delete("/api/services/9999")
    assert response.status_code == 404
