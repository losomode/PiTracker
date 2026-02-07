# PiTracker

A web-based inventory management system for tracking Raspberry Pi devices across multiple physical locations.

## Features

- **Manual and automatic Pi discovery** via mDNS, nmap, and ARP scanning
- **SSH-based service scanning** for Docker containers and systemd services
- **Multi-location support** for Pis on different physical networks (VPN-connected)
- **Detailed hardware monitoring** including CPU, memory, disk space, and temperature
- **Filterable dashboard** with search capabilities
- **Data export** to JSON/YAML

## Tech Stack

- **Backend:** Python 3.9+ with FastAPI
- **Frontend:** React with Vite
- **Database:** SQLite
- **Deployment:** Python virtual environment

## Quick Start

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for detailed setup instructions.

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m app.init_db
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Documentation

- [User Guide](docs/USER_GUIDE.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Specification](SPECIFICATION.md)

## Project Structure

```
PiTracker/
├── backend/           # FastAPI backend
│   ├── app/
│   │   ├── api/      # API endpoints
│   │   ├── models/   # SQLAlchemy models
│   │   ├── services/ # Business logic
│   │   ├── database.py
│   │   └── main.py
│   └── tests/        # Backend tests
├── frontend/         # React frontend
│   └── src/
│       ├── components/
│       ├── services/
│       └── App.jsx
└── docs/            # Documentation
```

## License

MIT License - See LICENSE file for details
