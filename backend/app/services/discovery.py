"""Network discovery service for finding Raspberry Pis."""

from typing import List, Dict, Optional, Set
from dataclasses import dataclass, field
import subprocess
import re
import socket
import logging
from zeroconf import Zeroconf, ServiceBrowser, ServiceListener
import time

logger = logging.getLogger(__name__)


@dataclass
class DiscoveredDevice:
    """Represents a discovered device on the network."""
    hostname: Optional[str] = None
    ip_address: Optional[str] = None
    mac_address: Optional[str] = None
    discovery_method: str = ""
    additional_ips: List[str] = field(default_factory=list)
    
    def __hash__(self):
        """Make hashable for deduplication."""
        return hash((self.ip_address, self.mac_address))
    
    def __eq__(self, other):
        """Equality based on IP and MAC."""
        if not isinstance(other, DiscoveredDevice):
            return False
        # Equal if they share a non-None MAC, or share a non-None IP
        if self.mac_address and other.mac_address:
            return self.mac_address == other.mac_address
        if self.ip_address and other.ip_address:
            return self.ip_address == other.ip_address
        # If both have no identifying info, they're not equal
        return False


# Raspberry Pi Foundation MAC address prefixes
RPI_MAC_PREFIXES = [
    'B8:27:EB',  # Raspberry Pi Foundation (older models, Pi Zero, Pi 1, Pi 2, Pi 3)
    'DC:A6:32',  # Raspberry Pi Foundation (Pi 4, Pi 400)
    'E4:5F:01',  # Raspberry Pi Foundation (Pi 4, newer)
    '28:CD:C1',  # Raspberry Pi Foundation (Pi 5, newer models)
    'D8:3A:DD',  # Raspberry Pi Foundation (some Pi 3, Pi Zero W)
    '2C:CF:67',  # Raspberry Pi Foundation (some models)
    'B8:27:EB',  # Pi Zero, Pi Zero W (duplicate but explicit)
]


class MDNSDiscovery(ServiceListener):
    """mDNS/Zeroconf discovery for Raspberry Pis."""
    
    def __init__(self):
        self.discovered: List[DiscoveredDevice] = []
        self.seen_ips: Set[str] = set()
    
    def add_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        """Called when a service is discovered."""
        info = zc.get_service_info(type_, name)
        if info:
            # Extract IP addresses
            for address in info.addresses:
                ip = socket.inet_ntoa(address)
                if ip not in self.seen_ips:
                    self.seen_ips.add(ip)
                    hostname = info.server.rstrip('.')
                    
                    # Check if it looks like a Raspberry Pi
                    if 'raspberry' in hostname.lower() or 'pi' in hostname.lower():
                        device = DiscoveredDevice(
                            hostname=hostname,
                            ip_address=ip,
                            discovery_method='mDNS'
                        )
                        self.discovered.append(device)
                        logger.info(f"mDNS: Found Pi at {ip} with hostname {hostname}")
                    else:
                        logger.debug(f"mDNS: Filtered out device at {ip} with hostname {hostname}")
    
    def remove_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        """Called when a service is removed."""
        pass
    
    def update_service(self, zc: Zeroconf, type_: str, name: str) -> None:
        """Called when a service is updated."""
        pass


def discover_mdns(timeout: int = 5) -> List[DiscoveredDevice]:
    """
    Discover Raspberry Pis using mDNS/Zeroconf.
    
    Args:
        timeout: Discovery timeout in seconds
        
    Returns:
        List of discovered devices
    """
    try:
        zeroconf = Zeroconf()
        listener = MDNSDiscovery()
        
        # Browse for SSH services
        browser = ServiceBrowser(zeroconf, "_ssh._tcp.local.", listener)
        
        # Wait for discovery
        time.sleep(timeout)
        
        zeroconf.close()
        return listener.discovered
        
    except Exception as e:
        print(f"mDNS discovery error: {e}")
        return []


def discover_nmap(subnet: str = "192.168.1.0/24") -> List[DiscoveredDevice]:
    """
    Discover Raspberry Pis using nmap.
    
    Args:
        subnet: Network subnet to scan (CIDR notation)
        
    Returns:
        List of discovered devices
        
    Note:
        Requires nmap to be installed on the system.
    """
    try:
        # Check if nmap is available
        result = subprocess.run(
            ['which', 'nmap'],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode != 0:
            print("nmap not found. Install with: brew install nmap")
            return []
        
        # Run nmap scan
        result = subprocess.run(
            ['nmap', '-sn', subnet],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            return []
        
        # Parse nmap output
        devices = []
        output = result.stdout
        
        # Look for Raspberry Pi MAC addresses
        for line in output.split('\n'):
            # Match IP addresses
            ip_match = re.search(r'Nmap scan report for (?:([^\s]+) \()?(\d+\.\d+\.\d+\.\d+)', line)
            if ip_match:
                hostname = ip_match.group(1) if ip_match.group(1) else None
                ip = ip_match.group(2)
                current_device = {'ip': ip, 'hostname': hostname}
            
            # Match MAC addresses
            mac_match = re.search(r'MAC Address: ([0-9A-F:]{17})', line, re.IGNORECASE)
            if mac_match and 'current_device' in locals():
                mac = mac_match.group(1).upper()
                
                # Check if it's a Raspberry Pi MAC
                is_rpi = any(mac.startswith(prefix) for prefix in RPI_MAC_PREFIXES)
                
                if is_rpi:
                    device = DiscoveredDevice(
                        hostname=current_device.get('hostname'),
                        ip_address=current_device['ip'],
                        mac_address=mac,
                        discovery_method='nmap'
                    )
                    devices.append(device)
                    logger.info(f"nmap: Found Pi at {device.ip_address} with MAC {mac}")
                else:
                    logger.debug(f"nmap: Filtered out device at {current_device['ip']} with MAC {mac}")
        
        return devices
        
    except subprocess.TimeoutExpired:
        print("nmap scan timed out")
        return []
    except Exception as e:
        print(f"nmap discovery error: {e}")
        return []


def discover_arp() -> List[DiscoveredDevice]:
    """
    Discover Raspberry Pis using ARP table.
    
    Returns:
        List of discovered devices
        
    Note:
        Reads the system ARP table to find devices with Raspberry Pi MAC addresses.
    """
    try:
        # Run arp command
        result = subprocess.run(
            ['arp', '-a'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            return []
        
        devices = []
        output = result.stdout
        
        # Parse ARP output
        # Format: hostname (ip) at mac [ether] on interface
        for line in output.split('\n'):
            # Match entries with MAC addresses
            match = re.search(
                r'(?:([^\s]+)\s+)?\((\d+\.\d+\.\d+\.\d+)\)\s+at\s+([0-9a-f:]{17})',
                line,
                re.IGNORECASE
            )
            
            if match:
                hostname = match.group(1) if match.group(1) and match.group(1) != '?' else None
                ip = match.group(2)
                mac = match.group(3).upper()
                
                # Check if it's a Raspberry Pi MAC
                is_rpi = any(mac.startswith(prefix) for prefix in RPI_MAC_PREFIXES)
                
                if is_rpi:
                    device = DiscoveredDevice(
                        hostname=hostname,
                        ip_address=ip,
                        mac_address=mac,
                        discovery_method='ARP'
                    )
                    devices.append(device)
                    logger.info(f"ARP: Found Pi at {ip} with MAC {mac}")
                else:
                    logger.debug(f"ARP: Filtered out device at {ip} with MAC {mac}")
        
        return devices
        
    except Exception as e:
        print(f"ARP discovery error: {e}")
        return []


async def discover_all_streaming(subnet: str = "192.168.1.0/24", timeout: int = 5):
    """
    Discover Raspberry Pis using all available methods with progress streaming.
    
    Yields progress events for real-time updates.
    
    Args:
        subnet: Network subnet for nmap scan
        timeout: Timeout for mDNS discovery
        
    Yields:
        Progress event dictionaries
    """
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    
    all_devices = []
    
    # Run all discovery methods
    yield {"type": "phase", "phase": "mdns", "message": "Scanning via mDNS/Zeroconf..."}
    
    # Run in thread pool since discovery functions are synchronous
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as executor:
        mdns_devices = await loop.run_in_executor(executor, discover_mdns, timeout)
    
    all_devices.extend(mdns_devices)
    yield {"type": "result", "method": "mdns", "count": len(mdns_devices), "devices": [d.__dict__ for d in mdns_devices]}
    
    yield {"type": "phase", "phase": "arp", "message": "Checking ARP table..."}
    
    with ThreadPoolExecutor() as executor:
        arp_devices = await loop.run_in_executor(executor, discover_arp)
    
    all_devices.extend(arp_devices)
    yield {"type": "result", "method": "arp", "count": len(arp_devices), "devices": [d.__dict__ for d in arp_devices]}
    
    yield {"type": "phase", "phase": "nmap", "message": "Running nmap network scan..."}
    
    with ThreadPoolExecutor() as executor:
        nmap_devices = await loop.run_in_executor(executor, discover_nmap, subnet)
    
    all_devices.extend(nmap_devices)
    yield {"type": "result", "method": "nmap", "count": len(nmap_devices), "devices": [d.__dict__ for d in nmap_devices]}
    
    # Deduplicate devices (same logic as discover_all)
    yield {"type": "phase", "phase": "deduplicating", "message": "Deduplicating results..."}
    
    unique_devices = []
    seen_ips = set()
    seen_macs = set()
    
    for device in all_devices:
        # Skip if we've already seen this IP or MAC
        if device.ip_address and device.ip_address in seen_ips:
            continue
        if device.mac_address and device.mac_address in seen_macs:
            continue
        
        # Mark as seen
        if device.ip_address:
            seen_ips.add(device.ip_address)
        if device.mac_address:
            seen_macs.add(device.mac_address)
        
        # Try to enrich device info by merging data from multiple sources
        for other in all_devices:
            if other is device:
                continue
                
            # Same IP or MAC means it's the same device
            if (other.mac_address and device.mac_address and 
                other.mac_address == device.mac_address) or \
               (other.ip_address and device.ip_address and 
                other.ip_address == device.ip_address):
                # Enrich missing fields
                if not device.hostname and other.hostname:
                    device.hostname = other.hostname
                if not device.mac_address and other.mac_address:
                    device.mac_address = other.mac_address
                if not device.ip_address and other.ip_address:
                    device.ip_address = other.ip_address
                
                # Track additional IPs for same MAC
                if (other.ip_address and device.ip_address and 
                    other.ip_address != device.ip_address and
                    device.mac_address and other.mac_address == device.mac_address):
                    if other.ip_address not in device.additional_ips:
                        device.additional_ips.append(other.ip_address)
                        seen_ips.add(other.ip_address)
        
        unique_devices.append(device)
    
    yield {
        "type": "complete",
        "total": len(unique_devices),
        "devices": [d.__dict__ for d in unique_devices],
        "message": f"Discovery complete! Found {len(unique_devices)} unique device(s)."
    }


def discover_all(subnet: str = "192.168.1.0/24", timeout: int = 5) -> List[DiscoveredDevice]:
    """
    Discover Raspberry Pis using all available methods.
    
    Args:
        subnet: Network subnet for nmap scan
        timeout: Timeout for mDNS discovery
        
    Returns:
        Deduplicated list of discovered devices
    """
    all_devices = []
    
    # Run all discovery methods
    print("Running mDNS discovery...")
    mdns_devices = discover_mdns(timeout=timeout)
    all_devices.extend(mdns_devices)
    print(f"mDNS found {len(mdns_devices)} device(s)")
    
    print("Running ARP discovery...")
    arp_devices = discover_arp()
    all_devices.extend(arp_devices)
    print(f"ARP found {len(arp_devices)} device(s)")
    
    print("Running nmap discovery...")
    nmap_devices = discover_nmap(subnet=subnet)
    all_devices.extend(nmap_devices)
    print(f"nmap found {len(nmap_devices)} device(s)")
    
    # Deduplicate devices
    unique_devices = []
    seen_ips = set()
    seen_macs = set()
    
    for device in all_devices:
        # Skip if we've already seen this IP or MAC
        if device.ip_address and device.ip_address in seen_ips:
            continue
        if device.mac_address and device.mac_address in seen_macs:
            continue
        
        # Mark as seen
        if device.ip_address:
            seen_ips.add(device.ip_address)
        if device.mac_address:
            seen_macs.add(device.mac_address)
        
        # Try to enrich device info by merging data from multiple sources
        for other in all_devices:
            if other is device:
                continue
                
            # Same IP or MAC means it's the same device
            if (other.mac_address and device.mac_address and 
                other.mac_address == device.mac_address) or \
               (other.ip_address and device.ip_address and 
                other.ip_address == device.ip_address):
                # Enrich missing fields
                if not device.hostname and other.hostname:
                    device.hostname = other.hostname
                if not device.mac_address and other.mac_address:
                    device.mac_address = other.mac_address
                if not device.ip_address and other.ip_address:
                    device.ip_address = other.ip_address
                
                # Track additional IPs for same MAC
                if (other.ip_address and device.ip_address and 
                    other.ip_address != device.ip_address and
                    device.mac_address and other.mac_address == device.mac_address):
                    if other.ip_address not in device.additional_ips:
                        device.additional_ips.append(other.ip_address)
                        seen_ips.add(other.ip_address)
        
        unique_devices.append(device)
    
    print(f"Total unique devices found: {len(unique_devices)}")
    return unique_devices
