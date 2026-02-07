"""Tests for network discovery service."""

import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess
from app.services.discovery import (
    DiscoveredDevice,
    RPI_MAC_PREFIXES,
    MDNSDiscovery,
    discover_mdns,
    discover_nmap,
    discover_arp,
    discover_all
)


class TestDiscoveredDevice:
    """Tests for DiscoveredDevice dataclass."""

    def test_device_creation(self):
        """Test creating a discovered device."""
        device = DiscoveredDevice(
            hostname='raspberrypi',
            ip_address='192.168.1.100',
            mac_address='B8:27:EB:12:34:56',
            discovery_method='nmap'
        )
        
        assert device.hostname == 'raspberrypi'
        assert device.ip_address == '192.168.1.100'
        assert device.mac_address == 'B8:27:EB:12:34:56'
        assert device.discovery_method == 'nmap'

    def test_device_hashable(self):
        """Test device can be hashed for deduplication."""
        device = DiscoveredDevice(
            ip_address='192.168.1.100',
            mac_address='B8:27:EB:12:34:56'
        )
        
        # Should be able to add to set
        devices = {device}
        assert len(devices) == 1

    def test_device_equality_by_ip(self):
        """Test devices are equal if they have same IP."""
        device1 = DiscoveredDevice(ip_address='192.168.1.100')
        device2 = DiscoveredDevice(ip_address='192.168.1.100')
        
        assert device1 == device2

    def test_device_equality_by_mac(self):
        """Test devices are equal if they have same MAC."""
        device1 = DiscoveredDevice(mac_address='B8:27:EB:12:34:56')
        device2 = DiscoveredDevice(mac_address='B8:27:EB:12:34:56')
        
        assert device1 == device2

    def test_device_inequality(self):
        """Test devices with different IP/MAC are not equal."""
        device1 = DiscoveredDevice(ip_address='192.168.1.100')
        device2 = DiscoveredDevice(ip_address='192.168.1.101')
        
        assert device1 != device2


class TestMDNSDiscovery:
    """Tests for MDNSDiscovery listener."""

    def test_mdns_listener_init(self):
        """Test MDNS listener initialization."""
        listener = MDNSDiscovery()
        
        assert listener.discovered == []
        assert listener.seen_ips == set()

    @patch('socket.inet_ntoa')
    def test_add_service_raspberry_pi(self, mock_inet):
        """Test adding a service that looks like a Raspberry Pi."""
        mock_inet.return_value = '192.168.1.100'
        
        listener = MDNSDiscovery()
        
        # Mock service info
        mock_info = Mock()
        mock_info.server = 'raspberrypi.local.'
        mock_info.addresses = [b'\xc0\xa8\x01\x64']  # 192.168.1.100
        
        mock_zc = Mock()
        mock_zc.get_service_info.return_value = mock_info
        
        listener.add_service(mock_zc, '_ssh._tcp.local.', 'test')
        
        assert len(listener.discovered) == 1
        assert listener.discovered[0].hostname == 'raspberrypi.local'
        assert listener.discovered[0].ip_address == '192.168.1.100'
        assert listener.discovered[0].discovery_method == 'mDNS'

    @patch('socket.inet_ntoa')
    def test_add_service_non_pi(self, mock_inet):
        """Test adding a service that doesn't look like a Pi."""
        mock_inet.return_value = '192.168.1.200'
        
        listener = MDNSDiscovery()
        
        mock_info = Mock()
        mock_info.server = 'macbook.local.'
        mock_info.addresses = [b'\xc0\xa8\x01\xc8']
        
        mock_zc = Mock()
        mock_zc.get_service_info.return_value = mock_info
        
        listener.add_service(mock_zc, '_ssh._tcp.local.', 'test')
        
        # Should be filtered out
        assert len(listener.discovered) == 0

    def test_add_service_no_info(self):
        """Test adding service when get_service_info returns None."""
        listener = MDNSDiscovery()
        
        mock_zc = Mock()
        mock_zc.get_service_info.return_value = None
        
        listener.add_service(mock_zc, '_ssh._tcp.local.', 'test')
        
        assert len(listener.discovered) == 0


class TestDiscoverMDNS:
    """Tests for discover_mdns function."""

    @patch('app.services.discovery.ServiceBrowser')
    @patch('app.services.discovery.Zeroconf')
    @patch('time.sleep')
    def test_discover_mdns_success(self, mock_sleep, mock_zeroconf_class, mock_browser_class):
        """Test mDNS discovery successfully finds devices."""
        mock_zc = Mock()
        mock_zeroconf_class.return_value = mock_zc
        
        # Mock listener with pre-populated devices
        with patch('app.services.discovery.MDNSDiscovery') as mock_listener_class:
            mock_listener = Mock()
            mock_listener.discovered = [
                DiscoveredDevice(hostname='pi1', ip_address='192.168.1.100', discovery_method='mDNS')
            ]
            mock_listener_class.return_value = mock_listener
            
            devices = discover_mdns(timeout=5)
            
            assert len(devices) == 1
            assert devices[0].hostname == 'pi1'
            mock_zc.close.assert_called_once()

    @patch('app.services.discovery.Zeroconf')
    def test_discover_mdns_exception(self, mock_zeroconf_class):
        """Test mDNS discovery handles exceptions."""
        mock_zeroconf_class.side_effect = Exception("Network error")
        
        devices = discover_mdns()
        
        assert devices == []


class TestDiscoverNmap:
    """Tests for discover_nmap function."""

    @patch('subprocess.run')
    def test_discover_nmap_success(self, mock_run):
        """Test nmap discovery finds Raspberry Pis."""
        # Mock 'which nmap' check
        mock_run.side_effect = [
            Mock(returncode=0, stdout='/usr/bin/nmap'),  # which nmap
            Mock(returncode=0, stdout='''
Nmap scan report for raspberrypi (192.168.1.100)
Host is up (0.0010s latency).
MAC Address: B8:27:EB:12:34:56 (Raspberry Pi Foundation)

Nmap scan report for 192.168.1.101
Host is up (0.0020s latency).
MAC Address: DC:A6:32:AB:CD:EF (Raspberry Pi Foundation)

Nmap scan report for laptop (192.168.1.200)
Host is up (0.0015s latency).
MAC Address: AA:BB:CC:DD:EE:FF (Unknown)
''')
        ]
        
        devices = discover_nmap('192.168.1.0/24')
        
        assert len(devices) == 2
        assert devices[0].ip_address == '192.168.1.100'
        assert devices[0].mac_address == 'B8:27:EB:12:34:56'
        assert devices[1].ip_address == '192.168.1.101'

    @patch('subprocess.run')
    def test_discover_nmap_not_installed(self, mock_run):
        """Test nmap discovery when nmap is not installed."""
        mock_run.return_value = Mock(returncode=1)
        
        devices = discover_nmap()
        
        assert devices == []

    @patch('subprocess.run')
    def test_discover_nmap_scan_fails(self, mock_run):
        """Test nmap discovery when scan fails."""
        mock_run.side_effect = [
            Mock(returncode=0),  # which nmap succeeds
            Mock(returncode=1, stdout='')  # nmap scan fails
        ]
        
        devices = discover_nmap()
        
        assert devices == []

    @patch('subprocess.run')
    def test_discover_nmap_timeout(self, mock_run):
        """Test nmap discovery handles timeout."""
        mock_run.side_effect = [
            Mock(returncode=0),  # which succeeds
            subprocess.TimeoutExpired('nmap', 60)
        ]
        
        devices = discover_nmap()
        
        assert devices == []

    @patch('subprocess.run')
    def test_discover_nmap_exception(self, mock_run):
        """Test nmap discovery handles exceptions."""
        mock_run.side_effect = Exception("Unexpected error")
        
        devices = discover_nmap()
        
        assert devices == []


class TestDiscoverARP:
    """Tests for discover_arp function."""

    @patch('subprocess.run')
    def test_discover_arp_success(self, mock_run):
        """Test ARP discovery finds Raspberry Pis."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout='''
? (192.168.1.100) at b8:27:eb:12:34:56 on en0 ifscope [ethernet]
raspberrypi (192.168.1.101) at dc:a6:32:ab:cd:ef on en0 ifscope [ethernet]
laptop (192.168.1.200) at aa:bb:cc:dd:ee:ff on en0 ifscope [ethernet]
'''
        )
        
        devices = discover_arp()
        
        assert len(devices) == 2
        assert devices[0].ip_address == '192.168.1.100'
        assert devices[0].mac_address == 'B8:27:EB:12:34:56'
        assert devices[1].hostname == 'raspberrypi'
        assert devices[1].ip_address == '192.168.1.101'

    @patch('subprocess.run')
    def test_discover_arp_no_pi_macs(self, mock_run):
        """Test ARP discovery filters out non-Pi MACs."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout='''
laptop (192.168.1.200) at aa:bb:cc:dd:ee:ff on en0 ifscope [ethernet]
phone (192.168.1.201) at 11:22:33:44:55:66 on en0 ifscope [ethernet]
'''
        )
        
        devices = discover_arp()
        
        assert len(devices) == 0

    @patch('subprocess.run')
    def test_discover_arp_command_fails(self, mock_run):
        """Test ARP discovery when command fails."""
        mock_run.return_value = Mock(returncode=1, stdout='')
        
        devices = discover_arp()
        
        assert devices == []

    @patch('subprocess.run')
    def test_discover_arp_exception(self, mock_run):
        """Test ARP discovery handles exceptions."""
        mock_run.side_effect = Exception("Command failed")
        
        devices = discover_arp()
        
        assert devices == []


class TestDiscoveredDeviceHashability:
    """Tests for DiscoveredDevice hashability."""

    def test_device_can_be_hashed(self):
        """Test that devices can be hashed."""
        device = DiscoveredDevice(ip_address='192.168.1.100', mac_address='B8:27:EB:12:34:56')
        # Should not raise
        hash_value = hash(device)
        assert isinstance(hash_value, int)

    def test_devices_can_be_used_in_set(self):
        """Test that devices can be used in sets."""
        device1 = DiscoveredDevice(ip_address='192.168.1.100')
        device2 = DiscoveredDevice(ip_address='192.168.1.100')
        device_set = {device1, device2}
        # Equal devices should deduplicate in set
        assert len(device_set) == 1


class TestDiscoverAll:
    """Tests for discover_all function."""

    @patch('app.services.discovery.discover_nmap')
    @patch('app.services.discovery.discover_arp')
    @patch('app.services.discovery.discover_mdns')
    def test_discover_all_combines_results(self, mock_mdns, mock_arp, mock_nmap):
        """Test discover_all combines results from all methods."""
        mock_mdns.return_value = [
            DiscoveredDevice(hostname='pi1', ip_address='192.168.1.100', discovery_method='mDNS')
        ]
        mock_arp.return_value = [
            DiscoveredDevice(ip_address='192.168.1.100', mac_address='B8:27:EB:12:34:56', discovery_method='ARP')
        ]
        mock_nmap.return_value = [
            DiscoveredDevice(ip_address='192.168.1.101', mac_address='DC:A6:32:AB:CD:EF', discovery_method='nmap')
        ]
        
        devices = discover_all('192.168.1.0/24', timeout=5)
        
        # Should have 2 unique devices (pi1 deduplicated by IP)
        assert len(devices) == 2
        
        # First device should have enriched data (hostname from mDNS + MAC from ARP)
        device1 = next(d for d in devices if d.ip_address == '192.168.1.100')
        assert device1.hostname == 'pi1'
        assert device1.mac_address == 'B8:27:EB:12:34:56'

    @patch('app.services.discovery.discover_nmap')
    @patch('app.services.discovery.discover_arp')
    @patch('app.services.discovery.discover_mdns')
    def test_discover_all_deduplicates_by_mac(self, mock_mdns, mock_arp, mock_nmap):
        """Test discover_all deduplicates devices by MAC address."""
        mock_mdns.return_value = []
        mock_arp.return_value = [
            DiscoveredDevice(ip_address='192.168.1.100', mac_address='B8:27:EB:12:34:56', discovery_method='ARP')
        ]
        mock_nmap.return_value = [
            DiscoveredDevice(ip_address='192.168.1.105', mac_address='B8:27:EB:12:34:56', discovery_method='nmap')
        ]
        
        devices = discover_all()
        
        # Should only have 1 device despite different IPs (same MAC)
        assert len(devices) == 1
        # Should track the second IP in additional_ips
        assert devices[0].ip_address == '192.168.1.100'
        assert '192.168.1.105' in devices[0].additional_ips

    @patch('app.services.discovery.discover_nmap')
    @patch('app.services.discovery.discover_arp')
    @patch('app.services.discovery.discover_mdns')
    def test_discover_all_empty_results(self, mock_mdns, mock_arp, mock_nmap):
        """Test discover_all when no devices found."""
        mock_mdns.return_value = []
        mock_arp.return_value = []
        mock_nmap.return_value = []
        
        devices = discover_all()
        
        assert len(devices) == 0

    @patch('app.services.discovery.discover_nmap')
    @patch('app.services.discovery.discover_arp')
    @patch('app.services.discovery.discover_mdns')
    def test_discover_all_enriches_hostname(self, mock_mdns, mock_arp, mock_nmap):
        """Test discover_all enriches missing hostnames."""
        mock_mdns.return_value = [
            DiscoveredDevice(hostname='raspberrypi', ip_address='192.168.1.100', discovery_method='mDNS')
        ]
        mock_arp.return_value = [
            DiscoveredDevice(ip_address='192.168.1.100', discovery_method='ARP')  # No hostname
        ]
        mock_nmap.return_value = []
        
        devices = discover_all()
        
        assert len(devices) == 1
        assert devices[0].hostname == 'raspberrypi'


class TestRPIMACPrefixes:
    """Tests for Raspberry Pi MAC prefix list."""

    def test_mac_prefixes_exist(self):
        """Test that MAC prefix list is populated."""
        assert len(RPI_MAC_PREFIXES) > 0

    def test_mac_prefixes_format(self):
        """Test MAC prefixes are in correct format."""
        for prefix in RPI_MAC_PREFIXES:
            # Should be format XX:XX:XX
            parts = prefix.split(':')
            assert len(parts) == 3
            for part in parts:
                assert len(part) == 2
                assert all(c in '0123456789ABCDEF' for c in part.upper())

    def test_common_pi_mac_prefixes_included(self):
        """Test that common Pi MAC prefixes are included."""
        assert 'B8:27:EB' in RPI_MAC_PREFIXES  # Classic Pi
        assert 'DC:A6:32' in RPI_MAC_PREFIXES  # Pi 4
        assert 'E4:5F:01' in RPI_MAC_PREFIXES  # Newer Pi 4
