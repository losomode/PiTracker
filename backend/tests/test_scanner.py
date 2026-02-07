"""Tests for scanner service."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from app.services.scanner import (
    SystemInfo,
    DockerContainer,
    SystemdService,
    ScanResult,
    get_system_info,
    get_docker_containers,
    get_systemd_services,
    scan_pi
)


class TestGetSystemInfo:
    """Tests for get_system_info function."""

    def test_get_system_info_complete(self):
        """Test getting complete system information."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = [
            ('PRETTY_NAME="Raspberry Pi OS (Debian 11)"\n', '', 0),  # os-release
            ('Raspberry Pi 4 Model B Rev 1.2\x00', '', 0),  # hardware model
            ('12345.67 98765.43\n', '', 0),  # uptime
            ('Cpu(s):  5.2%us,  2.1%sy,  0.0%ni, 91.7%id\n', '', 0),  # cpu
            ('              total        used        free\nMem:           3906        1234        2672\n', '', 0),  # memory
            ('Filesystem 30G 15G 14G 52% /\n', '', 0),  # disk
            ('temp=45.2\'C\n', '', 0),  # temperature
        ]
        
        info = get_system_info(mock_ssh)
        
        assert info.os_version == 'Raspberry Pi OS (Debian 11)'
        assert 'Raspberry Pi 4' in info.hardware_model
        assert info.uptime == 12345
        assert info.cpu_usage == 7.3  # 5.2 + 2.1
        assert info.memory_usage == 31.59  # (1234/3906)*100
        assert info.disk_space_total == 30
        assert info.disk_space_used == 15
        assert info.temperature == 45.2

    def test_get_system_info_partial(self):
        """Test getting system info with some commands failing."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = [
            Exception("Command failed"),  # os-release fails
            ('Raspberry Pi 3 Model B\n', '', 0),  # hardware works
            ('', '', 1),  # uptime fails
            ('', '', 1),  # cpu fails
            ('', '', 1),  # memory fails
            ('', '', 1),  # disk fails
            ('', '', 1),  # temp fails
        ]
        
        info = get_system_info(mock_ssh)
        
        assert info.os_version is None
        assert 'Raspberry Pi 3' in info.hardware_model
        assert info.uptime is None
        assert info.cpu_usage is None
        assert info.memory_usage is None
        assert info.disk_space_total is None
        assert info.temperature is None

    def test_get_system_info_alternative_temp_format(self):
        """Test temperature parsing from thermal zone (millidegrees)."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = [
            ('', '', 1),  # os-release
            ('', '', 1),  # hardware
            ('', '', 1),  # uptime  
            ('', '', 1),  # cpu
            ('', '', 1),  # memory
            ('', '', 1),  # disk
            ('52500\n', '', 0),  # temperature in millidegrees
        ]
        
        info = get_system_info(mock_ssh)
        
        assert info.temperature == 52.5

    def test_get_system_info_all_commands_fail(self):
        """Test system info when all commands fail."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = Exception("All fail")
        
        info = get_system_info(mock_ssh)
        
        # All fields should be None/default
        assert info.os_version is None
        assert info.hardware_model is None
        assert info.uptime is None
        assert info.cpu_usage is None


class TestGetDockerContainers:
    """Tests for get_docker_containers function."""

    def test_get_docker_containers_success(self):
        """Test getting Docker containers successfully."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = [
            ('docker\n', '', 0),  # which docker
            ('{"Names":"pihole","Image":"pihole/pihole:latest","Status":"Up 2 days","Ports":"53/tcp, 80/tcp","CreatedAt":"2024-01-01T10:00:00"}\n'
             '{"Names":"nginx","Image":"nginx:alpine","Status":"Exited (0) 1 hour ago","Ports":"","CreatedAt":"2024-01-01T11:00:00"}\n', '', 0),
        ]
        
        containers = get_docker_containers(mock_ssh)
        
        assert len(containers) == 2
        assert containers[0].name == 'pihole'
        assert containers[0].image == 'pihole/pihole:latest'
        assert containers[0].status == 'running'
        assert '53/tcp' in containers[0].ports
        assert containers[1].name == 'nginx'
        assert containers[1].status == 'stopped'

    def test_get_docker_containers_not_installed(self):
        """Test when Docker is not installed."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = Exception("which: command not found")
        
        containers = get_docker_containers(mock_ssh)
        
        assert len(containers) == 0

    def test_get_docker_containers_no_containers(self):
        """Test when Docker is installed but no containers exist."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = [
            ('docker\n', '', 0),  # which docker
            ('', '', 0),  # empty container list
        ]
        
        containers = get_docker_containers(mock_ssh)
        
        assert len(containers) == 0

    def test_get_docker_containers_malformed_json(self):
        """Test handling malformed JSON from Docker."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = [
            ('docker\n', '', 0),
            ('{"Names":"valid"}\n{invalid json}\n{"Names":"also_valid"}\n', '', 0),
        ]
        
        containers = get_docker_containers(mock_ssh)
        
        # Should skip malformed line but parse valid ones
        assert len(containers) == 2


class TestGetSystemdServices:
    """Tests for get_systemd_services function."""

    def test_get_systemd_services_success(self):
        """Test getting systemd services successfully."""
        mock_ssh = Mock()
        
        # Mock systemctl list-units output
        systemctl_output = """nginx.service                loaded active running A high performance web server
pihole-FTL.service          loaded active running Pi-hole FTL
docker.service              loaded active running Docker Application Container Engine
ssh.service                 loaded active running OpenBSD Secure Shell server
systemd-journald.service    loaded active running Journal Service
"""
        
        # Return values for execute_command calls
        # First call: systemctl list-units
        # Then: is-enabled checks for each service (except filtered ones)
        mock_ssh.execute_command.side_effect = [
            (systemctl_output, '', 0),
            ('enabled\n', '', 0),  # nginx enabled
            ('enabled\n', '', 0),  # pihole enabled
            ('enabled\n', '', 0),  # docker enabled
            ('disabled\n', '', 0),  # ssh disabled
        ]
        
        services = get_systemd_services(mock_ssh)
        
        # Should have 4 services (systemd-journald is filtered)
        assert len(services) == 4
        assert any(s.name == 'nginx.service' for s in services)
        assert any(s.name == 'pihole-FTL.service' for s in services)
        assert any(s.name == 'docker.service' for s in services)
        assert any(s.name == 'ssh.service' for s in services)
        
        # Check nginx details
        nginx = next(s for s in services if s.name == 'nginx.service')
        assert nginx.status == 'running'
        assert nginx.enabled is True

    def test_get_systemd_services_filters_system_services(self):
        """Test that system services are filtered out."""
        mock_ssh = Mock()
        
        systemctl_output = """user@1000.service           loaded active running User Manager for UID 1000
getty@tty1.service          loaded active running Getty on tty1
systemd-udevd.service       loaded active running udev Kernel Device Manager
nginx.service               loaded active running nginx
"""
        
        mock_ssh.execute_command.side_effect = [
            (systemctl_output, '', 0),
            ('enabled\n', '', 0),  # nginx
        ]
        
        services = get_systemd_services(mock_ssh)
        
        # Only nginx should be included
        assert len(services) == 1
        assert services[0].name == 'nginx.service'

    def test_get_systemd_services_different_states(self):
        """Test services with different states."""
        mock_ssh = Mock()
        
        systemctl_output = """active.service    loaded active   running Active Service
inactive.service  loaded inactive dead    Inactive Service
failed.service    loaded failed   failed  Failed Service
"""
        
        mock_ssh.execute_command.side_effect = [
            (systemctl_output, '', 0),
            ('enabled\n', '', 0),  # active
            ('enabled\n', '', 0),  # inactive
            ('enabled\n', '', 0),  # failed
        ]
        
        services = get_systemd_services(mock_ssh)
        
        assert len(services) == 3
        assert services[0].status == 'running'
        assert services[1].status == 'stopped'
        assert services[2].status == 'failed'

    def test_get_systemd_services_ssh_error(self):
        """Test that SSH connection errors are re-raised."""
        mock_ssh = Mock()
        mock_ssh.execute_command.side_effect = RuntimeError("Connection lost")
        
        with pytest.raises(RuntimeError):
            get_systemd_services(mock_ssh)


class TestScanPi:
    """Tests for scan_pi function."""

    @patch('app.services.scanner.SSHClient')
    @patch('app.services.scanner.get_system_info')
    @patch('app.services.scanner.get_docker_containers')
    @patch('app.services.scanner.get_systemd_services')
    @patch('app.services.scanner.detect_use_cases')
    def test_scan_pi_success(self, mock_detect, mock_services, mock_docker, mock_info, mock_ssh_class):
        """Test successful Pi scan."""
        # Mock SSH context manager
        mock_ssh = Mock()
        mock_ssh_class.return_value.__enter__.return_value = mock_ssh
        mock_ssh_class.return_value.__exit__.return_value = False
        
        # Mock return values
        mock_info.return_value = SystemInfo(os_version='Raspberry Pi OS')
        mock_docker.return_value = [
            DockerContainer(name='test', image='test:latest', status='running')
        ]
        mock_services.return_value = [
            SystemdService(name='nginx.service', status='running', enabled=True)
        ]
        mock_detect.return_value = [{'name': 'Nginx', 'confidence': 0.8}]
        
        result = scan_pi(
            hostname='test-pi',
            ip_address='192.168.1.100',
            ssh_port=22,
            ssh_username='pi',
            ssh_password='raspberry'
        )
        
        assert result.success is True
        assert result.system_info is not None
        assert len(result.docker_containers) == 1
        assert len(result.systemd_services) == 1
        assert len(result.detected_uses) == 1
        assert result.error is None

    @patch('app.services.scanner.SSHClient')
    def test_scan_pi_connection_error(self, mock_ssh_class):
        """Test scan with SSH connection error."""
        mock_ssh_class.return_value.__enter__.side_effect = ConnectionError("Connection refused")
        
        result = scan_pi(
            hostname='test-pi',
            ip_address='192.168.1.100',
            ssh_port=22,
            ssh_username='pi',
            ssh_password='wrong'
        )
        
        assert result.success is False
        assert result.error is not None
        assert 'SSH connection failed' in result.error

    @patch('app.services.scanner.SSHClient')
    @patch('app.services.scanner.get_system_info')
    def test_scan_pi_partial_failure(self, mock_info, mock_ssh_class):
        """Test scan with some components failing."""
        mock_ssh = Mock()
        mock_ssh_class.return_value.__enter__.return_value = mock_ssh
        mock_ssh_class.return_value.__exit__.return_value = False
        
        # system_info succeeds
        mock_info.return_value = SystemInfo(os_version='Raspberry Pi OS')
        
        # But other operations fail during context
        with patch('app.services.scanner.get_docker_containers', side_effect=Exception("Docker error")):
            result = scan_pi(
                hostname='test-pi',
                ip_address='192.168.1.100',
                ssh_port=22,
                ssh_username='pi'
            )
        
        # Should still return error
        assert result.success is False


class TestDataClasses:
    """Tests for data classes."""

    def test_system_info_creation(self):
        """Test SystemInfo dataclass creation."""
        info = SystemInfo(
            os_version='Raspberry Pi OS',
            hardware_model='Pi 4 Model B',
            uptime=12345,
            cpu_usage=25.5,
            memory_usage=50.0,
            disk_space_total=32,
            disk_space_used=16,
            temperature=45.2
        )
        
        assert info.os_version == 'Raspberry Pi OS'
        assert info.uptime == 12345
        assert info.temperature == 45.2

    def test_docker_container_creation(self):
        """Test DockerContainer dataclass creation."""
        container = DockerContainer(
            name='nginx',
            image='nginx:alpine',
            status='running',
            ports=['80/tcp', '443/tcp'],
            auto_start=True
        )
        
        assert container.name == 'nginx'
        assert len(container.ports) == 2

    def test_systemd_service_creation(self):
        """Test SystemdService dataclass creation."""
        service = SystemdService(
            name='nginx.service',
            status='running',
            enabled=True
        )
        
        assert service.name == 'nginx.service'
        assert service.enabled is True

    def test_scan_result_post_init(self):
        """Test ScanResult post_init initializes empty lists."""
        result = ScanResult(success=True)
        
        assert result.docker_containers == []
        assert result.systemd_services == []
        assert result.success is True

    def test_scan_result_with_data(self):
        """Test ScanResult with actual data."""
        info = SystemInfo(os_version='Raspberry Pi OS')
        containers = [DockerContainer(name='test', image='test:latest', status='running')]
        services = [SystemdService(name='nginx.service', status='running')]
        
        result = ScanResult(
            success=True,
            system_info=info,
            docker_containers=containers,
            systemd_services=services
        )
        
        assert result.success is True
        assert result.system_info.os_version == 'Raspberry Pi OS'
        assert len(result.docker_containers) == 1
        assert len(result.systemd_services) == 1
