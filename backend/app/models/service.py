"""Service model."""

from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base


class ServiceType(str, enum.Enum):
    """Service type enum."""
    DOCKER = "docker"
    SYSTEMD = "systemd"


class ServiceStatus(str, enum.Enum):
    """Service status enum."""
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"
    UNKNOWN = "unknown"


class Service(Base):
    """Service model for tracking Docker containers and systemd services."""
    
    __tablename__ = "services"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign key to Pi
    pi_id = Column(Integer, ForeignKey("pis.id"), nullable=False, index=True)
    
    # Basic identification
    name = Column(String(255), nullable=False, index=True)
    type = Column(Enum(ServiceType), nullable=False, index=True)
    status = Column(Enum(ServiceStatus), nullable=False, default=ServiceStatus.UNKNOWN)
    
    # Metadata
    start_time = Column(DateTime(timezone=True), nullable=True)
    restart_count = Column(Integer, default=0, nullable=False)
    auto_start_enabled = Column(Boolean, default=False, nullable=False)
    
    # Docker-specific
    docker_image = Column(String(255), nullable=True)  # For Docker containers
    ports = Column(JSON, nullable=True)  # List of exposed ports
    
    # User notes
    notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    pi = relationship("Pi", back_populates="services")
    
    def __repr__(self):
        return f"<Service(id={self.id}, name='{self.name}', type='{self.type}', status='{self.status}')>"
