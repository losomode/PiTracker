"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from app.models.service import ServiceType, ServiceStatus


# ============================================================================
# Location Schemas
# ============================================================================

class LocationBase(BaseModel):
    """Base schema for Location."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    subnet: Optional[str] = Field(None, max_length=50, description="Network subnet in CIDR notation (e.g., 192.168.1.0/24)")


class LocationCreate(LocationBase):
    """Schema for creating a new Location."""
    pass


class LocationUpdate(BaseModel):
    """Schema for updating a Location."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    subnet: Optional[str] = Field(None, max_length=50)


class LocationResponse(LocationBase):
    """Schema for Location response."""
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class LocationWithPis(LocationResponse):
    """Schema for Location with Pi count."""
    pi_count: int = 0


# ============================================================================
# Service Schemas
# ============================================================================

class ServiceBase(BaseModel):
    """Base schema for Service."""
    name: str = Field(..., min_length=1, max_length=255)
    type: ServiceType
    status: ServiceStatus = ServiceStatus.UNKNOWN
    start_time: Optional[datetime] = None
    restart_count: int = 0
    auto_start_enabled: bool = False
    docker_image: Optional[str] = None
    ports: Optional[List[str]] = None
    notes: Optional[str] = None


class ServiceCreate(ServiceBase):
    """Schema for creating a new Service."""
    pi_id: int


class ServiceUpdate(BaseModel):
    """Schema for updating a Service."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    status: Optional[ServiceStatus] = None
    notes: Optional[str] = None


class ServiceResponse(ServiceBase):
    """Schema for Service response."""
    id: int
    pi_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Pi Schemas
# ============================================================================

class PiBase(BaseModel):
    """Base schema for Pi."""
    hostname: str = Field(..., min_length=1, max_length=255)
    ip_address: str = Field(..., min_length=7, max_length=45)
    additional_ips: Optional[List[str]] = None
    mac_address: Optional[str] = None
    additional_macs: Optional[List[str]] = None
    serial_number: Optional[str] = Field(None, max_length=16)
    location_id: int
    ssh_port: int = 22
    ssh_username: str = 'pi'
    ssh_password: Optional[str] = None
    ssh_key_path: Optional[str] = None
    notes: Optional[str] = None


class PiCreate(PiBase):
    """Schema for creating a new Pi."""
    pass


class PiUpdate(BaseModel):
    """Schema for updating a Pi."""
    hostname: Optional[str] = Field(None, min_length=1, max_length=255)
    ip_address: Optional[str] = Field(None, min_length=7, max_length=45)
    additional_ips: Optional[List[str]] = None
    mac_address: Optional[str] = None
    additional_macs: Optional[List[str]] = None
    serial_number: Optional[str] = Field(None, max_length=16)
    location_id: Optional[int] = None
    ssh_port: Optional[int] = None
    ssh_username: Optional[str] = None
    ssh_password: Optional[str] = None
    ssh_key_path: Optional[str] = None
    notes: Optional[str] = None


class PiResponse(PiBase):
    """Schema for Pi response."""
    id: int
    additional_ips: Optional[List[str]] = None
    detected_uses: Optional[List[dict]] = None
    os_version: Optional[str] = None
    hardware_model: Optional[str] = None
    cpu_usage: Optional[float] = None
    memory_usage: Optional[float] = None
    disk_space_total: Optional[int] = None
    disk_space_used: Optional[int] = None
    temperature: Optional[float] = None
    uptime: Optional[int] = None
    online_status: bool = False
    last_scan_time: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    # SSH password excluded from response for security
    ssh_password: Optional[str] = Field(None, exclude=True)
    
    model_config = ConfigDict(from_attributes=True)


class PiWithServices(PiResponse):
    """Schema for Pi with services."""
    services: List[ServiceResponse] = []


class PiWithLocation(PiResponse):
    """Schema for Pi with location info."""
    location: LocationResponse


# ============================================================================
# Filter and Search Schemas
# ============================================================================

class PiFilters(BaseModel):
    """Schema for filtering Pis."""
    location_id: Optional[int] = None
    online_status: Optional[bool] = None
    search: Optional[str] = None  # Search in hostname or IP


# ============================================================================
# Bulk Operation Schemas
# ============================================================================

class BulkDeleteResponse(BaseModel):
    """Schema for bulk delete response."""
    deleted_count: int
    message: str


# ============================================================================
# Export/Import Schemas
# ============================================================================

class ExportData(BaseModel):
    """Schema for exported data."""
    version: str = "1.0.0"
    exported_at: datetime
    locations: List[LocationResponse]
    pis: List[PiResponse]
    services: List[ServiceResponse]


class ImportSummary(BaseModel):
    """Schema for import summary."""
    locations_imported: int
    pis_imported: int
    services_imported: int
    errors: List[str] = []
