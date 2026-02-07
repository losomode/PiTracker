# PiTracker Backend

FastAPI-based REST API for PiTracker.

## Setup

1. Create virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Initialize database:
   ```bash
   python -m app.init_db
   ```

4. Run development server:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Testing

```bash
pytest
```

## Structure

- `app/api/` - API endpoint routers
- `app/models/` - SQLAlchemy database models
- `app/services/` - Business logic (discovery, scanning, etc.)
- `app/database.py` - Database configuration
- `app/main.py` - FastAPI application entry point
- `tests/` - Unit and integration tests
