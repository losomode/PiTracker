"""Discovery API endpoints."""

from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
import json
import asyncio
from app.services.discovery import discover_all, discover_all_streaming, DiscoveredDevice
from app.database import get_db
from app.models import Location

router = APIRouter()


class DiscoveryRequest(BaseModel):
    """Request model for discovery."""
    subnet: str = "192.168.1.0/24"
    timeout: int = 5


class DiscoveredDeviceResponse(BaseModel):
    """Response model for discovered devices."""
    hostname: Optional[str] = None
    ip_address: Optional[str] = None
    mac_address: Optional[str] = None
    discovery_method: str


class DiscoveryResponse(BaseModel):
    """Response model for discovery operation."""
    devices: List[DiscoveredDeviceResponse]
    total_found: int


@router.post("", response_model=DiscoveryResponse)
def discover_pis(request: DiscoveryRequest):
    """
    Discover Raspberry Pis on the network.
    
    Uses multiple discovery methods:
    - mDNS/Zeroconf
    - nmap (if installed)
    - ARP table
    """
    try:
        # Run discovery
        devices = discover_all(subnet=request.subnet, timeout=request.timeout)
        
        # Convert to response model
        device_responses = [
            DiscoveredDeviceResponse(
                hostname=d.hostname,
                ip_address=d.ip_address,
                mac_address=d.mac_address,
                discovery_method=d.discovery_method
            )
            for d in devices
        ]
        
        return DiscoveryResponse(
            devices=device_responses,
            total_found=len(device_responses)
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Discovery failed: {str(e)}"
        )


@router.get("/stream")
async def discover_pis_stream(subnet: str = "192.168.1.0/24", timeout: int = 5):
    """
    Discover Raspberry Pis on the network with real-time progress streaming.
    
    Uses Server-Sent Events (SSE) to stream progress updates.
    """
    async def event_generator():
        try:
            # Generator that yields progress updates
            async for event in discover_all_streaming(subnet=subnet, timeout=timeout):
                # Format as SSE
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            error_event = {
                "type": "error",
                "message": str(e)
            }
            yield f"data: {json.dumps(error_event)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable nginx buffering
        }
    )


@router.get("/stream/locations")
async def discover_pis_by_locations_stream(
    location_ids: str = "all",  # Comma-separated IDs or "all"
    timeout: int = 5,
    db: Session = Depends(get_db)
):
    """
    Discover Raspberry Pis by location(s) with real-time progress streaming.
    Scans multiple locations in parallel.
    
    Args:
        location_ids: Comma-separated location IDs (e.g., "1,2,3") or "all"
        timeout: Timeout for mDNS discovery per location
    """
    async def event_generator():
        try:
            # Get locations to scan
            if location_ids.lower() == "all":
                locations = db.query(Location).filter(Location.subnet.isnot(None)).all()
            else:
                loc_ids = [int(id.strip()) for id in location_ids.split(",")]
                locations = db.query(Location).filter(Location.id.in_(loc_ids)).all()
            
            if not locations:
                yield f"data: {{\"type\": \"error\", \"message\": \"No locations with subnets found\"}}\n\n"
                return
            
            yield f"data: {{\"type\": \"start\", \"message\": \"Scanning {len(locations)} location(s)...\", \"locations\": {len(locations)}}}\n\n"
            
            # Scan locations sequentially for real-time streaming
            all_devices = []
            for loc in locations:
                # Add location header
                yield f"data: {{\"type\": \"location_start\", \"location_name\": \"{loc.name}\", \"subnet\": \"{loc.subnet}\", \"message\": \"Scanning {loc.name} ({loc.subnet})...\"}}\n\n"
                
                # Stream events from this location
                async for event in discover_all_streaming(subnet=loc.subnet, timeout=timeout):
                    # Add location context to events
                    event["location_name"] = loc.name
                    event["location_id"] = loc.id
                    yield f"data: {json.dumps(event)}\n\n"
                    
                    # Collect devices
                    if event.get("type") == "complete" and "devices" in event:
                        all_devices.extend(event["devices"])
            
            # Final summary
            yield f"data: {{\"type\": \"all_complete\", \"total\": {len(all_devices)}, \"message\": \"All locations scanned! Found {len(all_devices)} total device(s).\"}}\n\n"
            
        except Exception as e:
            error_event = {
                "type": "error",
                "message": str(e)
            }
            yield f"data: {json.dumps(error_event)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
