import React, { useState, useEffect, useMemo } from 'react';
import axios from 'axios';
import { BarChart, TimeSeriesChart, DetailChart, EventRow, BarDatum, HostRow, FeedRow } from './LegacyCharts';
import '../legacy-charts.css';

interface DashboardStats {
  total_events: number;
  by_severity: { [key: string]: number };
  by_source: { [key: string]: number };
  by_type: { [key: string]: number };
}

interface HostDetails {
  host_id: string;
  label: string;
  events: EventRow[];
}

// Search filters mapped to the event types the backend actually produces.
// The old Symantec/Kaseya system selector and feed checkboxes from the legacy
// LogInfo.aspx UI (ips_event/av_event/kes_event/...) are gone: the backend
// only ingests microsoft_defender and bitdefender sources.
const SYSTEM_LABELS: { [key: string]: string } = {
  microsoft_defender: 'Microsoft Defender',
  bitdefender: 'Bitdefender',
};

const SYSTEM_ORDER = ['microsoft_defender', 'bitdefender'];

interface FeedDef {
  code: string;
  label: string;
  cls?: string;
}

// Feed checkboxes per system: only feeds backed by real event types.
// firewall_event, behavioral_detection and exploit_detection can arrive from
// either source; malware_detection / malware_action / network_intrusion /
// real_time_protection are source-specific.
const SYSTEM_FEEDS: { [key: string]: FeedDef[] } = {
  microsoft_defender: [
    { code: 'firewall_event', label: 'Firewall', cls: 'F' },
    { code: 'behavioral_detection', label: 'Behavioral Detection', cls: 'I' },
    { code: 'exploit_detection', label: 'Exploit Detection', cls: 'I' },
    { code: 'malware_detection', label: 'Malware Detection', cls: 'V' },
    { code: 'malware_action', label: 'Malware Action', cls: 'v' },
    { code: 'real_time_protection', label: 'Real-Time Protection', cls: 'U' },
  ],
  bitdefender: [
    { code: 'firewall_event', label: 'Firewall', cls: 'F' },
    { code: 'behavioral_detection', label: 'Behavioral Detection', cls: 'I' },
    { code: 'exploit_detection', label: 'Exploit Detection', cls: 'I' },
    { code: 'malware_detection', label: 'Malware Detection', cls: 'V' },
    { code: 'malware_action', label: 'Malware Action', cls: 'v' },
    { code: 'network_intrusion', label: 'Network Intrusion', cls: 'I' },
  ],
};

const allFeedCodes = (): Set<string> =>
  new Set(SYSTEM_ORDER.flatMap((s) => SYSTEM_FEEDS[s].map((f) => f.code)));

const Dashboard: React.FC = () => {
  const [, setStats] = useState<DashboardStats | null>(null);
  const [events, setEvents] = useState<EventRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedHost, setSelectedHost] = useState<HostDetails | null>(null);

  // Search filter state (sources actually ingested by the backend)
  const [selectedSystem, setSelectedSystem] = useState<string>('All');
  const [selectedFeeds, setSelectedFeeds] = useState<Set<string>>(allFeedCodes());
  const [selectedGroup, setSelectedGroup] = useState<string>('');
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');
  const [searchResults, setSearchResults] = useState<EventRow[]>([]);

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
      setSearchResults(eventsRes.data); // Initialize with all events
      setLoading(false);
    } catch (err) {
      setError('Failed to load dashboard data');
      setLoading(false);
      console.error('Error fetching dashboard data:', err);
    }
  };

  // System changed handler: swap the feed checkboxes to the ones that exist
  // for the chosen source (All = union of both sources)
  const handleSystemChange = (system: string) => {
    setSelectedSystem(system);
    setSelectedFeeds(
      system === 'All'
        ? allFeedCodes()
        : new Set((SYSTEM_FEEDS[system] || []).map((f) => f.code))
    );
  };

  // Feed checkboxes shown for the current system selection
  const visibleFeeds: FeedDef[] =
    selectedSystem === 'All'
      ? SYSTEM_ORDER.flatMap((s) => SYSTEM_FEEDS[s])
      : SYSTEM_FEEDS[selectedSystem] || [];

  // Feed checkbox handler
  const handleFeedToggle = (feed: string) => {
    const newFeeds = new Set(selectedFeeds);
    if (newFeeds.has(feed)) {
      newFeeds.delete(feed);
    } else {
      newFeeds.add(feed);
    }
    setSelectedFeeds(newFeeds);
  };

  // Search handler
  const handleSearch = () => {
    let filtered = events;

    // Filter by source system
    if (selectedSystem !== 'All') {
      filtered = filtered.filter(e => e.source_system === selectedSystem);
    }

    // Filter by feeds (event_type directly)
    filtered = filtered.filter(e => selectedFeeds.has(e.event_type));

    // Filter by date range
    if (startDate) {
      filtered = filtered.filter(e => e.timestamp >= startDate);
    }
    if (endDate) {
      filtered = filtered.filter(e => e.timestamp <= endDate + 'T23:59:59');
    }

    setSearchResults(filtered);
  };

  // Derived data for charts
  const hostLabel = (host_id: string): string => {
    return host_id.length > 12 ? `${host_id.slice(0, 8)}…` : host_id;
  };

  const groupData: BarDatum[] = useMemo(() => {
    const counts = new Map<string, number>();
    searchResults.forEach((e) => counts.set(e.host_id, (counts.get(e.host_id) || 0) + 1));
    return Array.from(counts.entries())
      .map(([host_id, total]) => ({ label: hostLabel(host_id), total }))
      .sort((a, b) => b.total - a.total)
      .slice(0, 20);
  }, [searchResults]);

  const dateData: BarDatum[] = useMemo(() => {
    const counts = new Map<string, number>();
    searchResults.forEach((e) => {
      const d = new Date(e.timestamp);
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      counts.set(key, (counts.get(key) || 0) + 1);
    });
    return Array.from(counts.entries())
      .map(([label, total]) => ({ label, total }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, [searchResults]);

  const hostRows: HostRow[] = useMemo(() => {
    const byHost = new Map<string, EventRow[]>();
    searchResults.forEach((e) => {
      if (!byHost.has(e.host_id)) byHost.set(e.host_id, []);
      byHost.get(e.host_id)!.push(e);
    });
    return Array.from(byHost.entries()).map(([id, evs]) => ({
      id,
      label: hostLabel(id),
      events: evs.slice().sort((a, b) => a.timestamp.localeCompare(b.timestamp)),
    }));
  }, [searchResults]);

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
    <div className="legacy-interface">
      <nav className="navbar">
        <div className="container-fluid">
          <div className="navbar-header">
            <button className="navbar-brand" type="button" onClick={() => window.scrollTo(0, 0)}>Digital Disease Tracking Chart</button>
          </div>
        </div>
      </nav>

      <div className="container-fluid">
        <div className="row">
          <div className="col-sm-3 col-md-2 sidebar">
            <ul className="nav nav-sidebar">
              <li>
                <h3>Search</h3>
              </li>
              <li className="searchEntry">System:</li>
              <li>
                <select value={selectedSystem} onChange={(e) => handleSystemChange(e.target.value)}>
                  <option value="All">All Sources</option>
                  {SYSTEM_ORDER.map((sys) => (
                    <option key={sys} value={sys}>{SYSTEM_LABELS[sys]}</option>
                  ))}
                </select>
              </li>

              <li className="searchEntry">Feeds:</li>
              <li>
                <table width="100%">
                  <tbody>
                    {visibleFeeds.map((feed) => (
                      <tr key={feed.code}>
                        <td>
                          <label>
                            <input type="checkbox" checked={selectedFeeds.has(feed.code)} onChange={() => handleFeedToggle(feed.code)} />
                            {feed.label}
                          </label>
                        </td>
                        <td width="50" className={feed.cls || ''}></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </li>

              <li className="searchEntry">Group:</li>
              <li>
                <select value={selectedGroup} onChange={(e) => setSelectedGroup(e.target.value)}>
                  <option value="">(All Groups)</option>
                </select>
              </li>

              <li className="searchEntry">Start Date:</li>
              <li>
                <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
              </li>

              <li className="searchEntry">End Date:</li>
              <li>
                <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
              </li>

              <li className="searchEntry"></li>
              <li>
                <button onClick={handleSearch}>Search</button>
              </li>
            </ul>
          </div>
          <div className="col-sm-9 col-sm-offset-3 col-md-10 col-md-offset-2 main">
            <div className="row placeholders">
              <div className="col-xs-4 col-sm-4 placeholder">
                <h4>Alert Count by Client Group</h4>
                <BarChart
                  data={groupData}
                  onBarClick={(label) => {
                    const row = hostRows.find((r) => hostLabel(r.id) === label || r.id === label);
                    if (row) setSelectedHost({ host_id: row.id, label: row.label, events: row.events });
                  }}
                  tipHtml={(d) => `Host: ${d.label}<br/>Alerts: ${d.total}`}
                />
              </div>
              <div className="col-xs-4 col-sm-4 placeholder">
                <h4>Alert Count by Day</h4>
                <BarChart
                  data={dateData}
                  onBarClick={() => {
                    // Legacy behavior: clicking a day filters the date range
                  }}
                  tipHtml={(d) => `Date: ${d.label}<br/>Alerts: ${d.total}`}
                />
              </div>
            </div>

            <div className="row">
              <span style={{float: 'right', display: searchResults.length > 0 ? 'inline' : 'none'}}>
                {searchResults.length} results
              </span>
              <h3 className="page-header" style={{display: searchResults.length > 0 ? 'block' : 'none'}}>
                Search Results
              </h3>
              <div id="chart" className="col-xs-12 col-sm-12">
                <TimeSeriesChart
                  hosts={hostRows}
                  onBlockClick={(e) => {
                    const row = hostRows.find((r) => r.id === e.host_id);
                    if (row) setSelectedHost({ host_id: row.id, label: row.label, events: row.events });
                  }}
                />
              </div>

              {selectedHost && (
                <div id="details" style={{display: 'block'}}>
                  <table style={{width: '100%'}}>
                    <tbody>
                      <tr>
                        <th>User Name:</th>
                        <td>{selectedHost.host_id}</td>
                        <th>Name:</th>
                        <td width="100">{selectedHost.label}</td>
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
                  <div id="chartDetails">
                    <DetailChart feeds={feedRows} />
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;