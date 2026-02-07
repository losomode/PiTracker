"""Database initialization script."""

from app.database import Base, engine, SessionLocal
from app.models import Location, Pi, Service


def init_database():
    """Initialize the database with tables and seed data."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✓ Tables created successfully")
    
    # Create default "All" location
    db = SessionLocal()
    try:
        # Check if "All" location already exists
        all_location = db.query(Location).filter(Location.name == "All").first()
        if not all_location:
            all_location = Location(
                name="All",
                description="View all Raspberry Pis across all locations"
            )
            db.add(all_location)
            db.commit()
            print("✓ Created default 'All' location")
        else:
            print("✓ Default 'All' location already exists")
            
        # Optionally create sample data for development
        import os
        if os.getenv("CREATE_SAMPLE_DATA") == "true":
            create_sample_data(db)
            
    except Exception as e:
        print(f"✗ Error during initialization: {e}")
        db.rollback()
        raise
    finally:
        db.close()
    
    print("\n✓ Database initialization complete!")
    print("\nYou can now start the API server with:")
    print("  uvicorn app.main:app --reload\n")


def create_sample_data(db):
    """Create sample data for development."""
    print("\nCreating sample data...")
    
    # Create sample locations
    home = Location(name="Home", description="Home network")
    office = Location(name="Office", description="Office network")
    db.add_all([home, office])
    db.commit()
    db.refresh(home)
    db.refresh(office)
    
    # Create sample Pis
    from app.models.service import ServiceType, ServiceStatus
    
    pi1 = Pi(
        hostname="raspberrypi-01",
        ip_address="192.168.1.100",
        mac_address="dc:a6:32:12:34:56",
        location_id=home.id,
        online_status=True,
        notes="Media server"
    )
    
    pi2 = Pi(
        hostname="raspberrypi-02",
        ip_address="192.168.1.101",
        mac_address="dc:a6:32:12:34:57",
        location_id=home.id,
        online_status=False,
        notes="Home automation"
    )
    
    pi3 = Pi(
        hostname="raspberrypi-03",
        ip_address="10.0.0.50",
        mac_address="dc:a6:32:12:34:58",
        location_id=office.id,
        online_status=True,
        notes="Development server"
    )
    
    db.add_all([pi1, pi2, pi3])
    db.commit()
    db.refresh(pi1)
    db.refresh(pi3)
    
    # Create sample services
    service1 = Service(
        pi_id=pi1.id,
        name="pihole",
        type=ServiceType.DOCKER,
        status=ServiceStatus.RUNNING,
        docker_image="pihole/pihole:latest",
        auto_start_enabled=True,
        ports=["80:80", "53:53"]
    )
    
    service2 = Service(
        pi_id=pi1.id,
        name="nginx",
        type=ServiceType.SYSTEMD,
        status=ServiceStatus.RUNNING,
        auto_start_enabled=True
    )
    
    service3 = Service(
        pi_id=pi3.id,
        name="docker",
        type=ServiceType.SYSTEMD,
        status=ServiceStatus.RUNNING,
        auto_start_enabled=True
    )
    
    db.add_all([service1, service2, service3])
    db.commit()
    
    print("✓ Sample data created:")
    print(f"  - {2} locations")
    print(f"  - {3} Pis")
    print(f"  - {3} services")


if __name__ == "__main__":
    init_database()
