import React, { useState, useEffect } from 'react';
import axios from 'axios';

interface Host {
  id: string;
  bitdefender_computer_id?: string;
  defender_hostname?: string;
  fqdn?: string;
  ip_address?: string;
  first_seen: string;
  last_seen: string;
  agent_status?: string;
}

const Hosts: React.FC = () => {
  const [hosts, setHosts] = useState<Host[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');

  const fetchHosts = async () => {
    try {
      const params = new URLSearchParams();
      if (searchTerm) params.append('search', searchTerm);
      
      const response = await axios.get(`/api/hosts/?${params.toString()}`);
      setHosts(response.data);
      setLoading(false);
    } catch (err) {
      setError('Failed to load hosts');
      setLoading(false);
      console.error('Error fetching hosts:', err);
    }
  };

  useEffect(() => {
    fetchHosts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchTerm]);

  if (loading) return <div className="loading">Loading hosts...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="hosts">
      <h2>Managed Hosts</h2>
      
      <div className="search-container">
        <input
          type="text"
          placeholder="Search hosts by hostname, computer ID, or FQDN..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="search-input"
        />
      </div>

      <div className="table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>Hostname</th>
              <th>Bitdefender ID</th>
              <th>FQDN</th>
              <th>IP Address</th>
              <th>First Seen</th>
              <th>Last Seen</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {hosts.map((host) => (
              <tr key={host.id}>
                <td>{host.defender_hostname || '-'}</td>
                <td>{host.bitdefender_computer_id || '-'}</td>
                <td>{host.fqdn || '-'}</td>
                <td>{host.ip_address || '-'}</td>
                <td>{new Date(host.first_seen).toLocaleDateString()}</td>
                <td>{new Date(host.last_seen).toLocaleDateString()}</td>
                <td>
                  <span className={`status status-${host.agent_status || 'active'}`}>
                    {host.agent_status || 'active'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default Hosts;