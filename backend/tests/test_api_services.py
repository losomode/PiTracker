"""Tests for services API endpoints."""

import pytest
from app.models import Service


def test_list_services_for_pi(test_client, test_pi, test_service):
    """Test listing services for a Pi."""
    response = test_client.get(f'/api/services/pi/{test_pi.id}')
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]['name'] == 'nginx'


def test_list_services_for_nonexistent_pi(test_client):
    """Test listing services for non-existent Pi."""
    response = test_client.get('/api/services/pi/999')
    
    assert response.status_code == 404


def test_get_service(test_client, test_service):
    """Test getting a service by ID."""
    response = test_client.get(f'/api/services/{test_service.id}')
    
    assert response.status_code == 200
    data = response.json()
    assert data['name'] == 'nginx'
    assert data['type'] == 'docker'


def test_get_service_not_found(test_client):
    """Test getting a non-existent service."""
    response = test_client.get('/api/services/999')
    
    assert response.status_code == 404


def test_update_service(test_client, test_service):
    """Test updating a service."""
    update_data = {
        'status': 'stopped'
    }
    
    response = test_client.put(f'/api/services/{test_service.id}', json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'stopped'


def test_update_service_not_found(test_client):
    """Test updating a non-existent service."""
    response = test_client.put('/api/services/999', json={'status': 'running'})
    
    assert response.status_code == 404


def test_delete_service(test_client, test_db, test_service):
    """Test deleting a service."""
    response = test_client.delete(f'/api/services/{test_service.id}')
    
    assert response.status_code == 204
    
    # Verify service is deleted
    deleted = test_db.query(Service).filter(Service.id == test_service.id).first()
    assert deleted is None


def test_delete_service_not_found(test_client):
    """Test deleting a non-existent service."""
    response = test_client.delete('/api/services/999')
    
    assert response.status_code == 404
