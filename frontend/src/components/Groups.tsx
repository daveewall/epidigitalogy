import React, { useState, useEffect } from 'react';
import axios from 'axios';

interface Group {
  id: string;
  name: string;
  description?: string;
  group_type?: string;
  created_at: string;
  updated_at: string;
}

const Groups: React.FC = () => {
  const [groups, setGroups] = useState<Group[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [newGroup, setNewGroup] = useState({
    name: '',
    description: '',
    group_type: ''
  });

  useEffect(() => {
    fetchGroups();
  }, []);

  const fetchGroups = async () => {
    try {
      const response = await axios.get('/api/groups/');
      setGroups(response.data);
      setLoading(false);
    } catch (err) {
      setError('Failed to load groups');
      setLoading(false);
      console.error('Error fetching groups:', err);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await axios.post('/api/groups/', newGroup);
      setNewGroup({ name: '', description: '', group_type: '' });
      setShowForm(false);
      fetchGroups(); // Refresh the list
    } catch (err) {
      console.error('Error creating group:', err);
    }
  };

  if (loading) return <div className="loading">Loading groups...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="groups">
      <h2>Event Groups</h2>
      
      <div className="actions">
        <button 
          className="btn"
          onClick={() => setShowForm(!showForm)}
        >
          {showForm ? 'Cancel' : 'Create New Group'}
        </button>
      </div>

      {showForm && (
        <div className="form-container">
          <h3>Create New Group</h3>
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label>Name:</label>
              <input
                type="text"
                value={newGroup.name}
                onChange={(e) => setNewGroup({...newGroup, name: e.target.value})}
                required
              />
            </div>
            
            <div className="form-group">
              <label>Description:</label>
              <textarea
                value={newGroup.description}
                onChange={(e) => setNewGroup({...newGroup, description: e.target.value})}
              />
            </div>
            
            <div className="form-group">
              <label>Group Type:</label>
              <input
                type="text"
                value={newGroup.group_type}
                onChange={(e) => setNewGroup({...newGroup, group_type: e.target.value})}
                placeholder="e.g., department, location, severity"
              />
            </div>
            
            <button type="submit" className="btn">Create Group</button>
          </form>
        </div>
      )}

      <div className="table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Description</th>
              <th>Type</th>
              <th>Created</th>
              <th>Updated</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {groups.map((group) => (
              <tr key={group.id}>
                <td>{group.name}</td>
                <td>{group.description || '-'}</td>
                <td>{group.group_type || '-'}</td>
                <td>{new Date(group.created_at).toLocaleDateString()}</td>
                <td>{new Date(group.updated_at).toLocaleDateString()}</td>
                <td>
                  <button className="btn btn-sm">View Hosts</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default Groups;