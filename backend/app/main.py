"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import locations, pis, services, discovery

# Create FastAPI app
app = FastAPI(
    title="PiTracker API",
    description="REST API for tracking and managing Raspberry Pi devices",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Vite default ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(locations.router, prefix="/api/locations", tags=["locations"])
app.include_router(pis.router, prefix="/api/pis", tags=["pis"])
app.include_router(services.router, prefix="/api/services", tags=["services"])
app.include_router(discovery.router, prefix="/api/discover", tags=["discovery"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "PiTracker API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
