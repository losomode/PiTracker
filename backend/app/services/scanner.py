"""Scanner service for collecting Pi system information and services."""

import re
import json
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Dict, Any
from app.services.ssh_client import SSHClient
from app.services.use_case_detector import detect_use_cases

logger = logging.getLogger(__name__)


@dataclass
class SystemInfo:
    """System information data structure."""
    os_version: Optional[str] = None
    hardware_model: Optional[str] = None
    serial_number: Optional[str] = None  # CPU serial number (unique per device)
    uptime: Optional[int] = None  # seconds
    cpu_usage: Optional[float] = None  # percentage
    memory_usage: Optional[float] = None  # percentage
    disk_space_total: Optional[int] = None  # GB
    disk_space_used: Optional[int] = None  # GB
    temperature: Optional[float] = None  # Celsius


@dataclass
class DockerContainer:
    """Docker container data structure."""
    name: str
    image: str
    status: str
    start_time: Optional[datetime] = None
    ports: Optional[List[str]] = None
    auto_start: bool = False


@dataclass
class SystemdService:
    """Systemd service data structure."""
    name: str
    status: str
    enabled: bool = False


@dataclass
class ScanResult:
    """Complete scan result."""
    success: bool
    system_info: Optional[SystemInfo] = None
    docker_containers: List[DockerContainer] = None
    systemd_services: List[SystemdService] = None
    detected_uses: Optional[List[Dict]] = None
    error: Optional[str] = None

    def __post_init__(self):
        """Initialize empty lists."""
        if self.docker_containers is None:
            self.docker_containers = []
        if self.systemd_services is None:
            self.systemd_services = []


def get_system_info(ssh_client: SSHClient) -> SystemInfo:
    """
    Gather system information via SSH.
    
    Args:
        ssh_client: Connected SSH client
        
    Returns:
        SystemInfo object with collected data
    """
    info = SystemInfo()
    
    # OS version from /etc/os-release
    try:
        output, _, _ = ssh_client.execute_command("cat /etc/os-release")
        for line in output.split('\n'):
            if line.startswith('PRETTY_NAME='):
                info.os_version = line.split('=', 1)[1].strip('"')
                break
    except Exception:
        pass
    
    # Hardware model
    try:
        output, _, _ = ssh_client.execute_command("cat /proc/device-tree/model 2>/dev/null || cat /proc/cpuinfo | grep 'Model' | head -1")
        if output:
            # Remove null bytes and clean up
            model = output.replace('\x00', '').strip()
            if model:
                info.hardware_model = model
            elif 'Model' in output:
                # Parse from cpuinfo format
                info.hardware_model = output.split(':', 1)[1].strip()
    except Exception:
        pass
    
    # CPU Serial Number (unique per physical device)
    try:
        output, _, _ = ssh_client.execute_command("cat /proc/cpuinfo | grep Serial | cut -d ' ' -f 2")
        serial = output.strip()
        if serial and len(serial) > 0 and serial != '0000000000000000':
            info.serial_number = serial
            logger.info(f"Found CPU serial: {serial}")
    except Exception as e:
        logger.debug(f"Could not read serial number: {e}")
        pass
    
    # Uptime in seconds
    try:
        output, _, _ = ssh_client.execute_command("cat /proc/uptime")
        uptime_seconds = float(output.split()[0])
        info.uptime = int(uptime_seconds)
    except Exception:
        pass
    
    # CPU usage (1 second average using top)
    try:
        output, _, _ = ssh_client.execute_command("top -bn1 | grep 'Cpu(s)' || top -bn1 | grep '%Cpu'")
        # Parse: "Cpu(s):  5.2%us,  2.1%sy" or "%Cpu(s):  5.2 us"
        match = re.search(r'(\d+\.?\d*)\s*%?\s*us', output)
        if match:
            cpu_user = float(match.group(1))
            match_sys = re.search(r'(\d+\.?\d*)\s*%?\s*sy', output)
            cpu_sys = float(match_sys.group(1)) if match_sys else 0
            info.cpu_usage = round(cpu_user + cpu_sys, 2)
        else:
            # Alternative: parse "idle" and calculate usage
            match_idle = re.search(r'(\d+\.?\d*)\s*%?\s*id', output)
            if match_idle:
                idle = float(match_idle.group(1))
                info.cpu_usage = round(100.0 - idle, 2)
    except Exception:
        pass
    
    # Memory usage
    try:
        output, _, _ = ssh_client.execute_command("free -m")
        lines = output.split('\n')
        for line in lines:
            if line.startswith('Mem:'):
                parts = line.split()
                total = float(parts[1])
                used = float(parts[2])
                info.memory_usage = round((used / total) * 100, 2)
                break
    except Exception:
        pass
    
    # Disk usage (root filesystem)
    try:
        output, _, _ = ssh_client.execute_command("df -BG / | tail -1")
        parts = output.split()
        if len(parts) >= 5:
            # Format: Filesystem 1G-blocks Used Available Use% Mounted
            total = int(parts[1].replace('G', ''))
            used = int(parts[2].replace('G', ''))
            info.disk_space_total = total
            info.disk_space_used = used
    except Exception:
        pass
    
    # Temperature (try vcgencmd first, then thermal zone)
    try:
        output, _, _ = ssh_client.execute_command("vcgencmd measure_temp 2>/dev/null || cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null")
        if "temp=" in output:
            # vcgencmd format: temp=42.8'C
            temp_str = output.split('=')[1].split("'")[0]
            info.temperature = round(float(temp_str), 1)
        elif output.strip().isdigit():
            # thermal_zone format: millidegrees
            info.temperature = round(int(output.strip()) / 1000.0, 1)
    except Exception:
        pass
    
    return info


def get_docker_containers(ssh_client: SSHClient) -> List[DockerContainer]:
    """
    Scan for Docker containers via SSH.
    
    Args:
        ssh_client: Connected SSH client
        
    Returns:
        List of DockerContainer objects
        
    Raises:
        RuntimeError: If SSH connection is not established
    """
    containers = []
    
    try:
        # Check if Docker is installed
        logger.info("Checking for Docker installation...")
        ssh_client.execute_command("which docker")
        logger.info("Docker found, scanning containers...")
        
        # Get containers in JSON format
        output, _, _ = ssh_client.execute_command('docker ps -a --format "{{json .}}"')
        
        for line in output.strip().split('\n'):
            if not line:
                continue
            try:
                data = json.loads(line)
                
                # Parse status
                status_raw = data.get('Status', '').lower()
                if 'up' in status_raw:
                    status = 'running'
                elif 'exited' in status_raw:
                    status = 'stopped'
                else:
                    status = 'unknown'
                
                # Parse ports
                ports_str = data.get('Ports', '')
                ports = [p.strip() for p in ports_str.split(',') if p.strip()] if ports_str else None
                
                # Parse created time (approximate)
                created = data.get('CreatedAt', '')
                start_time = None
                if created:
                    try:
                        # Try to parse the timestamp
                        start_time = datetime.fromisoformat(created.split('.')[0])
                    except Exception:
                        pass
                
                container = DockerContainer(
                    name=data.get('Names', 'unknown'),
                    image=data.get('Image', 'unknown'),
                    status=status,
                    start_time=start_time,
                    ports=ports,
                    auto_start=False  # Docker doesn't easily expose restart policy via ps
                )
                containers.append(container)
                logger.info(f"Found Docker container: {container.name} ({container.image}) - {status}")
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse Docker container JSON: {e}")
                continue
    except RuntimeError as e:
        # SSH connection error - re-raise to fail the scan
        logger.error(f"SSH connection error while scanning Docker: {e}")
        raise
    except Exception as e:
        # Docker not installed or not accessible - this is OK
        logger.info(f"Docker not available: {e}")
        pass
    
    logger.info(f"Total Docker containers found: {len(containers)}")
    return containers


def get_systemd_services(ssh_client: SSHClient) -> List[SystemdService]:
    """
    Scan for systemd services via SSH.
    
    Args:
        ssh_client: Connected SSH client
        
    Returns:
        List of SystemdService objects
        
    Raises:
        RuntimeError: If SSH connection is not established
    """
    services = []
    
    try:
        # Get list of service units
        output, _, _ = ssh_client.execute_command("systemctl list-units --type=service --all --no-pager --no-legend")
        logger.info(f"Found {len(output.split(chr(10)))} total service lines")
        
        # Filter for user-relevant services (exclude system internals)
        exclude_prefixes = [
            'system-', 'user@', 'getty@', 'dbus-', 'systemd-',
            'kmod-', 'modprobe@', 'console-'
        ]
        
        for line in output.split('\n'):
            if not line.strip():
                continue
            
            parts = line.split()
            if len(parts) < 4:
                continue
            
            service_name = parts[0]
            
            # Log all services before filtering
            logger.debug(f"Found service: {service_name} - load: {parts[1]}, active: {parts[2]}")
            
            # Skip if service name matches exclude patterns
            if any(service_name.startswith(prefix) for prefix in exclude_prefixes):
                logger.debug(f"Filtered out: {service_name}")
                continue
            
            # Parse status (LOAD, ACTIVE, SUB columns)
            load_state = parts[1]
            active_state = parts[2]
            
            # Only include loaded services
            if load_state != 'loaded':
                continue
            
            # Map active state to our status
            if active_state == 'active':
                status = 'running'
            elif active_state == 'inactive':
                status = 'stopped'
            elif active_state == 'failed':
                status = 'failed'
            else:
                status = 'unknown'
            
            # Check if enabled
            enabled = False
            try:
                enable_output, _, _ = ssh_client.execute_command(f"systemctl is-enabled {service_name} 2>/dev/null")
                enabled = enable_output.strip() == 'enabled'
            except Exception:
                pass
            
            service = SystemdService(
                name=service_name,
                status=status,
                enabled=enabled
            )
            services.append(service)
            logger.info(f"Added service: {service_name} - status: {status}, enabled: {enabled}")
    except RuntimeError as e:
        # SSH connection error - re-raise to fail the scan
        logger.error(f"SSH connection error while scanning systemd services: {e}")
        raise
    except Exception as e:
        # Other errors - log but continue
        logger.error(f"Error scanning systemd services: {e}")
        pass
    
    logger.info(f"Total systemd services found: {len(services)}")
    return services


def scan_pi(
    hostname: str,
    ip_address: str,
    ssh_port: int,
    ssh_username: str,
    ssh_key_path: Optional[str] = None,
    ssh_password: Optional[str] = None,
    timeout: int = 30
) -> ScanResult:
    """
    Perform complete scan of a Raspberry Pi.
    
    Args:
        hostname: Pi hostname
        ip_address: Pi IP address
        ssh_port: SSH port
        ssh_username: SSH username
        ssh_key_path: Path to SSH private key (optional)
        ssh_password: SSH password (optional)
        timeout: SSH connection timeout
        
    Returns:
        ScanResult with collected data or error
    """
    logger.info(f"Creating SSH connection to {ip_address}:{ssh_port} as {ssh_username}")
    logger.debug(f"SSH config - key_path: {ssh_key_path}, has_password: {bool(ssh_password)}")
    
    try:
        with SSHClient(
            host=ip_address,
            port=ssh_port,
            username=ssh_username,
            key_path=ssh_key_path,
            password=ssh_password,
            timeout=timeout
        ) as ssh:
            logger.info(f"SSH connection established to {ip_address}")
            # Gather all information
            system_info = get_system_info(ssh)
            docker_containers = get_docker_containers(ssh)
            systemd_services = get_systemd_services(ssh)
            
            # Detect use cases
            logger.info(f"Detecting use cases for {hostname}")
            docker_dicts = [{'name': c.name, 'image': c.image, 'status': c.status, 'ports': c.ports} for c in docker_containers]
            systemd_dicts = [{'name': s.name, 'status': s.status} for s in systemd_services]
            detected_uses = detect_use_cases(systemd_dicts, docker_dicts)
            logger.info(f"Detected {len(detected_uses)} use case(s) for {hostname}")
            
            logger.info(f"Scan completed successfully for {hostname}")
            return ScanResult(
                success=True,
                system_info=system_info,
                docker_containers=docker_containers,
                systemd_services=systemd_services,
                detected_uses=detected_uses
            )
    except ConnectionError as e:
        error_msg = f"SSH connection failed: {str(e)}"
        logger.error(f"Scan failed for {hostname}: {error_msg}")
        return ScanResult(
            success=False,
            error=error_msg
        )
    except RuntimeError as e:
        # SSH connection issues
        error_msg = str(e)
        if "Not connected" in error_msg:
            error_msg = "SSH authentication failed. Please verify your SSH password or key is correct."
        logger.error(f"Scan failed for {hostname}: {error_msg}")
        return ScanResult(
            success=False,
            error=error_msg
        )
    except Exception as e:
        error_msg = f"Unexpected error: {type(e).__name__}: {str(e)}"
        logger.error(f"Scan failed for {hostname}: {error_msg}")
        return ScanResult(
            success=False,
            error=error_msg
        )
