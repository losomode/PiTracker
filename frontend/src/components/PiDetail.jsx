import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { pisApi, servicesApi, locationsApi } from '../services/api';
import Loading from './Loading';
import './PiDetail.css';

function PiDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [pi, setPi] = useState(null);
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [inspecting, setInspecting] = useState(false);
  const [isEditing, setIsEditing] = useState(id === 'new');
  const [formData, setFormData] = useState({
    hostname: '',
    ip_address: '',
    mac_address: '',
    location_id: '',
    ssh_port: 22,
    ssh_username: 'pi',
    ssh_password: '',
    ssh_key_path: '',
    notes: ''
  });

  useEffect(() => {
    loadData();
  }, [id]);

  const loadData = async () => {
    try {
      setLoading(true);
      const locsRes = await locationsApi.getAll();
      setLocations(locsRes.data);

      if (id !== 'new') {
        const piRes = await pisApi.getById(id);
        setPi(piRes.data);
        setFormData({
          hostname: piRes.data.hostname,
          ip_address: piRes.data.ip_address,
          mac_address: piRes.data.mac_address || '',
          location_id: piRes.data.location_id,
          ssh_port: piRes.data.ssh_port || 22,
          ssh_username: piRes.data.ssh_username || 'pi',
          ssh_password: '',
          ssh_key_path: piRes.data.ssh_key_path || '',
          notes: piRes.data.notes || ''
        });
      } else {
        if (locsRes.data.length > 0) {
          setFormData(prev => ({ ...prev, location_id: locsRes.data[0].id }));
        }
      }
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      setLoading(true);
      if (id === 'new') {
        await pisApi.create(formData);
        navigate('/');
      } else {
        await pisApi.update(id, formData);
        await loadData();
        setIsEditing(false);
      }
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save Pi');
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this Pi?')) return;
    try {
      setLoading(true);
      await pisApi.delete(id);
      navigate('/');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to delete Pi');
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleInspect = async () => {
    console.log(`Starting inspection for Pi ID: ${id}`);
    setInspecting(true);
    setError(null);
    setSuccess(null);
    
    try {
      console.log('Sending inspect request...');
      const response = await pisApi.inspect(id);
      console.log('Inspect response:', response.data);
      
      // Check if Pi was merged (the response contains the kept Pi's data)
      const keptPiId = response.data.pi?.id;
      if (response.data.merged && keptPiId && keptPiId !== parseInt(id)) {
        // Pi was merged into a different device, redirect to the kept device
        console.log(`Pi merged into device ${keptPiId}, redirecting...`);
        navigate(`/pis/${keptPiId}`);
        return;
      }
      
      // Reload Pi data to show updated info
      await loadData();
      
      // Show success message
      const message = response.data.message || 'Inspection completed successfully';
      const servicesFound = response.data.services_found || 0;
      setSuccess(`${message}. Found ${servicesFound} service(s).`);
      console.log('Inspection successful:', message);
      
      // Clear success message after 5 seconds
      setTimeout(() => setSuccess(null), 5000);
    } catch (err) {
      console.error('Inspection failed:', err);
      console.error('Error response:', err.response?.data);
      const errorMsg = err.response?.data?.detail || 'Failed to inspect Pi';
      setError(errorMsg);
    } finally {
      setInspecting(false);
    }
  };

  if (loading && !pi && id !== 'new') {
    return <Loading message="Loading Pi details..." />;
  }

  if (isEditing || id === 'new') {
    return (
      <div className="pi-detail">
        <div className="detail-header">
          <h1>{id === 'new' ? 'Add New Pi' : 'Edit Pi'}</h1>
        </div>
        {error && <div className="error">{error}</div>}
        <form onSubmit={handleSubmit} className="pi-form">
          <div className="form-group">
            <label>Hostname *</label>
            <input type="text" name="hostname" value={formData.hostname} onChange={handleChange} required placeholder="raspberrypi-01" />
          </div>
          <div className="form-group">
            <label>IP Address *</label>
            <input type="text" name="ip_address" value={formData.ip_address} onChange={handleChange} required placeholder="192.168.1.100" />
          </div>
          <div className="form-group">
            <label>MAC Address</label>
            <input type="text" name="mac_address" value={formData.mac_address} onChange={handleChange} placeholder="AA:BB:CC:DD:EE:FF" />
          </div>
          <div className="form-group">
            <label>Location *</label>
            <select name="location_id" value={formData.location_id} onChange={handleChange} required>
              <option value="">Select a location</option>
              {locations.map(loc => (<option key={loc.id} value={loc.id}>{loc.name}</option>))}
            </select>
          </div>
          <div className="form-group">
            <label>SSH Port</label>
            <input type="number" name="ssh_port" value={formData.ssh_port} onChange={handleChange} required />
          </div>
          <div className="form-group">
            <label>SSH Username</label>
            <input type="text" name="ssh_username" value={formData.ssh_username} onChange={handleChange} required />
          </div>
          <div className="form-group">
            <label>SSH Password</label>
            <input type="password" name="ssh_password" value={formData.ssh_password} onChange={handleChange} placeholder="Leave empty if using key only" />
            <small>Used for password auth or to decrypt encrypted SSH keys</small>
          </div>
          <div className="form-group">
            <label>SSH Key Path</label>
            <input type="text" name="ssh_key_path" value={formData.ssh_key_path} onChange={handleChange} placeholder="e.g., /Users/you/.ssh/id_rsa" />
            <small>Leave empty to use default (~/.ssh/id_rsa)</small>
          </div>
          <div className="form-group">
            <label>Notes</label>
            <textarea name="notes" value={formData.notes} onChange={handleChange} rows="4" placeholder="Additional notes..." />
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Saving...' : id === 'new' ? 'Create Pi' : 'Save Changes'}
            </button>
            <button type="button" className="btn btn-secondary" onClick={() => id === 'new' ? navigate('/') : setIsEditing(false)}>
              Cancel
            </button>
          </div>
        </form>
      </div>
    );
  }

  if (!pi) return null;
  const location = locations.find(l => l.id === pi.location_id);

  return (
    <div className="pi-detail">
      <div className="detail-header">
        <div>
          <Link to="/" className="back-link">← Back</Link>
          <h1>{pi.hostname}</h1>
          <span className={`status-badge ${pi.online_status ? 'online' : 'offline'}`}>
            {pi.online_status ? '● Online' : '○ Offline'}
          </span>
        </div>
        <div className="header-actions">
          <button onClick={handleInspect} className="btn btn-primary" disabled={inspecting}>
            {inspecting ? '⟳ Inspecting...' : '🔍 Inspect'}
          </button>
          <button onClick={() => setIsEditing(true)} className="btn btn-secondary">Edit</button>
          <button onClick={handleDelete} className="btn btn-danger">Delete</button>
        </div>
      </div>
      {error && <div className="error">{error}</div>}
      {success && <div className="success">{success}</div>}
      
      {/* Use Cases Section */}
      {pi.detected_uses && pi.detected_uses.length > 0 && (
        <div className="use-cases-banner">
          <h2>🎯 Detected Use Cases</h2>
          <div className="use-cases-grid">
            {pi.detected_uses.map((useCase, idx) => (
              <div key={idx} className={`use-case-badge confidence-${Math.floor(useCase.confidence * 10)}`}>
                <span className="use-case-name">{useCase.name}</span>
                <span className="use-case-confidence">{Math.round(useCase.confidence * 100)}%</span>
              </div>
            ))}
          </div>
        </div>
      )}
      
      <div className="detail-grid">
        <div className="detail-card">
          <h2>Basic Information</h2>
          <div className="info-grid">
            <div className="info-item">
              <span className="info-label">IP{pi.additional_ips && pi.additional_ips.length > 0 ? 's' : ''}</span>
              <span>
                <div>{pi.ip_address} (primary)</div>
                {pi.additional_ips && pi.additional_ips.length > 0 && (
                  <div style={{marginTop: '0.25rem', fontSize: '0.9em', color: '#888'}}>
                    {pi.additional_ips.map((ip, idx) => (
                      <div key={idx}>{ip}</div>
                    ))}
                  </div>
                )}
              </span>
            </div>
            <div className="info-item">
              <span className="info-label">MAC{pi.additional_macs && pi.additional_macs.length > 0 ? 's' : ''}</span>
              <span>
                <div>{pi.mac_address || 'N/A'} {pi.mac_address && '(primary)'}</div>
                {pi.additional_macs && pi.additional_macs.length > 0 && (
                  <div style={{marginTop: '0.25rem', fontSize: '0.9em', color: '#888'}}>
                    {pi.additional_macs.map((mac, idx) => (
                      <div key={idx}>{mac}</div>
                    ))}
                  </div>
                )}
              </span>
            </div>
            {pi.serial_number && (
              <div className="info-item">
                <span className="info-label">Serial</span>
                <span style={{fontFamily: 'monospace', fontSize: '0.9em'}}>{pi.serial_number}</span>
              </div>
            )}
            <div className="info-item"><span className="info-label">Location</span><span>{location?.name || 'Unknown'}</span></div>
            <div className="info-item"><span className="info-label">SSH</span><span>{pi.ssh_username}@{pi.ip_address}:{pi.ssh_port}</span></div>
            <div className="info-item"><span className="info-label">Last Inspection</span><span>{pi.last_scan_time ? new Date(pi.last_scan_time).toLocaleString() : 'Never'}</span></div>
          </div>
        </div>
        {(pi.os_version || pi.hardware_model || pi.cpu_usage !== null) && (
          <div className="detail-card">
            <h2>System Information</h2>
            <div className="info-grid">
              {pi.os_version && <div className="info-item"><span className="info-label">OS</span><span>{pi.os_version}</span></div>}
              {pi.hardware_model && <div className="info-item"><span className="info-label">Model</span><span>{pi.hardware_model}</span></div>}
              {pi.cpu_usage !== null && <div className="info-item"><span className="info-label">CPU Usage</span><span>{pi.cpu_usage}%</span></div>}
              {pi.memory_usage !== null && <div className="info-item"><span className="info-label">Memory</span><span>{pi.memory_usage}%</span></div>}
              {pi.disk_space_total && <div className="info-item"><span className="info-label">Disk</span><span>{pi.disk_space_used}/{pi.disk_space_total} GB</span></div>}
              {pi.temperature !== null && <div className="info-item"><span className="info-label">Temp</span><span>{pi.temperature}°C</span></div>}
              {pi.uptime !== null && <div className="info-item"><span className="info-label">Uptime</span><span>{Math.floor(pi.uptime / 86400)}d {Math.floor((pi.uptime % 86400) / 3600)}h</span></div>}
            </div>
          </div>
        )}
        <div className="detail-card">
          <h2>Services ({pi.services?.length || 0})</h2>
          {pi.services && pi.services.length > 0 ? (
            <div className="services-list">
              {pi.services.map(service => (
                <div key={service.id} className="service-item">
                  <div className="service-header">
                    <span className="service-name">{service.name}</span>
                    <span className={`service-status ${service.status}`}>{service.status}</span>
                  </div>
                  <div><span className="service-type">{service.type}</span></div>
                </div>
              ))}
            </div>
          ) : (<p>No services detected</p>)}
        </div>
        {pi.notes && (<div className="detail-card"><h2>Notes</h2><p>{pi.notes}</p></div>)}
      </div>
    </div>
  );
}

export default PiDetail;
