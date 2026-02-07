# PiTracker Specification

## Overview

PiTracker is a web-based inventory management system for tracking Raspberry Pi devices across multiple physical locations. The application enables hobbyists to discover, monitor, and manage their Raspberry Pi fleet, including tracking running services (Docker containers and systemd services) on each device.

The system consists of a FastAPI backend and React frontend, using SQLite for data persistence. It supports deployment on both macOS and Raspberry Pi via Python virtual environments, with SSH-based remote access to managed Pis.

**Key Capabilities:**
- Manual and automatic Pi discovery via multiple network scanning methods
- SSH-based service scanning (Docker + systemd)
- Multi-location support for Pis on different physical networks (VPN-connected)
- Detailed hardware and service monitoring
- Filterable dashboard with search capabilities
- Data export to JSON/YAML

**Architecture Philosophy:**
- Simple deployment without authentication (initially)
- Extensible design for future agent-based scanning
- Minimal dependencies and resource usage
- Clear separation between frontend and backend

## Requirements

### Functional Requirements

#### Pi Management
- **MUST** support manual addition of Raspberry Pi devices with hostname, IP address, and location
- **MUST** support editing Pi metadata (hostname, IP, location, notes)
- **MUST** support deletion of Pis from inventory
- **MUST** track detailed Pi metadata: hostname, IP, MAC address, OS version, hardware model, CPU/memory usage, disk space, temperature, uptime, last scan time
- **MUST** support multiple physical locations with manual assignment
- **MUST** include an "All" grouping that shows Pis from all locations
- **MUST** display offline/unreachable Pis with last known state and timestamp

#### Network Discovery
- **SHOULD** discover Raspberry Pis on local network using multiple methods:
  - mDNS/Zeroconf (Avahi/Bonjour) for .local hostnames
  - Nmap scanning with MAC address vendor lookup
  - ARP scan with Raspberry Pi Foundation MAC address filtering
- **MUST** scan only the local network where PiTracker is running
- **MUST** allow manual assignment of discovered Pis to locations

#### Service Scanning
- **SHOULD** scan Pis via SSH to determine running services
- **MUST** detect Docker containers (name, status, image, start time, restart count, auto-start)
- **MUST** detect systemd services (name, status, start time, restart count, auto-start enabled)
- **MUST NOT** scan all running processes (too noisy)
- **MUST** support manual editing of service information
- **MUST** use existing SSH keys from file system (~/.ssh/id_rsa) for authentication
- **MUST** support 15-30 second timeouts for SSH operations

#### User Interface
- **MUST** provide React-based single-page application
- **MUST** implement filterable list view with:
  - Filter by location
  - Filter by online/offline status
  - Search by name or IP address
- **MUST** auto-refresh Pi and service data on page load
- **MUST** display Pi details including all tracked metadata
- **MUST** display service details for each Pi
- **MUST** provide UI for manual CRUD operations on Pis and services

#### Data Management
- **MUST** store all data in SQLite database
- **MUST** support JSON/YAML export of complete inventory (Pis, locations, services)
- **SHOULD** support JSON/YAML import for data restoration

#### Remote Access
- **MUST** work across VPN connections (Tailscale, ZeroTier, WireGuard, OpenVPN)
- **MUST** support Pis on different physical networks accessible via VPN

### Non-Functional Requirements

#### Performance
- **SHOULD** complete network discovery scan within 2 minutes for typical home networks (< 50 devices)
- **SHOULD** complete Pi service scan within 30 seconds per Pi
- **SHOULD** render dashboard with up to 50 Pis without noticeable lag

#### Security
- **MUST NOT** store SSH passwords or private keys in database
- **MUST** use existing SSH key infrastructure
- **SHOULD** design architecture to support future authentication (but not implement initially)

#### Compatibility
- **MUST** run on macOS (primary development/management platform)
- **MUST** run on Raspberry Pi OS (for always-on deployment option)
- **SHOULD** support Python 3.9+
- **SHOULD** support modern browsers (Chrome, Firefox, Safari, Edge)

#### Maintainability
- **MUST** include unit tests for core business logic
- **MUST** use virtual environment for dependency management
- **SHOULD** include clear setup documentation
- **SHOULD** design for future lightweight agent support (architecture only, not implemented)

## Architecture

### System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend (SPA)                  │
│  - Dashboard (Pi List, Filtering, Search)               │
│  - Pi Detail View (Metadata, Services)                  │
│  - Discovery Interface                                   │
│  - CRUD Forms (Add/Edit Pi, Edit Services)              │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP/JSON API
┌────────────────────┴────────────────────────────────────┐
│              FastAPI Backend (REST API)                  │
│  - Pi Management API                                     │
│  - Location Management API                               │
│  - Discovery API                                         │
│  - Scanning API                                          │
│  - Export/Import API                                     │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
┌───────▼──────┐ ┌──▼───────┐ ┌─▼──────────┐
│   Database   │ │ Discovery │ │  Scanner   │
│   (SQLite)   │ │  Service  │ │  Service   │
│              │ │           │ │            │
│ - pis        │ │ - mDNS    │ │ - SSH      │
│ - locations  │ │ - nmap    │ │ - Docker   │
│ - services   │ │ - ARP     │ │ - systemd  │
└──────────────┘ └───────────┘ └─────┬──────┘
                                      │ SSH
                              ┌───────▼────────┐
                              │  Raspberry Pis │
                              │  (via VPN)     │
                              └────────────────┘
```

### Data Model

#### Pi
- `id` (integer, primary key)
- `hostname` (string, required)
- `ip_address` (string, required)
- `mac_address` (string, nullable)
- `location_id` (integer, foreign key, required)
- `os_version` (string, nullable)
- `hardware_model` (string, nullable)
- `cpu_usage` (float, nullable)
- `memory_usage` (float, nullable)
- `disk_space_total` (integer, nullable, GB)
- `disk_space_used` (integer, nullable, GB)
- `temperature` (float, nullable, Celsius)
- `uptime` (integer, nullable, seconds)
- `last_scan_time` (datetime, nullable)
- `online_status` (boolean)
- `notes` (text, nullable)
- `created_at` (datetime)
- `updated_at` (datetime)

#### Location
- `id` (integer, primary key)
- `name` (string, unique, required)
- `description` (text, nullable)
- `created_at` (datetime)
- `updated_at` (datetime)

#### Service
- `id` (integer, primary key)
- `pi_id` (integer, foreign key, required)
- `name` (string, required)
- `type` (enum: 'docker' | 'systemd', required)
- `status` (enum: 'running' | 'stopped' | 'failed' | 'unknown')
- `start_time` (datetime, nullable)
- `restart_count` (integer, default 0)
- `auto_start_enabled` (boolean)
- `docker_image` (string, nullable, for Docker only)
- `ports` (json, nullable, list of exposed ports)
- `notes` (text, nullable)
- `created_at` (datetime)
- `updated_at` (datetime)

### API Design

#### REST Endpoints

**Pis**
- `GET /api/pis` - List all Pis with optional filters (location, status, search)
- `GET /api/pis/{id}` - Get Pi details including services
- `POST /api/pis` - Create new Pi
- `PUT /api/pis/{id}` - Update Pi metadata
- `DELETE /api/pis/{id}` - Delete Pi
- `POST /api/pis/{id}/scan` - Trigger service scan for specific Pi

**Locations**
- `GET /api/locations` - List all locations
- `POST /api/locations` - Create location
- `PUT /api/locations/{id}` - Update location
- `DELETE /api/locations/{id}` - Delete location (only if no Pis assigned)

**Services**
- `GET /api/pis/{pi_id}/services` - List services for a Pi
- `PUT /api/services/{id}` - Update service metadata (manual edit)
- `DELETE /api/services/{id}` - Delete service

**Discovery**
- `POST /api/discover` - Initiate network discovery scan
- `GET /api/discover/status` - Get discovery scan status

**Export/Import**
- `GET /api/export` - Export all data as JSON/YAML
- `POST /api/import` - Import data from JSON/YAML

### Component Interfaces

#### Discovery Service Interface
```python
class DiscoveryService:
    def discover_mdns() -> List[DiscoveredDevice]
    def discover_nmap(subnet: str) -> List[DiscoveredDevice]
    def discover_arp() -> List[DiscoveredDevice]
    def discover_all() -> List[DiscoveredDevice]
```

#### Scanner Service Interface
```python
class ScannerService:
    def scan_pi(pi: Pi) -> ScanResult
    def get_system_info(ssh_client) -> SystemInfo
    def get_docker_containers(ssh_client) -> List[DockerContainer]
    def get_systemd_services(ssh_client) -> List[SystemdService]
```

#### SSH Client Interface
```python
class SSHClient:
    def connect(host: str, username: str, key_path: str, timeout: int) -> Connection
    def execute_command(cmd: str) -> CommandResult
    def disconnect()
```

## Implementation Plan

### Phase 1: Foundation

**Goal:** Establish core infrastructure - database, API skeleton, basic data models

#### Subphase 1.1: Project Setup

**Task 1.1.1: Initialize project structure**
- Dependencies: None
- Create directory structure:
  ```
  PiTracker/
  ├── backend/
  │   ├── app/
  │   │   ├── api/
  │   │   ├── models/
  │   │   ├── services/
  │   │   ├── database.py
  │   │   └── main.py
  │   ├── tests/
  │   ├── requirements.txt
  │   └── README.md
  ├── frontend/
  │   ├── src/
  │   │   ├── components/
  │   │   ├── services/
  │   │   ├── App.jsx
  │   │   └── main.jsx
  │   ├── package.json
  │   └── README.md
  ├── docs/
  └── README.md
  ```
- Acceptance criteria: Directory structure exists, README files contain setup instructions

**Task 1.1.2: Backend environment setup**
- Dependencies: 1.1.1
- Create Python virtual environment
- Create requirements.txt with initial dependencies:
  - fastapi
  - uvicorn
  - sqlalchemy
  - pydantic
  - python-dotenv
  - paramiko (SSH)
  - pytest
- Install dependencies
- Acceptance criteria: `pip install -r requirements.txt` succeeds, venv activates

**Task 1.1.3: Frontend environment setup**
- Dependencies: 1.1.1
- Initialize React app with Vite
- Install initial dependencies:
  - react
  - react-dom
  - react-router-dom
  - axios
- Create basic project structure
- Acceptance criteria: `npm install` succeeds, `npm run dev` starts dev server

**Task 1.1.4: Database setup**
- Dependencies: 1.1.2
- Create SQLAlchemy database configuration
- Implement database connection and session management
- Create migration/initialization script
- Acceptance criteria: Database initializes successfully, connection works

#### Subphase 1.2: Data Models (depends on: 1.1)

**Task 1.2.1: Define SQLAlchemy models**
- Dependencies: 1.1.4
- Implement `Location` model
- Implement `Pi` model with all metadata fields
- Implement `Service` model
- Define relationships between models
- Acceptance criteria: Models defined, can create tables via SQLAlchemy

**Task 1.2.2: Create Pydantic schemas**
- Dependencies: 1.2.1
- Create request/response schemas for each model
- Implement validation rules
- Create schema for filters and search
- Acceptance criteria: Schemas defined and importable

**Task 1.2.3: Database initialization**
- Dependencies: 1.2.1
- Create database initialization script
- Add default "All" location
- Create sample seed data for development
- Acceptance criteria: Fresh database can be created with `init_db.py`

**Task 1.2.4: Test data models**
- Dependencies: 1.2.1, 1.2.2, 1.2.3
- Write unit tests for model creation
- Write unit tests for relationships
- Write unit tests for schema validation
- Run tests until passing
- Acceptance criteria: All model tests pass

#### Subphase 1.3: Basic API Skeleton (depends on: 1.2)

**Task 1.3.1: FastAPI application setup**
- Dependencies: 1.2.3
- Create main FastAPI application
- Configure CORS for local development
- Set up API router structure
- Add health check endpoint
- Acceptance criteria: FastAPI app starts, health check returns 200

**Task 1.3.2: Location API endpoints**
- Dependencies: 1.3.1
- Implement GET /api/locations
- Implement POST /api/locations
- Implement PUT /api/locations/{id}
- Implement DELETE /api/locations/{id}
- Add basic error handling
- Acceptance criteria: All endpoints respond correctly, CRUD operations work

**Task 1.3.3: Pi API endpoints (basic CRUD)**
- Dependencies: 1.3.1
- Implement GET /api/pis (list with filters)
- Implement GET /api/pis/{id}
- Implement POST /api/pis
- Implement PUT /api/pis/{id}
- Implement DELETE /api/pis/{id}
- Add filtering by location and status
- Add search by hostname/IP
- Acceptance criteria: All endpoints work, filtering and search functional

**Task 1.3.4: Service API endpoints**
- Dependencies: 1.3.1
- Implement GET /api/pis/{pi_id}/services
- Implement PUT /api/services/{id}
- Implement DELETE /api/services/{id}
- Acceptance criteria: Service CRUD operations work

**Task 1.3.5: Test API endpoints**
- Dependencies: 1.3.2, 1.3.3, 1.3.4
- Write integration tests for Location API
- Write integration tests for Pi API
- Write integration tests for Service API
- Run tests until passing
- Acceptance criteria: All API integration tests pass

### Phase 2: Frontend Foundation (depends on: Phase 1)

**Goal:** Build React frontend with basic UI components and API integration

#### Subphase 2.1: Core UI Components

**Task 2.1.1: API service layer**
- Dependencies: None (can start after 1.3.1)
- Create axios configuration
- Implement API client functions for all endpoints
- Add error handling
- Acceptance criteria: API functions callable, handle responses correctly

**Task 2.1.2: Routing setup**
- Dependencies: None
- Configure React Router
- Define routes:
  - / (Dashboard)
  - /pis/:id (Pi Detail)
  - /locations (Location Management)
  - /discover (Discovery)
- Create basic layout component with navigation
- Acceptance criteria: Routing works, navigation between pages functional

**Task 2.1.3: Dashboard component**
- Dependencies: 2.1.1, 2.1.2
- Create Pi list component
- Implement location filter
- Implement status filter
- Implement search functionality
- Display Pi cards with basic info (hostname, IP, status, location)
- Add loading and error states
- Acceptance criteria: Dashboard displays Pis, filtering and search work

**Task 2.1.4: Pi detail component**
- Dependencies: 2.1.1, 2.1.2
- Create Pi detail view
- Display all Pi metadata
- Display services list
- Show online/offline status with last scan time
- Add "Scan Now" button (functionality in Phase 3)
- Acceptance criteria: Pi detail page displays all information correctly

**Task 2.1.5: Pi CRUD forms**
- Dependencies: 2.1.1
- Create "Add Pi" form
- Create "Edit Pi" form
- Add form validation
- Integrate with API
- Show success/error notifications
- Acceptance criteria: Can create and edit Pis via UI, data persists

**Task 2.1.6: Location management**
- Dependencies: 2.1.1, 2.1.2
- Create location list view
- Create add/edit location forms
- Implement delete with confirmation
- Prevent deletion of locations with Pis
- Acceptance criteria: Full location CRUD via UI

**Task 2.1.7: Service editing**
- Dependencies: 2.1.4
- Create service edit form (notes, manual status changes)
- Implement delete service with confirmation
- Acceptance criteria: Can edit and delete services via UI

#### Subphase 2.2: UI Polish (depends on: 2.1)

**Task 2.2.1: Styling and layout**
- Dependencies: 2.1.3, 2.1.4, 2.1.6
- Apply consistent styling (CSS framework or custom CSS)
- Ensure responsive design
- Add icons for status indicators
- Improve visual hierarchy
- Acceptance criteria: UI looks polished and professional

**Task 2.2.2: Loading and error states**
- Dependencies: All 2.1 tasks
- Implement loading spinners/skeletons
- Implement error boundary component
- Add user-friendly error messages
- Acceptance criteria: All async operations show loading states, errors handled gracefully

**Task 2.2.3: Auto-refresh on page load**
- Dependencies: 2.1.3, 2.1.4
- Implement data refresh when dashboard loads
- Implement data refresh when Pi detail page loads
- Show last refresh timestamp
- Acceptance criteria: Data refreshes when navigating to pages

### Phase 3: Network Discovery (depends on: Phase 1)

**Goal:** Implement Pi discovery using mDNS, nmap, and ARP scanning

#### Subphase 3.1: Discovery Service Implementation

**Task 3.1.1: SSH client wrapper**
- Dependencies: 1.2.4
- Create SSH connection manager using paramiko
- Implement connection with SSH key authentication
- Implement command execution with timeout
- Add connection pooling for efficiency
- Handle connection errors gracefully
- Acceptance criteria: Can connect to Pi via SSH and execute commands

**Task 3.1.2: mDNS/Zeroconf discovery**
- Dependencies: None (parallel with 3.1.1)
- Install zeroconf library
- Implement mDNS browser for _ssh._tcp services
- Scan for .local hostnames
- Filter for Raspberry Pi devices
- Return list of discovered devices with hostname and IP
- Acceptance criteria: Discovers Raspberry Pis advertising via mDNS

**Task 3.1.3: Nmap discovery**
- Dependencies: None (parallel with 3.1.1, 3.1.2)
- Implement nmap wrapper (requires nmap installed)
- Scan local subnet for devices
- Extract MAC addresses
- Filter by Raspberry Pi Foundation MAC vendor prefix
- Return list of discovered devices with IP and MAC
- Acceptance criteria: Discovers Raspberry Pis via nmap scan

**Task 3.1.4: ARP discovery**
- Dependencies: None (parallel with 3.1.1, 3.1.2, 3.1.3)
- Implement ARP table parsing
- Alternative: Use scapy for ARP scanning
- Filter by Raspberry Pi MAC vendor prefixes
- Return list of discovered devices with IP and MAC
- Acceptance criteria: Discovers Raspberry Pis via ARP

**Task 3.1.5: Unified discovery service**
- Dependencies: 3.1.2, 3.1.3, 3.1.4
- Create DiscoveryService that runs all three methods
- Merge and deduplicate results
- Enrich results (attempt to resolve hostnames)
- Return consolidated list
- Acceptance criteria: Single discover() call returns results from all methods

**Task 3.1.6: Test discovery service**
- Dependencies: 3.1.5
- Write unit tests for each discovery method (mocked)
- Write integration test with real network (if possible)
- Test deduplication logic
- Run tests until passing
- Acceptance criteria: Discovery tests pass

#### Subphase 3.2: Discovery API and UI (depends on: 3.1, Phase 2)

**Task 3.2.1: Discovery API endpoint**
- Dependencies: 3.1.5, 1.3.5
- Implement POST /api/discover endpoint
- Run discovery asynchronously (background task)
- Return job ID for status checking
- Implement GET /api/discover/status endpoint
- Acceptance criteria: API initiates discovery, returns results

**Task 3.2.2: Discovery UI component**
- Dependencies: 3.2.1, 2.1.2
- Create discovery page
- Add "Scan Network" button
- Display discovered devices in a table
- Allow user to add discovered Pis (pre-fill form)
- Show scan progress/status
- Acceptance criteria: User can discover Pis and add them to inventory

**Task 3.2.3: Test discovery end-to-end**
- Dependencies: 3.2.2
- Manual test: Run discovery on local network
- Verify Pis are discovered
- Verify can add discovered Pi to inventory
- Run tests until working
- Acceptance criteria: Complete discovery workflow functional

### Phase 4: Pi Scanning (depends on: Phase 1, Phase 3.1.1)

**Goal:** Implement SSH-based scanning for Pi metadata and running services

#### Subphase 4.1: System Information Scanning

**Task 4.1.1: System info collector**
- Dependencies: 3.1.1
- Implement SSH commands to gather:
  - OS version (cat /etc/os-release)
  - Hardware model (cat /proc/cpuinfo, cat /proc/device-tree/model)
  - Uptime (cat /proc/uptime)
  - CPU usage (top -bn1 or /proc/stat)
  - Memory usage (free -m)
  - Disk usage (df -h)
  - Temperature (vcgencmd measure_temp or /sys/class/thermal)
- Parse command outputs
- Return structured SystemInfo object
- Acceptance criteria: Can retrieve all system info fields via SSH

**Task 4.1.2: Docker service scanner**
- Dependencies: 3.1.1
- Implement SSH command: docker ps -a --format json
- Parse container information
- Extract: name, image, status, start time, ports
- Handle case where Docker is not installed
- Return list of DockerContainer objects
- Acceptance criteria: Can scan Docker containers on Pi with Docker installed

**Task 4.1.3: Systemd service scanner**
- Dependencies: 3.1.1
- Implement SSH command: systemctl list-units --type=service --all --no-pager
- Parse systemd unit information
- Filter for relevant services (exclude system internals)
- Extract: name, status, start time
- Check if service is enabled: systemctl is-enabled
- Return list of SystemdService objects
- Acceptance criteria: Can scan systemd services on Pi

**Task 4.1.4: Unified scanner service**
- Dependencies: 4.1.1, 4.1.2, 4.1.3
- Create ScannerService.scan_pi() method
- Connect via SSH with timeout (15-30 seconds)
- Gather system info
- Scan Docker containers
- Scan systemd services
- Update Pi record in database
- Upsert services in database
- Handle connection failures gracefully
- Return ScanResult with status and data
- Acceptance criteria: Single scan_pi() call updates all Pi information

**Task 4.1.5: Test scanner service**
- Dependencies: 4.1.4
- Write unit tests for each scanner component (mocked SSH)
- Write integration test with real Pi (if available)
- Test error handling (unreachable Pi, wrong credentials)
- Run tests until passing
- Acceptance criteria: Scanner tests pass

#### Subphase 4.2: Scanning API and UI Integration (depends on: 4.1, Phase 2)

**Task 4.2.1: Scan API endpoint**
- Dependencies: 4.1.4, 1.3.5
- Implement POST /api/pis/{id}/scan endpoint
- Run scan asynchronously (background task)
- Update Pi and services in database
- Return scan results
- Handle errors and offline status
- Acceptance criteria: API endpoint triggers scan and updates database

**Task 4.2.2: Integrate scan into dashboard**
- Dependencies: 4.2.1, 2.1.3
- Add "Scan" button to each Pi card on dashboard
- Show scanning indicator
- Refresh Pi data after scan completes
- Display scan errors if any
- Acceptance criteria: Can trigger scan from dashboard, see updated data

**Task 4.2.3: Integrate scan into Pi detail page**
- Dependencies: 4.2.1, 2.1.4
- Add "Scan Now" button to Pi detail page
- Show scanning progress
- Refresh data after scan completes
- Display detailed scan results
- Show service changes (added/removed)
- Acceptance criteria: Can scan from detail page, see full results

**Task 4.2.4: Implement auto-refresh on page load**
- Dependencies: 4.2.1, 2.2.3
- When dashboard loads, trigger scan for all online Pis (in background)
- When Pi detail page loads, trigger scan for that Pi
- Don't block UI during scan
- Show last scan timestamp
- Acceptance criteria: Data auto-refreshes when navigating to pages

**Task 4.2.5: Test scanning end-to-end**
- Dependencies: 4.2.4
- Manual test: Scan real Raspberry Pi
- Verify system info is captured
- Verify Docker containers are detected
- Verify systemd services are detected
- Verify services are updated in database
- Run tests until working
- Acceptance criteria: Complete scanning workflow functional

### Phase 5: Data Export/Import (depends on: Phase 1)

**Goal:** Implement data export and import for backup and migration

#### Subphase 5.1: Export/Import Implementation

**Task 5.1.1: Export service**
- Dependencies: 1.2.4
- Implement export_data() function
- Query all Pis, locations, services from database
- Serialize to JSON and YAML formats
- Include metadata (export timestamp, version)
- Acceptance criteria: Can export all data to JSON/YAML

**Task 5.1.2: Import service**
- Dependencies: 1.2.4
- Implement import_data() function
- Parse JSON/YAML input
- Validate data structure
- Handle ID conflicts (regenerate IDs)
- Import locations, Pis, services
- Acceptance criteria: Can import previously exported data

**Task 5.1.3: Export/Import API endpoints**
- Dependencies: 5.1.1, 5.1.2, 1.3.5
- Implement GET /api/export?format=json|yaml
- Return file download
- Implement POST /api/import (file upload)
- Validate and import data
- Return import summary (counts, errors)
- Acceptance criteria: API endpoints work for export and import

**Task 5.1.4: Test export/import**
- Dependencies: 5.1.3
- Write unit tests for export serialization
- Write unit tests for import parsing
- Write integration test: export -> import -> verify data
- Run tests until passing
- Acceptance criteria: Export/import tests pass

#### Subphase 5.2: Export/Import UI (depends on: 5.1, Phase 2)

**Task 5.2.1: Export UI**
- Dependencies: 5.1.3, 2.1.2
- Add "Export Data" button to settings/menu
- Allow user to choose JSON or YAML format
- Trigger download
- Show success message
- Acceptance criteria: User can export data via UI

**Task 5.2.2: Import UI**
- Dependencies: 5.1.3, 2.1.2
- Add "Import Data" button to settings/menu
- File upload input
- Show import progress
- Display import summary
- Handle import errors
- Acceptance criteria: User can import data via UI

**Task 5.2.3: Test export/import end-to-end**
- Dependencies: 5.2.2
- Manual test: Export data
- Clear database or use different instance
- Import data
- Verify all Pis, locations, services are restored
- Run tests until working
- Acceptance criteria: Complete export/import workflow functional

### Phase 6: Polish and Documentation (depends on: All previous phases)

**Goal:** Finalize application with documentation, deployment guide, and final testing

#### Subphase 6.1: Documentation

**Task 6.1.1: User documentation**
- Dependencies: None
- Write README.md with:
  - Project overview
  - Features list
  - Screenshots
- Write USER_GUIDE.md with:
  - How to add Pis manually
  - How to discover Pis
  - How to scan Pis
  - How to manage locations
  - How to export/import data
- Acceptance criteria: Documentation is clear and comprehensive

**Task 6.1.2: Developer documentation**
- Dependencies: None (parallel with 6.1.1)
- Write DEVELOPMENT.md with:
  - Architecture overview
  - Setup instructions
  - Running tests
  - API documentation (link to FastAPI /docs)
- Add code comments to complex functions
- Acceptance criteria: Developer can set up and understand codebase

**Task 6.1.3: Deployment guide**
- Dependencies: None (parallel with 6.1.1, 6.1.2)
- Write DEPLOYMENT.md with:
  - Prerequisites (Python, Node.js, nmap, etc.)
  - Virtual environment setup
  - Frontend build process
  - Running on macOS
  - Running on Raspberry Pi
  - SSH key configuration
  - VPN setup considerations
- Create deployment scripts if helpful
- Acceptance criteria: User can deploy application following guide

#### Subphase 6.2: Final Testing and Refinement (depends on: 6.1)

**Task 6.2.1: End-to-end testing**
- Dependencies: All Phase 5 tasks
- Test complete workflow:
  - Fresh installation
  - Add locations
  - Discover Pis
  - Add Pis manually
  - Scan Pis
  - View dashboard with filters
  - Edit Pi and service information
  - Export data
  - Import data
- Document any issues found
- Fix critical bugs
- Acceptance criteria: Complete application workflow works smoothly

**Task 6.2.2: Cross-platform testing**
- Dependencies: 6.2.1, 6.1.3
- Test on macOS
- Test on Raspberry Pi (if available)
- Verify UI on multiple browsers
- Fix platform-specific issues
- Acceptance criteria: Application works on both target platforms

**Task 6.2.3: Performance testing**
- Dependencies: 6.2.1
- Test with 20+ Pis in database
- Test discovery with multiple devices
- Test concurrent scans
- Verify acceptable performance
- Optimize if needed
- Acceptance criteria: Application performs well with realistic data

**Task 6.2.4: Security review**
- Dependencies: 6.2.1
- Verify SSH keys are not stored in database
- Verify no credentials in logs
- Check for SQL injection vulnerabilities (using SQLAlchemy should prevent)
- Review error messages for information leakage
- Acceptance criteria: No critical security issues found

**Task 6.2.5: Final polish**
- Dependencies: 6.2.1, 6.2.2, 6.2.3, 6.2.4
- Fix minor UI inconsistencies
- Improve error messages
- Add any missing loading indicators
- Final code cleanup
- Update version to 1.0.0
- Acceptance criteria: Application is production-ready

## Testing Strategy

### Unit Testing
- **MUST** write unit tests for:
  - Data models and schemas
  - Business logic in service classes
  - Data serialization/deserialization
  - Utility functions
- **SHOULD** use pytest for Python tests
- **MUST** achieve reasonable coverage (aim for >70% of business logic)
- **MUST** run unit tests after each subphase implementation

### Integration Testing
- **MUST** write integration tests for:
  - API endpoints (request/response validation)
  - Database operations
  - Export/import workflows
- **MUST** use pytest with test database
- **MUST** test error handling and edge cases
- **MUST** run integration tests after each phase

### Manual Testing
- **MUST** perform manual end-to-end testing after Phase 6.2.1
- **MUST** test on both macOS and Raspberry Pi (if available)
- **MUST** test with real Raspberry Pi devices
- **SHOULD** test with multiple browsers

### Test Data
- **MUST** create seed data for development and testing
- **SHOULD** include various scenarios:
  - Online and offline Pis
  - Multiple locations
  - Pis with and without Docker/systemd services
  - Edge cases (very long names, special characters)

## Deployment

### Prerequisites
- Python 3.9 or higher
- Node.js 16 or higher
- nmap (for network discovery)
- SSH access to Raspberry Pis with key-based authentication

### Backend Deployment

1. **Create virtual environment:**
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate  # On Mac/Linux
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize database:**
   ```bash
   python -m app.init_db
   ```

4. **Run backend:**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

### Frontend Deployment

1. **Install dependencies:**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure API endpoint:**
   - Create `.env` file with `VITE_API_URL=http://localhost:8000`

3. **Run development server:**
   ```bash
   npm run dev
   ```

4. **Or build for production:**
   ```bash
   npm run build
   # Serve dist/ directory with any static file server
   ```

### Production Deployment

**On macOS or Raspberry Pi:**
- Use virtual environment as described above
- Run backend with uvicorn
- Serve frontend build with nginx or built-in Python server
- **SHOULD** use process manager (systemd on Linux, launchd on macOS) for always-on deployment

### Configuration

- **Database location:** Default is `backend/pitracker.db`, configurable via environment variable
- **SSH key path:** Default is `~/.ssh/id_rsa`, configurable in settings
- **Discovery timeouts:** Configurable in backend config
- **SSH timeouts:** Default 30 seconds, configurable

## Future Enhancements

The following features are explicitly out of scope for initial implementation but the architecture SHOULD support adding them later:

1. **Lightweight Agent Support**
   - Small service installable on each Pi
   - Reports status via HTTP API
   - More reliable than SSH-only approach
   - Architecture: Add agent_enabled flag to Pi model, add agent discovery method

2. **Authentication System**
   - User accounts with login
   - Password or SSO authentication
   - Architecture: Add User model, session management, protect API endpoints

3. **Alerting**
   - Email/webhook notifications for offline Pis
   - Service failure alerts
   - Architecture: Add Alert model, notification service, rules engine

4. **Historical Data**
   - Track Pi metadata over time
   - Service uptime history
   - Resource usage trends
   - Architecture: Add time-series tables, charting in UI

5. **Multi-user Support**
   - Share Pi inventory across team
   - User permissions and roles
   - Architecture: Add user_id to models, permission checks in API

6. **Mobile App**
   - Native iOS/Android apps
   - Same backend API
   - Architecture: API is already designed for multiple clients

7. **Bulk Operations**
   - Scan all Pis at once
   - Bulk edit locations
   - Batch export/import
   - Architecture: Add batch API endpoints, queue system for concurrent scans

## Architecture Notes for Future Agent Support

To support adding a lightweight agent in the future without major refactoring:

1. **Scanner Service Abstraction:**
   - Current: `ScannerService` uses SSH directly
   - Future: Abstract to `ScanStrategy` interface with `SSHScanStrategy` and `AgentScanStrategy` implementations
   - Pi model should have `scan_method` field (enum: 'ssh' | 'agent')

2. **Agent Communication:**
   - Agent would expose HTTP API on each Pi
   - Endpoints: GET /health, GET /system-info, GET /services
   - Agent authenticates to PiTracker backend with API key
   - PiTracker polls agent or agent pushes data

3. **Discovery Enhancement:**
   - Agent could advertise via mDNS with custom service type
   - Auto-register with PiTracker on startup if on same network

4. **Graceful Fallback:**
   - If agent is unavailable, fall back to SSH scanning
   - UI should show scan method used

## Rationale for Major Decisions

**Why FastAPI over Flask?**
- Better async support for concurrent scanning operations
- Built-in OpenAPI documentation
- Type hints and automatic validation
- Modern, growing ecosystem

**Why React over Vue?**
- User preference (Question 10)
- Larger community and job market
- More third-party libraries available

**Why SQLite over PostgreSQL?**
- No separate database server needed
- Single file, easy to backup
- Sufficient for hobbyist scale (< 100 Pis)
- Easy to move between Mac and Pi deployments

**Why SSH over agent-first approach?**
- No installation required on Pis
- Works with existing SSH infrastructure
- Simpler initial implementation
- Architecture supports adding agent later

**Why multi-method discovery?**
- Different methods have different strengths
- mDNS: Best for standard Pi configurations
- Nmap: Most comprehensive, finds all devices
- ARP: Fast and lightweight
- Combining all three maximizes discovery success

**Why no authentication initially?**
- Simpler for personal use on trusted networks
- Reduces initial development time
- Can be added later without major refactoring
- Most hobbyists run this locally or on VPN

**Why manual location assignment for discovered Pis?**
- Cannot automatically determine which physical location a Pi is in
- User knows their infrastructure better than the system
- Simpler than trying to guess based on network topology
- Clear and predictable behavior
