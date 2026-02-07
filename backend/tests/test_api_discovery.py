"""Tests for discovery API endpoints."""

import pytest
from unittest.mock import patch
from app.services.discovery import DiscoveredDevice
from app.models import Location


class TestDiscoverPisEndpoint:
    """Tests for POST /api/discovery endpoint."""

    @patch('app.api.discovery.discover_all')
    def test_discover_basic(self, mock_discover, test_client):
        """Test basic discovery endpoint."""
        mock_devices = [
            DiscoveredDevice(
                hostname='raspberrypi',
                ip_address='192.168.1.100',
                mac_address='B8:27:EB:12:34:56',
                discovery_method='mDNS'
            )
        ]
        mock_discover.return_value = mock_devices

        response = test_client.post('/api/discover', json={
            'subnet': '192.168.1.0/24',
            'timeout': 5
        })

        assert response.status_code == 200
        data = response.json()
        assert data['total_found'] == 1
        assert len(data['devices']) == 1
        assert data['devices'][0]['ip_address'] == '192.168.1.100'
        assert data['devices'][0]['mac_address'] == 'B8:27:EB:12:34:56'

    @patch('app.api.discovery.discover_all')
    def test_discover_default_params(self, mock_discover, test_client):
        """Test discovery with default parameters."""
        mock_discover.return_value = []

        response = test_client.post('/api/discover', json={})

        assert response.status_code == 200
        mock_discover.assert_called_once_with(subnet='192.168.1.0/24', timeout=5)

    @patch('app.api.discovery.discover_all')
    def test_discover_custom_subnet(self, mock_discover, test_client):
        """Test discovery with custom subnet."""
        mock_discover.return_value = []

        response = test_client.post('/api/discover', json={
            'subnet': '10.0.0.0/24',
            'timeout': 10
        })

        assert response.status_code == 200
        mock_discover.assert_called_once_with(subnet='10.0.0.0/24', timeout=10)

    @patch('app.api.discovery.discover_all')
    def test_discover_multiple_devices(self, mock_discover, test_client):
        """Test discovery returning multiple devices."""
        mock_devices = [
            DiscoveredDevice(
                hostname='pi1',
                ip_address='192.168.1.100',
                mac_address='B8:27:EB:11:11:11',
                discovery_method='mDNS'
            ),
            DiscoveredDevice(
                hostname='pi2',
                ip_address='192.168.1.101',
                mac_address='B8:27:EB:22:22:22',
                discovery_method='nmap'
            ),
            DiscoveredDevice(
                hostname=None,
                ip_address='192.168.1.102',
                mac_address='DC:A6:32:33:33:33',
                discovery_method='ARP'
            )
        ]
        mock_discover.return_value = mock_devices

        response = test_client.post('/api/discover', json={})

        assert response.status_code == 200
        data = response.json()
        assert data['total_found'] == 3
        assert len(data['devices']) == 3

    @patch('app.api.discovery.discover_all')
    def test_discover_no_devices(self, mock_discover, test_client):
        """Test discovery when no devices found."""
        mock_discover.return_value = []

        response = test_client.post('/api/discover', json={})

        assert response.status_code == 200
        data = response.json()
        assert data['total_found'] == 0
        assert data['devices'] == []

    @patch('app.api.discovery.discover_all')
    def test_discover_error(self, mock_discover, test_client):
        """Test discovery endpoint error handling."""
        mock_discover.side_effect = Exception("Network error")

        response = test_client.post('/api/discover', json={})

        assert response.status_code == 500
        assert 'Discovery failed' in response.json()['detail']


class TestDiscoverStreamEndpoint:
    """Tests for GET /api/discovery/stream endpoint."""

    @patch('app.api.discovery.discover_all_streaming')
    def test_stream_basic(self, mock_streaming, test_client):
        """Test basic streaming endpoint."""
        async def mock_generator():
            yield {'type': 'phase', 'phase': 'mdns', 'message': 'Starting mDNS...'}
            yield {'type': 'complete', 'total': 1, 'devices': []}

        mock_streaming.return_value = mock_generator()

        response = test_client.get('/api/discover/stream')

        assert response.status_code == 200
        assert response.headers['content-type'] == 'text/event-stream; charset=utf-8'

    @patch('app.api.discovery.discover_all_streaming')
    def test_stream_custom_params(self, mock_streaming, test_client):
        """Test streaming with custom parameters."""
        async def mock_generator():
            yield {'type': 'complete', 'total': 0}

        mock_streaming.return_value = mock_generator()

        response = test_client.get('/api/discover/stream?subnet=10.0.0.0/24&timeout=10')

        assert response.status_code == 200
        # Verify the streaming generator was called with correct params
        mock_streaming.assert_called_once_with(subnet='10.0.0.0/24', timeout=10)

    @patch('app.api.discovery.discover_all_streaming')
    def test_stream_error_handling(self, mock_streaming, test_client):
        """Test streaming endpoint error handling."""
        async def mock_generator():
            raise Exception("Streaming error")

        mock_streaming.return_value = mock_generator()

        response = test_client.get('/api/discover/stream')

        assert response.status_code == 200  # SSE always returns 200, errors in stream


class TestDiscoverByLocationsStreamEndpoint:
    """Tests for GET /api/discovery/stream/locations endpoint."""

    @patch('app.api.discovery.discover_all_streaming')
    def test_stream_locations_all(self, mock_streaming, test_client, test_db):
        """Test streaming discovery for all locations."""
        # Create test locations
        location1 = Location(name='Office', subnet='192.168.1.0/24')
        location2 = Location(name='Lab', subnet='10.0.0.0/24')
        test_db.add_all([location1, location2])
        test_db.commit()

        async def mock_generator():
            yield {'type': 'complete', 'total': 1, 'devices': []}

        mock_streaming.return_value = mock_generator()

        response = test_client.get('/api/discover/stream/locations?location_ids=all')

        assert response.status_code == 200
        assert response.headers['content-type'] == 'text/event-stream; charset=utf-8'

    @patch('app.api.discovery.discover_all_streaming')
    def test_stream_locations_specific(self, mock_streaming, test_client, test_db):
        """Test streaming discovery for specific locations."""
        # Create test locations
        location1 = Location(name='Office', subnet='192.168.1.0/24')
        location2 = Location(name='Lab', subnet='10.0.0.0/24')
        location3 = Location(name='Home', subnet='192.168.2.0/24')
        test_db.add_all([location1, location2, location3])
        test_db.commit()

        async def mock_generator():
            yield {'type': 'complete', 'total': 0, 'devices': []}

        mock_streaming.return_value = mock_generator()

        response = test_client.get(f'/api/discover/stream/locations?location_ids={location1.id},{location2.id}')

        assert response.status_code == 200

    def test_stream_locations_no_subnets(self, test_client, test_db):
        """Test streaming when no locations have subnets."""
        # Create location without subnet
        location = Location(name='Office')
        test_db.add(location)
        test_db.commit()

        response = test_client.get('/api/discover/stream/locations?location_ids=all')

        assert response.status_code == 200  # SSE returns 200 even for errors

    def test_stream_locations_invalid_ids(self, test_client):
        """Test streaming with invalid location IDs."""
        response = test_client.get('/api/discover/stream/locations?location_ids=999,1000')

        assert response.status_code == 200  # SSE returns 200, error in stream
