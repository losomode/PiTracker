import React, { useState, useEffect } from 'react';
import { locationsApi } from '../services/api';
import Loading from './Loading';
import './Locations.css';

function Locations() {
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isAdding, setIsAdding] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({ name: '', description: '', subnet: '' });

  useEffect(() => {
    loadLocations();
  }, []);

  const loadLocations = async () => {
    try {
      setLoading(true);
      const res = await locationsApi.getAll();
      setLocations(res.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load locations');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingId) {
        await locationsApi.update(editingId, formData);
      } else {
        await locationsApi.create(formData);
      }
      await loadLocations();
      setIsAdding(false);
      setEditingId(null);
      setFormData({ name: '', description: '', subnet: '' });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save location');
    }
  };

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Delete location "${name}"?`)) return;
    try {
      await locationsApi.delete(id);
      await loadLocations();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to delete location');
    }
  };

  const startEdit = (location) => {
    setEditingId(location.id);
    setFormData({ 
      name: location.name, 
      description: location.description || '',
      subnet: location.subnet || ''
    });
    setIsAdding(true);
  };

  const cancelEdit = () => {
    setIsAdding(false);
    setEditingId(null);
    setFormData({ name: '', description: '', subnet: '' });
  };

  return (
    <div className="locations">
      <div className="locations-header">
        <h1>Location Management</h1>
        <button onClick={() => setIsAdding(true)} className="btn btn-primary" disabled={isAdding}>
          + Add Location
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {isAdding && (
        <form onSubmit={handleSubmit} className="location-form">
          <h2>{editingId ? 'Edit Location' : 'New Location'}</h2>
          <div className="form-group">
            <label>Name *</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              required
              placeholder="Home, Office, etc."
            />
          </div>
          <div className="form-group">
            <label>Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData({...formData, description: e.target.value})}
              rows="3"
              placeholder="Optional description..."
            />
          </div>
          <div className="form-group">
            <label>Subnet (CIDR notation)</label>
            <input
              type="text"
              value={formData.subnet}
              onChange={(e) => setFormData({...formData, subnet: e.target.value})}
              placeholder="e.g., 192.168.1.0/24 (for network discovery)"
            />
            <small style={{color: '#666'}}>Optional: Enables location-based network scanning</small>
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary">Save</button>
            <button type="button" onClick={cancelEdit} className="btn btn-secondary">Cancel</button>
          </div>
        </form>
      )}

      {loading ? (
        <Loading message="Loading locations..." />
      ) : (
        <div className="locations-list">
          {locations.map(location => (
            <div key={location.id} className="location-card">
              <div className="location-info">
                <h3>{location.name}</h3>
                {location.description && <p>{location.description}</p>}
                {location.subnet && (
                  <div style={{margin: '0.5rem 0', padding: '0.25rem 0.5rem', backgroundColor: '#e7f3ff', borderRadius: '4px', display: 'inline-block', color: '#004085'}}>
                    <small><strong>Subnet:</strong> {location.subnet}</small>
                  </div>
                )}
                <span className="location-meta">
                  Created: {new Date(location.created_at).toLocaleDateString()}
                </span>
              </div>
              <div className="location-actions">
                <button onClick={() => startEdit(location)} className="btn btn-secondary">Edit</button>
                <button onClick={() => handleDelete(location.id, location.name)} className="btn btn-danger">
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default Locations;
