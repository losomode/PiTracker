import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import ErrorBoundary from './components/ErrorBoundary';
import Dashboard from './components/Dashboard';
import PiDetail from './components/PiDetail';
import Locations from './components/Locations';
import Discovery from './components/Discovery';
import './App.css';

function App() {
  return (
    <ErrorBoundary>
      <Router>
        <div className="App">
          <nav className="navbar">
            <div className="nav-brand">
              <Link to="/">🥧 PiTracker</Link>
            </div>
            <ul className="nav-links">
              <li><Link to="/">Dashboard</Link></li>
              <li><Link to="/locations">Locations</Link></li>
              <li><Link to="/discover">Discover</Link></li>
            </ul>
          </nav>

          <main className="main-content">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/pis/:id" element={<PiDetail />} />
              <Route path="/locations" element={<Locations />} />
              <Route path="/discover" element={<Discovery />} />
            </Routes>
          </main>
        </div>
      </Router>
    </ErrorBoundary>
  );
}

export default App;
