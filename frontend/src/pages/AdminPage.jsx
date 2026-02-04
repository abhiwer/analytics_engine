import { useState } from 'react';
import { historicApi, liveApi } from '../api';
import './AdminPage.css';

function AdminPage() {
  const defaultSymbol = 'AAPL';
  const [loading, setLoading] = useState({ historic: false, live: false });
  const [status, setStatus] = useState({ historic: null, live: null });
  const [lastUpdate, setLastUpdate] = useState(null);
  const [checkingUpdate, setCheckingUpdate] = useState(false);

  const handleUpdateHistoric = async () => {
    setLoading((prev) => ({ ...prev, historic: true }));
    setStatus((prev) => ({ ...prev, historic: null }));
    try {
      const result = await historicApi.updateDb(defaultSymbol);
      setStatus((prev) => ({
        ...prev,
        historic: { type: 'success', message: 'Historic database updated successfully!' },
      }));
    } catch (error) {
      setStatus((prev) => ({
        ...prev,
        historic: { type: 'error', message: error.message || 'Failed to update historic database' },
      }));
    } finally {
      setLoading((prev) => ({ ...prev, historic: false }));
    }
  };

  const handleUpdateLive = async () => {
    setLoading((prev) => ({ ...prev, live: true }));
    setStatus((prev) => ({ ...prev, live: null }));
    try {
      const result = await liveApi.updateDb(defaultSymbol);
      setStatus((prev) => ({
        ...prev,
        live: { type: 'success', message: 'Live database updated successfully!' },
      }));
    } catch (error) {
      setStatus((prev) => ({
        ...prev,
        live: { type: 'error', message: error.message || 'Failed to update live database' },
      }));
    } finally {
      setLoading((prev) => ({ ...prev, live: false }));
    }
  };

  const handleCheckUpdate = async () => {
    setCheckingUpdate(true);
    try {
      const result = await historicApi.checkUpdate(defaultSymbol);
      setLastUpdate(result.last_update);
    } catch (error) {
      setLastUpdate('Error checking last update');
    } finally {
      setCheckingUpdate(false);
    }
  };

  return (
    <div className="page admin-page">
      <div className="page-header">
        <h2>Admin Panel</h2>
        <p>Manage database updates and system settings</p>
      </div>

      <div className="admin-sections">
        {/* Check Last Update */}
        <div className="admin-section">
          <h3>📅 Check Last Update</h3>
          <p>Check when the database was last updated</p>
          <button 
            onClick={handleCheckUpdate} 
            disabled={checkingUpdate}
            className="admin-btn check-btn"
          >
            {checkingUpdate ? '⏳ Checking...' : '🔍 Check Last Update'}
          </button>
          {lastUpdate && (
            <div className="last-update-info">
              <strong>Last Update:</strong> {lastUpdate || 'Never'}
            </div>
          )}
        </div>

        {/* Update Historic Database */}
        <div className="admin-section">
          <h3>📊 Historic Database</h3>
          <p>Update historic stock data for all currencies from Yahoo Finance</p>
          <button 
            onClick={handleUpdateHistoric} 
            disabled={loading.historic}
            className="admin-btn update-btn"
          >
            {loading.historic ? '⏳ Updating...' : '🔄 Update Historic DB'}
          </button>
          {status.historic && (
            <div className={`status-message ${status.historic.type}`}>
              {status.historic.message}
            </div>
          )}
        </div>

        {/* Update Live Database */}
        <div className="admin-section">
          <h3>⚡ Live Database</h3>
          <p>Update live stock data for all currencies from Yahoo Finance</p>
          <button 
            onClick={handleUpdateLive} 
            disabled={loading.live}
            className="admin-btn update-btn"
          >
            {loading.live ? '⏳ Updating...' : '🔄 Update Live DB'}
          </button>
          {status.live && (
            <div className={`status-message ${status.live.type}`}>
              {status.live.message}
            </div>
          )}
        </div>

        {/* Database Info */}
        <div className="admin-section info-section">
          <h3>ℹ️ Database Info</h3>
          <ul>
            <li><strong>Database:</strong> PostgreSQL</li>
            <li><strong>Data Source:</strong> Yahoo Finance (yfinance)</li>
            <li><strong>Historic Period:</strong> Max available</li>
            <li><strong>Live Interval:</strong> 1 minute</li>
          </ul>
        </div>
      </div>
    </div>
  );
}

export default AdminPage;
