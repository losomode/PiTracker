"""Pi model."""

from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Pi(Base):
    """Raspberry Pi model with detailed metadata."""
    
    __tablename__ = "pis"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic identification
    hostname = Column(String(255), nullable=False, index=True)
    ip_address = Column(String(45), nullable=False, index=True)  # Primary IP (supports IPv6)
    additional_ips = Column(JSON, nullable=True)  # Additional IP addresses as JSON array
    mac_address = Column(String(17), nullable=True, index=True)  # Primary MAC address
    additional_macs = Column(JSON, nullable=True)  # Additional MAC addresses for multi-interface devices
    serial_number = Column(String(16), nullable=True, index=True, unique=True)  # CPU serial number (unique per physical device)
    
    # Location
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    
    # SSH connection details
    ssh_port = Column(Integer, default=22, nullable=False)
    ssh_username = Column(String(50), default='pi', nullable=False)
    ssh_password = Column(String(255), nullable=True)
    ssh_key_path = Column(String(500), nullable=True)
    
    # System information
    os_version = Column(String(100), nullable=True)
    hardware_model = Column(String(100), nullable=True)
    
    # Resource usage
    cpu_usage = Column(Float, nullable=True)  # Percentage 0-100
    memory_usage = Column(Float, nullable=True)  # Percentage 0-100
    disk_space_total = Column(Integer, nullable=True)  # GB
    disk_space_used = Column(Integer, nullable=True)  # GB
    temperature = Column(Float, nullable=True)  # Celsius
    uptime = Column(Integer, nullable=True)  # Seconds
    
    # Status
    online_status = Column(Boolean, default=False, nullable=False, index=True)
    last_scan_time = Column(DateTime(timezone=True), nullable=True)
    
    # Detected use cases
    detected_uses = Column(JSON, nullable=True)  # Array of detected use case objects
    
    # User notes
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    location = relationship("Location", back_populates="pis")
    services = relationship("Service", back_populates="pi", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Pi(id={self.id}, hostname='{self.hostname}', ip='{self.ip_address}')>"
