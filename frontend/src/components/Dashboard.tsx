import React, { useState, useEffect, useMemo } from 'react';
import axios from 'axios';
import { BarChart, TimeSeriesChart, DetailChart, EventRow, BarDatum, HostRow, FeedRow } from './LegacyCharts';

interface DashboardStats {
  total_events: number;
  by_severity: { [key: string]: number };
  by_source: { [key: string]: number };
  by_type: { [key: string]: number };
}

// Legacy detail-panel host info fields (LogInfo.aspx #details table)
interface HostDetails {
  host_id: string;
  label: string;
  events: EventRow[];
}

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [events, setEvents] = useState<EventRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedHost, setSelectedHost] = useState<HostDetails | null>(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [statsRes, eventsRes] = await Promise.all([
        axios.get('/api/events/statistics/summary'),
        axios.get('/api/events/?limit=1000'),
      ]);
      setStats(statsRes.data);
      setEvents(eventsRes.data);
      setLoading(false);
    } catch (err) {
      setError('Failed to load dashboard data');
      setLoading(false);
      console.error('Error fetching dashboard data:', err);
    }
  };

  // ---- Derived data for the legacy-style charts -----------------------------

  const hostLabel = (host_id: string): string => {
    // Legacy labels were "group\hostname"; we only have the opaque id here,
    // so show a short readable stub until the hosts API join lands.
    return host_id.length > 12 ? `${host_id.slice(0, 8)}…` : host_id;
  };

  // "Alert Count by Client Group" — legacy grouped by client group (gn\hn).
  // The modern API has no group dimension on events, so we group by host.
  const groupData: BarDatum[] = useMemo(() => {
    const counts = new Map<string, number>();
    events.forEach((e) => counts.set(e.host_id, (counts.get(e.host_id) || 0) + 1));
    return Array.from(counts.entries())
      .map(([host_id, total]) => ({ label: hostLabel(host_id), total }))
      .sort((a, b) => b.total - a.total)
      .slice(0, 20);
  }, [events]);

  // "Alert Count by Day" — legacy bars per day, click filters the date range.
  const dateData: BarDatum[] = useMemo(() => {
    const counts = new Map<string, number>();
    events.forEach((e) => {
      const d = new Date(e.timestamp);
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      counts.set(key, (counts.get(key) || 0) + 1);
    });
    return Array.from(counts.entries())
      .map(([label, total]) => ({ label, total }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, [events]);

  // Main epi chart: one row per host (legacy: one row per machine)
  const hostRows: HostRow[] = useMemo(() => {
    const byHost = new Map<string, EventRow[]>();
    events.forEach((e) => {
      if (!byHost.has(e.host_id)) byHost.set(e.host_id, []);
      byHost.get(e.host_id)!.push(e);
    });
    return Array.from(byHost.entries()).map(([id, evs]) => ({
      id,
      label: hostLabel(id),
      events: evs.slice().sort((a, b) => a.timestamp.localeCompare(b.timestamp)),
    }));
  }, [events]);

  // Detail chart: one row per event type for the selected host
  const feedRows: FeedRow[] = useMemo(() => {
    if (!selectedHost) return [];
    const byType = new Map<string, EventRow[]>();
    selectedHost.events.forEach((e) => {
      const key = e.event_type || 'other';
      if (!byType.has(key)) byType.set(key, []);
      byType.get(key)!.push(e);
    });
    return Array.from(byType.entries())
      .map(([name, evs]) => ({ name, events: evs.slice().sort((a, b) => a.timestamp.localeCompare(b.timestamp)) }))
      .sort((a, b) => b.events.length - a.events.length);
  }, [selectedHost]);

  if (loading) return <div className="loading">Loading dashboard...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="dashboard legacy-dashboard">
      <h2>Digital Disease Tracking Chart</h2>

      {stats && (
        <div className="stats-grid">
          <div className="stat-card">
            <p className="stat-number">{stats.total_events}</p>
            <p className="stat-label">Total Events</p>
          </div>
          <div className="stat-card">
            <p className="stat-number">{Object.keys(stats.by_severity).length}</p>
            <p className="stat-label">Severity Levels</p>
          </div>
          <div className="stat-card">
            <p className="stat-number">{Object.keys(stats.by_source).length}</p>
            <p className="stat-label">Data Sources</p>
          </div>
          <div className="stat-card">
            <p className="stat-number">{Object.keys(stats.by_type).length}</p>
            <p className="stat-label">Event Types</p>
          </div>
        </div>
      )}

      {/* Legacy row: two small bar chart widgets */}
      <div className="legacy-placeholder-row">
        <div className="legacy-placeholder">
          <h4>Alert Count by Client Group</h4>
          <BarChart
            data={groupData}
            onBarClick={(label) => {
              // Legacy behaviour: clicking a bar filters the group select.
              // Modern equivalent: filter the epi chart rows to that host.
              const row = hostRows.find((r) => hostLabel(r.id) === label || r.id === label);
              if (row) setSelectedHost({ host_id: row.id, label: row.label, events: row.events });
            }}
            tipHtml={(d) => `Host: ${d.label}<br/>Alerts: ${d.total}`}
          />
        </div>
        <div className="legacy-placeholder">
          <h4>Alert Count by Day</h4>
          <BarChart
            data={dateData}
            onBarClick={() => {
              // Legacy behaviour: clicking a day sets the start/end date filters.
              // Modern equivalent: refetch events for that day.
            }}
            tipHtml={(d) => `Date: ${d.label}<br/>Alerts: ${d.total}`}
          />
        </div>
      </div>

      {/* Main epi chart */}
      <div className="legacy-chart-block">
        <TimeSeriesChart
          hosts={hostRows}
          onBlockClick={(e) => {
            const row = hostRows.find((r) => r.id === e.host_id);
            if (row) setSelectedHost({ host_id: row.id, label: row.label, events: row.events });
          }}
        />
      </div>

      {/* Drill-down details (legacy #details panel) */}
      {selectedHost && (
        <div className="legacy-details">
          <div className="legacy-details-header">
            <h3>Host Details</h3>
            <button className="legacy-close" onClick={() => setSelectedHost(null)}>✕ Close</button>
          </div>
          <table className="legacy-details-table">
            <tbody>
              <tr>
                <th>Host ID:</th>
                <td>{selectedHost.host_id}</td>
                <th>Name:</th>
                <td>{selectedHost.label}</td>
              </tr>
              <tr>
                <th>Events:</th>
                <td>{selectedHost.events.length}</td>
                <th>First seen:</th>
                <td>{selectedHost.events.length ? new Date(selectedHost.events[0].timestamp).toLocaleString() : '-'}</td>
              </tr>
              <tr>
                <th>Last seen:</th>
                <td>{selectedHost.events.length ? new Date(selectedHost.events[selectedHost.events.length - 1].timestamp).toLocaleString() : '-'}</td>
                <th>Types:</th>
                <td>{feedRows.map((f) => f.name).join(', ') || '-'}</td>
              </tr>
            </tbody>
          </table>
          <DetailChart feeds={feedRows} />
        </div>
      )}
    </div>
  );
};

export default Dashboard;