# PiTracker Frontend

React-based single-page application for PiTracker.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Configure API endpoint (create `.env` file):
   ```
   VITE_API_URL=http://localhost:8000
   ```

3. Run development server:
   ```bash
   npm run dev
   ```

4. Build for production:
   ```bash
   npm run build
   ```

## Structure

- `src/components/` - React components
- `src/services/` - API client and utilities
- `src/App.jsx` - Main application component
- `src/main.jsx` - Application entry point

## Technology

- React 18
- React Router for routing
- Axios for API calls
- Vite for build tooling
