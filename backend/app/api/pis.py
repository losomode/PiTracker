"""Pi API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from datetime import datetime
import logging

from app.database import get_db
from app.models import Pi, Location, Service, ServiceType, ServiceStatus
from app.schemas import PiCreate, PiUpdate, PiResponse, PiWithServices
from app.services.scanner import scan_pi

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=List[PiResponse])
def list_pis(
    location_id: Optional[int] = Query(None, description="Filter by location ID"),
    online_status: Optional[bool] = Query(None, description="Filter by online status"),
    search: Optional[str] = Query(None, description="Search in hostname or IP address"),
    db: Session = Depends(get_db)
):
    """List all Pis with optional filters."""
    query = db.query(Pi)
    
    # Apply filters
    if location_id is not None:
        query = query.filter(Pi.location_id == location_id)
    
    if online_status is not None:
        query = query.filter(Pi.online_status == online_status)
    
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Pi.hostname.ilike(search_pattern),
                Pi.ip_address.ilike(search_pattern)
            )
        )
    
    pis = query.order_by(Pi.hostname).all()
    return pis


@router.get("/{pi_id}", response_model=PiWithServices)
def get_pi(pi_id: int, db: Session = Depends(get_db)):
    """Get a specific Pi by ID with its services."""
    pi = db.query(Pi).filter(Pi.id == pi_id).first()
    if not pi:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pi with id {pi_id} not found"
        )
    return pi


@router.post("", response_model=PiResponse, status_code=status.HTTP_201_CREATED)
def create_pi(pi_data: PiCreate, db: Session = Depends(get_db)):
    """Create a new Pi."""
    logger.info(f"Creating Pi: {pi_data.hostname} - IP: {pi_data.ip_address}, MAC: {pi_data.mac_address}")
    
    # Verify location exists
    location = db.query(Location).filter(Location.id == pi_data.location_id).first()
    if not location:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Location with id {pi_data.location_id} not found"
        )
    
    # Check if Pi with same MAC address already exists (MAC is unique identifier)
    if pi_data.mac_address:
        existing_by_mac = db.query(Pi).filter(Pi.mac_address == pi_data.mac_address).first()
        if existing_by_mac:
            # Same device, different IP - add IP to additional_ips
            logger.info(f"Found existing Pi by MAC: {existing_by_mac.id}. Merging IP addresses.")
            
            # Add new IP to additional_ips if not already present
            additional_ips = existing_by_mac.additional_ips or []
            if pi_data.ip_address != existing_by_mac.ip_address and pi_data.ip_address not in additional_ips:
                additional_ips.append(pi_data.ip_address)
                existing_by_mac.additional_ips = additional_ips
                db.commit()
                db.refresh(existing_by_mac)
                logger.info(f"Added IP {pi_data.ip_address} to Pi {existing_by_mac.id}")
            
            return existing_by_mac
    
    # Check if Pi with same IP already exists
    existing = db.query(Pi).filter(Pi.ip_address == pi_data.ip_address).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Pi with IP address '{pi_data.ip_address}' already exists"
        )
    
    pi = Pi(**pi_data.model_dump())
    db.add(pi)
    db.commit()
    db.refresh(pi)
    return pi


@router.put("/{pi_id}", response_model=PiResponse)
def update_pi(
    pi_id: int,
    pi_data: PiUpdate,
    db: Session = Depends(get_db)
):
    """Update a Pi."""
    pi = db.query(Pi).filter(Pi.id == pi_id).first()
    if not pi:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pi with id {pi_id} not found"
        )
    
    # Verify location exists if being updated
    if pi_data.location_id is not None:
        location = db.query(Location).filter(Location.id == pi_data.location_id).first()
        if not location:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Location with id {pi_data.location_id} not found"
            )
    
    # Check if new IP conflicts with existing Pi
    if pi_data.ip_address and pi_data.ip_address != pi.ip_address:
        existing = db.query(Pi).filter(Pi.ip_address == pi_data.ip_address).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Pi with IP address '{pi_data.ip_address}' already exists"
            )
    
    # Update fields
    update_data = pi_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(pi, field, value)
    
    db.commit()
    db.refresh(pi)
    return pi


@router.delete("/{pi_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pi(pi_id: int, db: Session = Depends(get_db)):
    """Delete a Pi. Associated services will be deleted automatically (cascade)."""
    pi = db.query(Pi).filter(Pi.id == pi_id).first()
    if not pi:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pi with id {pi_id} not found"
        )
    
    db.delete(pi)
    db.commit()
    return None


@router.post("/{pi_id}/inspect")
def inspect_pi_endpoint(pi_id: int, db: Session = Depends(get_db)):
    """Trigger an inspection for the specified Pi to collect system info and services."""
    logger.info(f"Starting inspection for Pi ID: {pi_id}")
    
    pi = db.query(Pi).filter(Pi.id == pi_id).first()
    if not pi:
        logger.error(f"Pi with id {pi_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pi with id {pi_id} not found"
        )
    
    # Perform inspection
    logger.info(f"Inspecting Pi: {pi.hostname} ({pi.ip_address})")
    logger.debug(f"SSH config - port: {pi.ssh_port}, user: {pi.ssh_username}, key: {pi.ssh_key_path}")
    
    scan_result = scan_pi(
        hostname=pi.hostname,
        ip_address=pi.ip_address,
        ssh_port=pi.ssh_port,
        ssh_username=pi.ssh_username,
        ssh_key_path=pi.ssh_key_path,
        ssh_password=pi.ssh_password,
        timeout=30
    )
    
    logger.info(f"Inspection result for {pi.hostname}: success={scan_result.success}")
    
    if not scan_result.success:
        # Update Pi as offline
        logger.warning(f"Inspection failed for {pi.hostname}: {scan_result.error}")
        pi.online_status = False
        pi.last_scan_time = datetime.utcnow()
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to inspect Pi: {scan_result.error}"
        )
    
    # Update Pi system information
    system_info = scan_result.system_info
    pi.os_version = system_info.os_version
    pi.hardware_model = system_info.hardware_model
    pi.serial_number = system_info.serial_number
    pi.cpu_usage = system_info.cpu_usage
    pi.memory_usage = system_info.memory_usage
    pi.disk_space_total = system_info.disk_space_total
    pi.disk_space_used = system_info.disk_space_used
    pi.temperature = system_info.temperature
    pi.uptime = system_info.uptime
    pi.last_scan_time = datetime.utcnow()
    pi.online_status = True
    
    # Check for duplicate devices with same serial number (multi-interface detection)
    merged_pi_id = None
    if system_info.serial_number:
        duplicate = db.query(Pi).filter(
            Pi.serial_number == system_info.serial_number,
            Pi.id != pi.id
        ).first()
        
        if duplicate:
            logger.info(f"Found duplicate Pi with same serial {system_info.serial_number}: {duplicate.id} and {pi.id}")
            # Merge: keep older Pi, merge MACs and IPs into it
            if duplicate.created_at < pi.created_at:
                keep_pi, merge_pi = duplicate, pi
            else:
                keep_pi, merge_pi = pi, duplicate
            
            logger.info(f"Merging Pi {merge_pi.id} into Pi {keep_pi.id}")
            
            # Merge MAC addresses
            if merge_pi.mac_address and merge_pi.mac_address != keep_pi.mac_address:
                additional_macs = keep_pi.additional_macs or []
                if merge_pi.mac_address not in additional_macs:
                    additional_macs.append(merge_pi.mac_address)
                    keep_pi.additional_macs = additional_macs
            
            # Merge IP addresses
            if merge_pi.ip_address != keep_pi.ip_address:
                additional_ips = keep_pi.additional_ips or []
                if merge_pi.ip_address not in additional_ips:
                    additional_ips.append(merge_pi.ip_address)
                    keep_pi.additional_ips = additional_ips
            
            # Merge additional IPs from merge_pi
            if merge_pi.additional_ips:
                additional_ips = keep_pi.additional_ips or []
                for ip in merge_pi.additional_ips:
                    if ip != keep_pi.ip_address and ip not in additional_ips:
                        additional_ips.append(ip)
                keep_pi.additional_ips = additional_ips
            
            # Move services to kept Pi
            for service in merge_pi.services:
                service.pi_id = keep_pi.id
            
            # Copy system info if keep_pi doesn't have it
            if not keep_pi.os_version and merge_pi.os_version:
                keep_pi.os_version = merge_pi.os_version
            if not keep_pi.hardware_model and merge_pi.hardware_model:
                keep_pi.hardware_model = merge_pi.hardware_model
            
            # Delete the duplicate
            db.delete(merge_pi)
            db.commit()
            
            # Update pi reference for return
            if merge_pi.id == pi.id:
                # We deleted the current pi, use the kept one
                pi = keep_pi
                merged_pi_id = keep_pi.id
            
            logger.info(f"Successfully merged duplicate Pis. Kept Pi {keep_pi.id}, deleted Pi {merge_pi.id}")
    
    # Update detected use cases
    pi.detected_uses = scan_result.detected_uses
    logger.info(f"Updated detected uses for {pi.hostname}: {len(scan_result.detected_uses or [])} use case(s)")
    
    # Sync services - remove old ones and add/update new ones
    existing_services = {(s.name, s.type): s for s in pi.services}
    scanned_services = set()
    
    # Add/update Docker containers
    for container in scan_result.docker_containers:
        key = (container.name, ServiceType.DOCKER)
        scanned_services.add(key)
        
        if key in existing_services:
            # Update existing service
            service = existing_services[key]
            service.status = ServiceStatus(container.status)
            service.start_time = container.start_time
            service.docker_image = container.image
            service.ports = container.ports
            service.auto_start_enabled = container.auto_start
        else:
            # Create new service
            service = Service(
                pi_id=pi.id,
                name=container.name,
                type=ServiceType.DOCKER,
                status=ServiceStatus(container.status),
                start_time=container.start_time,
                docker_image=container.image,
                ports=container.ports,
                auto_start_enabled=container.auto_start
            )
            db.add(service)
    
    # Add/update systemd services
    for systemd_svc in scan_result.systemd_services:
        key = (systemd_svc.name, ServiceType.SYSTEMD)
        scanned_services.add(key)
        
        if key in existing_services:
            # Update existing service
            service = existing_services[key]
            service.status = ServiceStatus(systemd_svc.status)
            service.auto_start_enabled = systemd_svc.enabled
        else:
            # Create new service
            service = Service(
                pi_id=pi.id,
                name=systemd_svc.name,
                type=ServiceType.SYSTEMD,
                status=ServiceStatus(systemd_svc.status),
                auto_start_enabled=systemd_svc.enabled
            )
            db.add(service)
    
    # Remove services that are no longer present
    for key, service in existing_services.items():
        if key not in scanned_services:
            db.delete(service)
    
    db.commit()
    db.refresh(pi)
    
    logger.info(f"Inspection completed for {pi.hostname}. Services found: {len(scanned_services)}")
    
    message = f"Successfully inspected {pi.hostname}"
    if merged_pi_id:
        message += " (duplicate device auto-merged)"
    
    return {
        "success": True,
        "message": message,
        "pi": pi,
        "inspection_time": pi.last_scan_time,
        "services_found": len(scanned_services),
        "merged": merged_pi_id is not None
    }
