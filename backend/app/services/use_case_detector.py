"""Use case detection service for identifying Pi purposes."""

import logging
from typing import List, Dict, Set
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class UseCase:
    """Represents a detected use case."""
    name: str
    confidence: float  # 0.0 to 1.0
    matched_indicators: List[str]


# Use case detection patterns
USE_CASE_PATTERNS = {
    "Pi-hole": {
        "services": ["pihole-FTL.service", "pihole-FTL", "lighttpd.service"],
        "docker_images": ["pihole/pihole"],
        "ports": ["53", "80:80", "53:53"],
        "keywords": ["pihole", "dns", "ad-block"]
    },
    "PiVPN": {
        "services": ["openvpn.service", "openvpn@server.service", "wg-quick@wg0.service"],
        "keywords": ["pivpn", "vpn", "wireguard", "openvpn"]
    },
    "OctoPrint": {
        "services": ["octoprint.service"],
        "docker_images": ["octoprint/octoprint"],
        "ports": ["5000"],
        "keywords": ["octoprint", "3d", "print"]
    },
    "Home Assistant": {
        "services": ["homeassistant.service", "home-assistant.service", "hass.service"],
        "docker_images": ["homeassistant/home-assistant"],
        "ports": ["8123"],
        "keywords": ["homeassistant", "hass", "home automation"]
    },
    "Plex Media Server": {
        "services": ["plexmediaserver.service", "plex.service"],
        "docker_images": ["plexinc/pms-docker", "linuxserver/plex"],
        "ports": ["32400"],
        "keywords": ["plex", "media"]
    },
    "RetroPie": {
        "services": ["emulationstation.service"],
        "keywords": ["retropie", "emulation", "kodi"]
    },
    "Kodi": {
        "services": ["kodi.service"],
        "docker_images": ["linuxserver/kodi"],
        "keywords": ["kodi", "xbmc"]
    },
    "AdGuard Home": {
        "services": ["AdGuardHome.service"],
        "docker_images": ["adguard/adguardhome"],
        "ports": ["53", "3000"],
        "keywords": ["adguard"]
    },
    "Nginx Web Server": {
        "services": ["nginx.service"],
        "docker_images": ["nginx"],
        "ports": ["80", "443"],
        "keywords": ["nginx", "web server"]
    },
    "Docker Host": {
        "services": ["docker.service", "containerd.service"],
        "keywords": ["docker", "container"]
    },
    "Minecraft Server": {
        "docker_images": ["itzg/minecraft-server"],
        "keywords": ["minecraft"]
    },
    "Jellyfin Media Server": {
        "services": ["jellyfin.service"],
        "docker_images": ["jellyfin/jellyfin"],
        "ports": ["8096"],
        "keywords": ["jellyfin"]
    },
    "Node-RED": {
        "services": ["nodered.service"],
        "docker_images": ["nodered/node-red"],
        "ports": ["1880"],
        "keywords": ["node-red", "nodered"]
    },
    "Mosquitto MQTT": {
        "services": ["mosquitto.service"],
        "docker_images": ["eclipse-mosquitto"],
        "ports": ["1883"],
        "keywords": ["mosquitto", "mqtt"]
    },
    "Nextcloud": {
        "docker_images": ["nextcloud"],
        "keywords": ["nextcloud", "owncloud"]
    },
    "Transmission": {
        "services": ["transmission-daemon.service"],
        "docker_images": ["linuxserver/transmission"],
        "keywords": ["transmission", "torrent"]
    },
}


def detect_use_cases(
    systemd_services: List[Dict],
    docker_containers: List[Dict],
    ports: Set[str] = None
) -> List[Dict]:
    """
    Detect use cases based on running services and containers.
    
    Args:
        systemd_services: List of systemd service dicts with 'name' and 'status'
        docker_containers: List of docker container dicts with 'name' and 'image'
        ports: Set of port numbers/mappings in use
        
    Returns:
        List of detected use case dicts with name, confidence, and indicators
    """
    detected = []
    
    # Extract service names (lowercase for matching)
    service_names = {s.get('name', '').lower() for s in systemd_services if s.get('status') in ['running', 'active']}
    
    # Extract docker images (lowercase for matching)
    docker_images = {c.get('image', '').lower() for c in docker_containers if c.get('status') == 'running'}
    docker_names = {c.get('name', '').lower() for c in docker_containers if c.get('status') == 'running'}
    
    # Extract ports
    if ports is None:
        ports = set()
        for container in docker_containers:
            if container.get('ports'):
                for port in container.get('ports', []):
                    ports.add(port.lower())
    
    logger.info(f"Detecting use cases from {len(service_names)} services, {len(docker_images)} containers")
    
    # Check each use case pattern
    for use_case_name, patterns in USE_CASE_PATTERNS.items():
        matches = []
        total_weight = 0
        matched_weight = 0
        
        # Check systemd services (high weight)
        if 'services' in patterns:
            total_weight += 3
            for service_pattern in patterns['services']:
                if any(service_pattern.lower() in svc for svc in service_names):
                    matches.append(f"Service: {service_pattern}")
                    matched_weight += 3
                    break
        
        # Check docker images (high weight)
        if 'docker_images' in patterns:
            total_weight += 3
            for image_pattern in patterns['docker_images']:
                if any(image_pattern.lower() in img for img in docker_images):
                    matches.append(f"Docker: {image_pattern}")
                    matched_weight += 3
                    break
        
        # Check ports (medium weight)
        if 'ports' in patterns:
            total_weight += 2
            for port_pattern in patterns['ports']:
                if any(port_pattern in port for port in ports):
                    matches.append(f"Port: {port_pattern}")
                    matched_weight += 2
                    break
        
        # Check keywords in service/container names (low weight)
        if 'keywords' in patterns:
            total_weight += 1
            all_names = service_names | docker_names | docker_images
            for keyword in patterns['keywords']:
                if any(keyword.lower() in name for name in all_names):
                    matches.append(f"Keyword: {keyword}")
                    matched_weight += 1
                    break
        
        # Calculate confidence
        if matched_weight > 0 and total_weight > 0:
            confidence = matched_weight / total_weight
            
            # Only include if confidence is reasonable
            if confidence >= 0.3:  # At least 30% confidence
                detected.append({
                    'name': use_case_name,
                    'confidence': round(confidence, 2),
                    'indicators': matches
                })
                logger.info(f"Detected: {use_case_name} (confidence: {confidence:.2f})")
    
    # Sort by confidence (highest first)
    detected.sort(key=lambda x: x['confidence'], reverse=True)
    
    return detected


def format_use_cases_summary(use_cases: List[Dict]) -> str:
    """
    Create a human-readable summary of detected use cases.
    
    Args:
        use_cases: List of use case dicts from detect_use_cases()
        
    Returns:
        Formatted string summary
    """
    if not use_cases:
        return "General purpose"
    
    # Get high confidence use cases (>= 0.7)
    high_confidence = [uc['name'] for uc in use_cases if uc['confidence'] >= 0.7]
    
    if high_confidence:
        if len(high_confidence) == 1:
            return high_confidence[0]
        elif len(high_confidence) == 2:
            return f"{high_confidence[0]} and {high_confidence[1]}"
        else:
            return f"{', '.join(high_confidence[:-1])}, and {high_confidence[-1]}"
    
    # Otherwise just return the top use case
    return use_cases[0]['name']
