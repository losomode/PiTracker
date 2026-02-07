import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { pisApi, locationsApi } from '../services/api';
import './Dashboard.css';

function Dashboard() {
  const navigate = useNavigate();
  const [pis, setPis] = useState([]);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [scanningPi, setScanningPi] = useState(null);
  
  // Filters
  const [locationFilter, setLocationFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [pisRes, locsRes] = await Promise.all([
        pisApi.getAll(),
        locationsApi.getAll()
      ]);
      setPis(pisRes.data);
      setLocations(locsRes.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const handleFilter = async () => {
    try {
      setLoading(true);
      const params = {};
      if (locationFilter) params.location_id = locationFilter;
      if (statusFilter !== '') params.online_status = statusFilter === 'online';
      if (searchQuery) params.search = searchQuery;
      
      const res = await pisApi.getAll(params);
      setPis(res.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to filter Pis');
    } finally {
      setLoading(false);
    }
  };

  const resetFilters = () => {
    setLocationFilter('');
    setStatusFilter('');
    setSearchQuery('');
    loadData();
  };

  const handleScan = async (e, piId) => {
    e.preventDefault(); // Prevent navigation
    e.stopPropagation();
    
    setScanningPi(piId);
    setError(null);
    
    try {
      await pisApi.scan(piId);
      // Refresh the Pi list to show updated data
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to scan Pi');
    } finally {
      setScanningPi(null);
    }
  };

  if (loading && pis.length === 0) {
    return <div className="loading">Loading...</div>;
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Raspberry Pi Dashboard</h1>
        <div className="header-actions">
          <button 
            onClick={loadData} 
            className="btn btn-secondary"
            disabled={loading}
            title="Refresh data"
          >
            {loading ? '⟳ Refreshing...' : '↻ Refresh'}
          </button>
          <Link to="/pis/new" className="btn btn-primary">+ Add Pi</Link>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      {/* Filters */}
      <div className="filters">
        <div className="filter-group">
          <label>Location:</label>
          <select 
            value={locationFilter} 
            onChange={(e) => setLocationFilter(e.target.value)}
          >
            <option value="">All Locations</option>
            {locations.map(loc => (
              <option key={loc.id} value={loc.id}>{loc.name}</option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label>Status:</label>
          <select 
            value={statusFilter} 
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
          </select>
        </div>

        <div className="filter-group">
          <label>Search:</label>
          <input
            type="text"
            placeholder="Hostname or IP..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleFilter()}
          />
        </div>

        <button onClick={handleFilter} className="btn btn-secondary">Apply Filters</button>
        <button onClick={resetFilters} className="btn btn-secondary">Reset</button>
      </div>

      {/* Pi Cards */}
      <div className="pi-grid">
        {pis.length === 0 ? (
          <div className="no-pis">
            <p>No Pis found. <Link to="/pis/new">Add your first Pi</Link></p>
          </div>
        ) : (
          pis.map(pi => (
            <div key={pi.id} className="pi-card-wrapper">
              <Link to={`/pis/${pi.id}`} className="pi-card">
                <div className="pi-card-header">
                  <h3>{pi.hostname}</h3>
                  <span className={`status-badge ${pi.online_status ? 'online' : 'offline'}`}>
                    {pi.online_status ? '● Online' : '○ Offline'}
                  </span>
                </div>
                <div className="pi-card-body">
                  <p>
                    <strong>IP:</strong> {pi.ip_address}
                    {pi.additional_ips && pi.additional_ips.length > 0 && (
                      <span style={{marginLeft: '0.5rem', fontSize: '0.85em', color: '#61dafb'}}>
                        +{pi.additional_ips.length} more
                      </span>
                    )}
                  </p>
                  {pi.mac_address && (
                    <p>
                      <strong>MAC:</strong> {pi.mac_address}
                      {pi.additional_macs && pi.additional_macs.length > 0 && (
                        <span style={{marginLeft: '0.5rem', fontSize: '0.85em', color: '#61dafb'}}>
                          +{pi.additional_macs.length} more
                        </span>
                      )}
                    </p>
                  )}
                  {pi.serial_number && (
                    <p style={{fontSize: '0.85em', color: '#888'}}>
                      <strong>Serial:</strong> <span style={{fontFamily: 'monospace'}}>{pi.serial_number}</span>
                    </p>
                  )}
                  {pi.hardware_model && <p><strong>Model:</strong> {pi.hardware_model}</p>}
                  
                  {/* Use Cases */}
                  {pi.detected_uses && pi.detected_uses.length > 0 && (
                    <div className="use-cases-compact">
                      {pi.detected_uses.slice(0, 3).map((useCase, idx) => (
                        <span key={idx} className="use-badge" title={`${useCase.confidence}% confidence`}>
                          {useCase.name}
                        </span>
                      ))}
                      {pi.detected_uses.length > 3 && (
                        <span className="use-badge-more">+{pi.detected_uses.length - 3}</span>
                      )}
                    </div>
                  )}
                  
                  {pi.last_scan_time && (
                    <p className="last-scan">
                      Last scan: {new Date(pi.last_scan_time).toLocaleString()}
                    </p>
                  )}
                </div>
                {pi.notes && (
                  <div className="pi-card-notes">
                    {pi.notes}
                  </div>
                )}
              </Link>
              <button
                onClick={(e) => handleScan(e, pi.id)}
                disabled={scanningPi === pi.id}
                className="btn-scan"
                title="Scan this Pi"
              >
                {scanningPi === pi.id ? '⟳ Scanning...' : '🔍 Scan'}
              </button>
            </div>
          ))
        )}
      </div>

      <div className="dashboard-stats">
        <div className="stat">
          <span className="stat-value">{pis.length}</span>
          <span className="stat-label">Total Pis</span>
        </div>
        <div className="stat">
          <span className="stat-value">{pis.filter(p => p.online_status).length}</span>
          <span className="stat-label">Online</span>
        </div>
        <div className="stat">
          <span className="stat-value">{pis.filter(p => !p.online_status).length}</span>
          <span className="stat-label">Offline</span>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
