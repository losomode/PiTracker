# PiTracker

A comprehensive Raspberry Pi inventory management system with network discovery, SSH inspection, and service monitoring.

## Features

### Network Discovery
- **Multi-method discovery**: mDNS/Zeroconf, ARP table scanning, and nmap network scanning
- **Location-based scanning**: Scan specific network subnets by location
- **Real-time progress**: Live streaming updates during network discovery
- **Smart deduplication**: Automatically handles devices with multiple IP addresses
- **Auto-merge**: Detects duplicate devices (WiFi + Ethernet) via CPU serial number

### Device Management
- **Multi-interface support**: Track devices with multiple network interfaces (WiFi, Ethernet)
- **SSH inspection**: Remotely collect system information via SSH
- **Service monitoring**: Discover and track Docker containers and systemd services
- **Use case detection**: Automatically identify Pi-hole, Home Assistant, web servers, etc.
- **Resource monitoring**: CPU, memory, disk, temperature, and uptime tracking

### UI Features
- **Dashboard**: Overview of all devices with filtering and search
- **Location management**: Organize devices by physical location with subnet assignment
- **Network visualization**: See all IPs and MACs per device
- **Real-time updates**: Live progress during scans and inspections

## Tech Stack

### Backend
- **FastAPI**: Modern Python web framework
- **SQLAlchemy**: ORM for database management
- **Paramiko**: SSH client for remote inspection
- **Zeroconf**: mDNS/Bonjour discovery
- **Pytest**: Comprehensive test suite (82% coverage, 144 tests)

### Frontend
- **React**: Modern UI framework
- **React Router**: Client-side routing
- **Axios**: HTTP client

## Setup

### Prerequisites
- Python 3.9+
- Node.js 16+
- nmap (optional, for network scanning)

### Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 -m app.init_db
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm start
```

Visit `http://localhost:3000`

## Usage

1. **Add Locations** with network subnets
2. **Discover Devices** via network scanning
3. **Add to Inventory** with SSH credentials
4. **Inspect Devices** to collect system info and auto-merge duplicates
5. **Monitor Services** (Docker, systemd)

## Multi-Interface Detection

When a Pi has WiFi + Ethernet, PiTracker:
1. Discovers both interfaces as separate devices
2. Auto-merges them during first inspection (via CPU serial number)
3. Shows all IPs and MACs on a single device entry

## Testing

```bash
cd backend
pytest --cov=app
```

**Coverage: 82%** (144 tests)

## API Documentation

Visit `http://localhost:8000/docs` for interactive API docs.

## License

MIT
