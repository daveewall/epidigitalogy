import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

interface DashboardStats {
  total_events: number;
  by_severity: { [key: string]: number };
  by_source: { [key: string]: number };
  by_type: { [key: string]: number };
}

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get('/api/events/statistics/summary');
      setStats(response.data);
      setLoading(false);
    } catch (err) {
      setError('Failed to load dashboard data');
      setLoading(false);
      console.error('Error fetching stats:', err);
    }
  };

  if (loading) return <div className="loading">Loading dashboard...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="dashboard">
      <h2>Security Monitoring Dashboard</h2>
      
      {stats && (
        <>
          <div className="stats-grid">
            <div className="stat-card">
              <p className="stat-number">{stats.total_events}</p>
              <p className="stat-label">Total Events</p>
            </div>
            <div className="stat-card">
              <p className="stat-number">
                {Object.keys(stats.by_severity).length}
              </p>
              <p className="stat-label">Severity Levels</p>
            </div>
            <div className="stat-card">
              <p className="stat-number">
                {Object.keys(stats.by_source).length}
              </p>
              <p className="stat-label">Data Sources</p>
            </div>
            <div className="stat-card">
              <p className="stat-number">
                {Object.keys(stats.by_type).length}
              </p>
              <p className="stat-label">Event Types</p>
            </div>
          </div>

          <div className="dashboard-grid">
            <div className="card">
              <h3>Events by Severity</h3>
              <div className="chart-container">
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={Object.entries(stats.by_severity).map(([key, value]) => ({
                    name: key,
                    value: value
                  }))}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="value" stroke="#8884d8" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <h3>Events by Source</h3>
              <div className="chart-container">
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={Object.entries(stats.by_source).map(([key, value]) => ({
                    name: key,
                    value: value
                  }))}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="value" stroke="#82ca9d" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="card">
            <h3>Recent Events by Type</h3>
            <div className="table-container">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Event Type</th>
                    <th>Count</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(stats.by_type).map(([type, count]) => (
                    <tr key={type}>
                      <td>{type}</td>
                      <td>{count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default Dashboard;