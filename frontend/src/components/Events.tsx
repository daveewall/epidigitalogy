import React, { useState, useEffect } from 'react';
import axios from 'axios';

interface Event {
  id: string;
  host_id: string;
  timestamp: string;
  source_system: string;
  event_type: string;
  severity?: string;
  threat_name?: string;
  file_path?: string;
  created_at: string;
}

const Events: React.FC = () => {
  const [events, setEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState({
    source_system: '',
    severity: '',
    event_type: ''
  });

  useEffect(() => {
    fetchEvents();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  const fetchEvents = async () => {
    try {
      const params = new URLSearchParams();
      Object.entries(filters).forEach(([key, value]) => {
        if (value) params.append(key, value);
      });
      
      const response = await axios.get(`/api/events/?${params.toString()}`);
      setEvents(response.data);
      setLoading(false);
    } catch (err) {
      setError('Failed to load events');
      setLoading(false);
      console.error('Error fetching events:', err);
    }
  };

  if (loading) return <div className="loading">Loading events...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="events">
      <h2>Security Events</h2>
      
      <div className="filters">
        <h3>Filters</h3>
        <div className="form-group">
          <label>Source System:</label>
          <select 
            value={filters.source_system}
            onChange={(e) => setFilters({...filters, source_system: e.target.value})}
          >
            <option value="">All Sources</option>
            <option value="microsoft_defender">Microsoft Defender</option>
            <option value="bitdefender">Bitdefender</option>
          </select>
        </div>
        
        <div className="form-group">
          <label>Severity:</label>
          <select 
            value={filters.severity}
            onChange={(e) => setFilters({...filters, severity: e.target.value})}
          >
            <option value="">All Severities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
        </div>
        
        <div className="form-group">
          <label>Event Type:</label>
          <input
            type="text"
            value={filters.event_type}
            onChange={(e) => setFilters({...filters, event_type: e.target.value})}
            placeholder="Filter by event type"
          />
        </div>
      </div>

      <div className="table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Source</th>
              <th>Type</th>
              <th>Severity</th>
              <th>Threat Name</th>
              <th>File Path</th>
            </tr>
          </thead>
          <tbody>
            {events.map((event) => (
              <tr key={event.id}>
                <td>{new Date(event.timestamp).toLocaleString()}</td>
                <td>{event.source_system}</td>
                <td>{event.event_type}</td>
                <td>
                  <span className={`severity severity-${event.severity || 'medium'}`}>
                    {event.severity || 'medium'}
                  </span>
                </td>
                <td>{event.threat_name || '-'}</td>
                <td>{event.file_path || '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default Events;