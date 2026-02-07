import React from 'react';
import './NetworkScanner.css';

function NetworkScanner({ phase, progress }) {
  return (
    <div className="network-scanner">
      <div className="scanner-container">
        {/* Radar circles */}
        <div className="radar-ring radar-ring-1"></div>
        <div className="radar-ring radar-ring-2"></div>
        <div className="radar-ring radar-ring-3"></div>
        
        {/* Scanning line */}
        <div className="radar-line"></div>
        
        {/* Center icon */}
        <div className="scanner-center">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="2"/>
            <path d="M16.24 7.76a6 6 0 0 1 0 8.49m-8.48-.01a6 6 0 0 1 0-8.49m11.31-2.82a10 10 0 0 1 0 14.14m-14.14 0a10 10 0 0 1 0-14.14"/>
          </svg>
        </div>
        
        {/* Scanning dots (simulated devices) */}
        <div className="scan-dot scan-dot-1"></div>
        <div className="scan-dot scan-dot-2"></div>
        <div className="scan-dot scan-dot-3"></div>
      </div>
      
      {phase && (
        <div className="scanner-status">
          <div className="scanner-phase">{phase}</div>
          {progress && (
            <div className="scanner-progress">
              <div className="progress-bar">
                <div 
                  className="progress-fill" 
                  style={{width: `${progress}%`}}
                ></div>
              </div>
              <span className="progress-text">{progress}%</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default NetworkScanner;
