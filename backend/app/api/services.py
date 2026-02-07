"""Service API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import Service, Pi
from app.schemas import ServiceResponse, ServiceUpdate

router = APIRouter()


@router.get("/pi/{pi_id}", response_model=List[ServiceResponse])
def list_services_for_pi(pi_id: int, db: Session = Depends(get_db)):
    """List all services for a specific Pi."""
    # Verify Pi exists
    pi = db.query(Pi).filter(Pi.id == pi_id).first()
    if not pi:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pi with id {pi_id} not found"
        )
    
    services = db.query(Service).filter(Service.pi_id == pi_id).order_by(Service.name).all()
    return services


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: int, db: Session = Depends(get_db)):
    """Get a specific service by ID."""
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service with id {service_id} not found"
        )
    return service


@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    service_data: ServiceUpdate,
    db: Session = Depends(get_db)
):
    """Update a service (for manual editing)."""
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service with id {service_id} not found"
        )
    
    # Update fields
    update_data = service_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(service, field, value)
    
    db.commit()
    db.refresh(service)
    return service


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(service_id: int, db: Session = Depends(get_db)):
    """Delete a service."""
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service with id {service_id} not found"
        )
    
    db.delete(service)
    db.commit()
    return None
