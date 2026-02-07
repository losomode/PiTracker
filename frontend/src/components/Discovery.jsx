import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import NetworkScanner from './NetworkScanner';
import './Discovery.css';

function Discovery() {
  const navigate = useNavigate();
  const [scanMode, setScanMode] = useState('manual'); // 'manual' or 'locations'
  const [locations, setLocations] = useState([]);
  const [selectedLocationIds, setSelectedLocationIds] = useState([]);
  const [subnet, setSubnet] = useState('192.168.1.0/24');
  const [timeout, setTimeout] = useState(60);
  const [discovering, setDiscovering] = useState(false);
  const [devices, setDevices] = useState([]);
  const [existingPis, setExistingPis] = useState([]);
  const [error, setError] = useState('');
  const [addingDevice, setAddingDevice] = useState(null);
  const [addedDevices, setAddedDevices] = useState(new Set());
  const [discoveryProgress, setDiscoveryProgress] = useState([]);
  const [currentPhase, setCurrentPhase] = useState('');
  const [phaseStartTime, setPhaseStartTime] = useState(null);
  const [elapsedTime, setElapsedTime] = useState(0);
  const [scanProgress, setScanProgress] = useState(0);
  const [devicesFound, setDevicesFound] = useState(0);
  const [showSshForm, setShowSshForm] = useState(null);
  const [sshFormData, setSshFormData] = useState({
    hostname: '',
    ssh_port: 22,
    ssh_username: 'pi',
    ssh_password: '',
    ssh_key_path: ''
  });

  // Load locations on mount
  useEffect(() => {
    const loadLocations = async () => {
      try {
        const response = await api.get('/api/locations');
        const locsWithSubnets = response.data.filter(loc => loc.subnet);
        setLocations(locsWithSubnets);
      } catch (err) {
        console.error('Failed to load locations:', err);
      }
    };
    loadLocations();
  }, []);

  // Timer for phase elapsed time
  useEffect(() => {
    let interval;
    if (discovering && phaseStartTime) {
      interval = setInterval(() => {
        setElapsedTime(Math.floor((Date.now() - phaseStartTime) / 1000));
      }, 100);
    }
    return () => clearInterval(interval);
  }, [discovering, phaseStartTime]);

  const handleDiscover = async (e) => {
    e.preventDefault();
    setError('');
    setDevices([]);
    setDiscoveryProgress([]);
    setCurrentPhase('');
    setScanProgress(0);
    setDevicesFound(0);
    setDiscovering(true);

    try {
      // Fetch existing Pis to check for duplicates
      const existingPisResponse = await api.get('/api/pis');
      setExistingPis(existingPisResponse.data);

      // Use EventSource for SSE streaming
      const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
      let eventSource;
      
      if (scanMode === 'locations') {
        // Scan by locations
        const locationIds = selectedLocationIds.length > 0 
          ? selectedLocationIds.join(',')
          : 'all';
        eventSource = new EventSource(
          `${apiUrl}/api/discover/stream/locations?location_ids=${locationIds}&timeout=${timeout}`
        );
      } else {
        // Manual subnet scan
        eventSource = new EventSource(
          `${apiUrl}/api/discover/stream?subnet=${encodeURIComponent(subnet.trim())}&timeout=${timeout}`
        );
      }

      const allDiscoveredDevices = [];

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log('Discovery event:', data);

          if (data.type === 'phase') {
            setCurrentPhase(data.message);
            setPhaseStartTime(Date.now());
            setDiscoveryProgress(prev => [...prev, { type: 'phase', message: data.message }]);
            // Update progress based on phase
            if (data.phase === 'mdns') setScanProgress(10);
            else if (data.phase === 'arp') setScanProgress(40);
            else if (data.phase === 'nmap') setScanProgress(60);
            else if (data.phase === 'deduplicating') setScanProgress(90);
          } else if (data.type === 'result') {
            const message = `${data.method.toUpperCase()}: Found ${data.count} device(s)`;
            setDiscoveryProgress(prev => [...prev, { type: 'result', message }]);
            setDevicesFound(prev => prev + data.count);
            // Update progress
            if (data.method === 'mdns') setScanProgress(35);
            else if (data.method === 'arp') setScanProgress(55);
            else if (data.method === 'nmap') setScanProgress(85);
            // Collect devices as they come in
            if (data.devices) {
              allDiscoveredDevices.push(...data.devices);
            }
          } else if (data.type === 'complete') {
            setDevices(data.devices);
            setCurrentPhase('Complete!');
            setScanProgress(100);
            setDiscoveryProgress(prev => [...prev, { type: 'complete', message: data.message }]);
            eventSource.close();
            setDiscovering(false);
            
            if (data.devices.length === 0) {
              setError('No Raspberry Pi devices found on the network.');
            }
          } else if (data.type === 'error') {
            setError(data.message);
            eventSource.close();
            setDiscovering(false);
          }
        } catch (err) {
          console.error('Error parsing SSE data:', err);
        }
      };

      eventSource.onerror = (err) => {
        console.error('EventSource error:', err);
        setError('Connection to discovery service lost.');
        eventSource.close();
        setDiscovering(false);
      };
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to start discovery.');
      setDiscovering(false);
    }
  };

  const handleShowSshForm = (device) => {
    setShowSshForm(device);
    setSshFormData({
      hostname: device.hostname || `pi-${device.ip_address.replace(/\./g, '-')}`,
      ssh_port: 22,
      ssh_username: 'pi',
      ssh_password: '',
      ssh_key_path: ''
    });
  };

  const isDeviceTracked = (device) => {
    // First try to match by MAC address (more reliable)
    if (device.mac_address) {
      const byMac = existingPis.find(pi => pi.mac_address === device.mac_address);
      if (byMac) return byMac;
    }
    // Fall back to IP address match
    return existingPis.find(pi => 
      pi.ip_address === device.ip_address || 
      (pi.additional_ips && pi.additional_ips.includes(device.ip_address))
    );
  };

  const handleAddDevice = async (device) => {
    setAddingDevice(device.ip_address);
    setError('');

    try {
      // Check if Pi with this IP already exists
      const existing = isDeviceTracked(device);
      
      if (existing) {
        setError(`Device ${device.hostname || device.ip_address} already exists in inventory.`);
        setAddingDevice(null);
        return;
      }

      // Get default location ("All")
      const locations = await api.get('/api/locations');
      const defaultLocation = locations.data.find(loc => loc.name === 'All');

      // Create new Pi
      const newPi = {
        hostname: sshFormData.hostname || device.hostname || `pi-${device.ip_address.replace(/\./g, '-')}`,
        ip_address: device.ip_address,
        additional_ips: device.additional_ips || [],
        mac_address: device.mac_address || null,
        location_id: defaultLocation?.id || 1,
        ssh_port: sshFormData.ssh_port,
        ssh_username: sshFormData.ssh_username,
        ssh_password: sshFormData.ssh_password || null,
        ssh_key_path: sshFormData.ssh_key_path || null,
        notes: `Discovered via ${device.discovery_method}`,
        online_status: 'unknown'
      };

      const response = await api.post('/api/pis', newPi);
      
      // Mark device as added and stay on page
      setAddedDevices(prev => new Set([...prev, device.ip_address]));
      setShowSshForm(null);
      setError('');
      
      // Show success message briefly
      const successMsg = `✓ ${sshFormData.hostname} added successfully!`;
      const tempError = error;
      setError(successMsg);
      setTimeout(() => {
        setError(tempError);
      }, 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to add device to inventory.');
    } finally {
      setAddingDevice(null);
    }
  };

  return (
    <div className="discovery-container">
      <h1>Network Discovery</h1>
      <p className="subtitle">Discover Raspberry Pi devices on your local network</p>
      {locations.length === 0 && (
        <div style={{padding: '1rem', backgroundColor: '#fff3cd', border: '1px solid #ffc107', borderRadius: '4px', marginBottom: '1rem', color: '#856404'}}>
          💡 <strong>Tip:</strong> Add locations with subnets in the Locations page to enable location-based scanning!
        </div>
      )}

      <form onSubmit={handleDiscover} className="discovery-form">
        <div className="form-group">
          <label>Scan Mode</label>
          <div style={{display: 'flex', gap: '1rem', marginBottom: '0.5rem'}}>
            <label style={{display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer'}}>
              <input
                type="radio"
                value="manual"
                checked={scanMode === 'manual'}
                onChange={(e) => setScanMode(e.target.value)}
                disabled={discovering}
              />
              Manual Subnet
            </label>
            <label style={{display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer'}}>
              <input
                type="radio"
                value="locations"
                checked={scanMode === 'locations'}
                onChange={(e) => setScanMode(e.target.value)}
                disabled={discovering || locations.length === 0}
              />
              Scan by Location {locations.length === 0 && '(no locations with subnets)'}
            </label>
          </div>
        </div>

        {scanMode === 'manual' && (
          <div className="form-group">
            <label htmlFor="subnet">Subnet (CIDR notation)</label>
            <input
              type="text"
              id="subnet"
              value={subnet}
              onChange={(e) => setSubnet(e.target.value)}
              placeholder="e.g., 192.168.1.0/24"
              required
              disabled={discovering}
            />
            <small>Enter the network subnet to scan (e.g., 192.168.1.0/24)</small>
          </div>
        )}

        {scanMode === 'locations' && (
          <div className="form-group">
            <label>Select Locations</label>
            <div style={{display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '0.75rem', marginTop: '0.75rem'}}>
              <div
                onClick={() => !discovering && setSelectedLocationIds([])}
                className={`location-card-selectable ${selectedLocationIds.length === 0 ? 'all-selected' : ''} ${discovering ? 'disabled' : ''}`}
              >
                <div style={{fontWeight: 'bold', marginBottom: '0.25rem', color: '#61dafb'}}>All Locations</div>
                <div style={{fontSize: '0.875rem', color: '#999'}}>{locations.length} location{locations.length !== 1 ? 's' : ''}</div>
              </div>
              {locations.map(loc => (
                <div
                  key={loc.id}
                  onClick={() => {
                    if (discovering) return;
                    if (selectedLocationIds.includes(loc.id)) {
                      setSelectedLocationIds(prev => prev.filter(id => id !== loc.id));
                    } else {
                      setSelectedLocationIds(prev => [...prev, loc.id]);
                    }
                  }}
                  className={`location-card-selectable ${selectedLocationIds.includes(loc.id) ? 'selected' : ''} ${discovering ? 'disabled' : ''}`}
                >
                  <div style={{fontWeight: 'bold', marginBottom: '0.25rem', color: '#fff'}}>{loc.name}</div>
                  <div style={{fontSize: '0.75rem', color: '#999', fontFamily: 'monospace'}}>{loc.subnet}</div>
                </div>
              ))}
            </div>
            {selectedLocationIds.length > 0 && (
              <small style={{display: 'block', marginTop: '0.5rem', color: '#666'}}>
                ✓ {selectedLocationIds.length} location{selectedLocationIds.length !== 1 ? 's' : ''} selected
              </small>
            )}
          </div>
        )}

        <div className="form-group">
          <label htmlFor="timeout">Timeout (seconds)</label>
          <input
            type="number"
            id="timeout"
            value={timeout}
            onChange={(e) => setTimeout(e.target.value)}
            min="10"
            max="300"
            required
            disabled={discovering}
          />
          <small>Maximum time to wait for discovery (10-300 seconds)</small>
        </div>

        <button type="submit" disabled={discovering} className="btn-primary">
          {discovering ? 'Discovering...' : 'Start Discovery'}
        </button>
      </form>

      {discovering && (
        <div className="discovery-status">
          <div className="scan-compact">
            <div className="scan-left">
              <NetworkScanner 
                phase={currentPhase || 'Starting discovery...'}
                progress={scanProgress}
              />
            </div>
            <div className="scan-right">
              <div className="scan-info">
                <div className="scan-stats-inline">
                  <div className="stat-inline">
                    <span className="stat-icon">🎯</span>
                    <span className="stat-text"><strong>{devicesFound}</strong> found</span>
                  </div>
                  <div className="stat-inline">
                    <span className="stat-icon">⏱️</span>
                    <span className="stat-text"><strong>{elapsedTime}s</strong> elapsed</span>
                  </div>
                </div>
              </div>
              <div className="progress-log-compact">
                {discoveryProgress.slice(-3).map((item, idx) => (
                  <div key={idx} className={`progress-item-compact ${item.type}`}>
                    {item.type === 'phase' && '🔍 '}
                    {item.type === 'result' && '✓ '}
                    {item.type === 'complete' && '🎉 '}
                    {item.message}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      {devices.length > 0 && (
        <div className="devices-results">
          <h2>Discovered Devices ({(() => {
            // Count unique devices by MAC (or IP if no MAC)
            const seen = new Set();
            devices.forEach(d => {
              const key = d.mac_address || d.ip_address;
              seen.add(key);
            });
            return seen.size;
          })()})</h2>
          <div className="devices-grid">
            {(() => {
              // Deduplicate devices by MAC address
              const deviceMap = new Map();
              devices.forEach(device => {
                const key = device.mac_address || device.ip_address;
                if (!deviceMap.has(key)) {
                  deviceMap.set(key, device);
                }
              });
              return Array.from(deviceMap.values());
            })().map((device, index) => {
              // Check if this device (by MAC) has multiple IPs in discovered devices
              const sameDeviceIPs = device.mac_address 
                ? devices.filter(d => d.mac_address === device.mac_address).map(d => d.ip_address)
                : [device.ip_address];
              const hasMultipleIPs = sameDeviceIPs.length > 1;
              const trackedPi = isDeviceTracked(device);
              const ipDifferent = trackedPi && trackedPi.ip_address !== device.ip_address;
              const justAdded = addedDevices.has(device.ip_address);
              
              return (
                <div key={index} className={`device-card ${trackedPi || justAdded ? 'already-tracked' : ''}`}>
                  <div className="device-info">
                    <div style={{display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap'}}>
                      <h3>{device.hostname || 'Unknown'}</h3>
                      {trackedPi && <span className="tracked-badge">✓ Tracked</span>}
                      {justAdded && <span className="tracked-badge">✓ Added</span>}
                      {ipDifferent && <span className="new-ip-badge">🔄 New IP</span>}
                    </div>
                    <p><strong>IP:</strong> {device.ip_address} (primary)</p>
                    {device.additional_ips && device.additional_ips.length > 0 && (
                      <p style={{fontSize: '0.9em', color: '#666'}}>
                        <strong>Additional IPs:</strong> {device.additional_ips.join(', ')}
                      </p>
                    )}
                    {hasMultipleIPs && (
                      <p style={{color: '#ffa500'}}><strong>Multiple IPs detected:</strong> {sameDeviceIPs.join(', ')}</p>
                    )}
                    {device.mac_address && (
                      <p><strong>MAC:</strong> {device.mac_address}</p>
                    )}
                    <p className="discovery-method">
                      <small>Discovered via: {device.discovery_method}</small>
                    </p>
                  </div>
                  {justAdded ? (
                    <button
                      onClick={() => {
                        // Find the Pi we just added and navigate to it
                        api.get('/api/pis').then(res => {
                          const addedPi = res.data.find(pi => pi.ip_address === device.ip_address);
                          if (addedPi) navigate(`/pis/${addedPi.id}`);
                        });
                      }}
                      className="btn-secondary"
                    >
                      View Device
                    </button>
                  ) : trackedPi ? (
                    ipDifferent ? (
                      <button
                        onClick={() => handleShowSshForm(device)}
                        className="btn-secondary"
                      >
                        Add IP to Device
                      </button>
                    ) : (
                      <button
                        onClick={() => navigate(`/pis/${trackedPi.id}`)}
                        className="btn-secondary"
                      >
                        View Device
                      </button>
                    )
                  ) : (
                    <button
                      onClick={() => handleShowSshForm(device)}
                      disabled={addingDevice === device.ip_address}
                      className="btn-secondary"
                    >
                      Add to Inventory
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {showSshForm && (
        <div className="modal-overlay" onClick={() => setShowSshForm(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <h2>Add Device: {showSshForm.hostname || showSshForm.ip_address}</h2>
            <form onSubmit={(e) => { e.preventDefault(); handleAddDevice(showSshForm); }}>
              <div className="form-group">
                <label>Device Name</label>
                <input
                  type="text"
                  value={sshFormData.hostname}
                  onChange={(e) => setSshFormData({ ...sshFormData, hostname: e.target.value })}
                  placeholder="e.g., pihole-living-room"
                  required
                />
                <small>Choose a friendly name for this device</small>
              </div>
              <div className="form-group">
                <label>SSH Port</label>
                <input
                  type="number"
                  value={sshFormData.ssh_port}
                  onChange={(e) => setSshFormData({ ...sshFormData, ssh_port: parseInt(e.target.value) })}
                  required
                />
              </div>
              <div className="form-group">
                <label>SSH Username</label>
                <input
                  type="text"
                  value={sshFormData.ssh_username}
                  onChange={(e) => setSshFormData({ ...sshFormData, ssh_username: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label>SSH Password (optional, for password auth or encrypted keys)</label>
                <input
                  type="password"
                  value={sshFormData.ssh_password}
                  onChange={(e) => setSshFormData({ ...sshFormData, ssh_password: e.target.value })}
                  placeholder="Leave empty to use default SSH key"
                />
              </div>
              <div className="form-group">
                <label>SSH Key Path (optional)</label>
                <input
                  type="text"
                  value={sshFormData.ssh_key_path}
                  onChange={(e) => setSshFormData({ ...sshFormData, ssh_key_path: e.target.value })}
                  placeholder="e.g., /Users/you/.ssh/id_rsa"
                />
                <small>Leave empty to use ~/.ssh/id_rsa</small>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn-primary" disabled={addingDevice === showSshForm.ip_address}>
                  {addingDevice === showSshForm.ip_address ? 'Adding...' : 'Add Device'}
                </button>
                <button type="button" className="btn-secondary" onClick={() => setShowSshForm(null)}>
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default Discovery;
