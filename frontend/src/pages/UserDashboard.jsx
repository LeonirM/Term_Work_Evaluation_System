import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import API from '../api';
import { FiTrash2, FiClock, FiFileText, FiActivity } from 'react-icons/fi';
import Sidebar from '../components/Sidebar';

export default function UserDashboard() {
  const { user } = useAuth();
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState({ total_conversions: 0, recent_conversions: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [historyRes, statsRes] = await Promise.all([
          API.get('/dashboard/history'),
          API.get('/dashboard/stats')
        ]);
        setHistory(historyRes.data.history);
        setStats(statsRes.data);
      } catch (error) {
        console.error('Failed to fetch dashboard data', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const handleDelete = async (id) => {
    try {
      await API.delete(`/dashboard/history/${id}`);
      setHistory(history.filter(item => item._id !== id));
      setStats({ ...stats, total_conversions: stats.total_conversions - 1 });
    } catch (error) {
      console.error('Failed to delete history', error);
    }
  };

  if (loading) {
    return (
      <div className="dashboard-layout">
        <Sidebar />
        <div className="dashboard-main" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div className="spinner" style={{ width: '40px', height: '40px', borderColor: 'var(--primary)', borderTopColor: 'transparent' }}></div>
        </div>
      </div>
    );
  }

  return (
    <div className="dashboard-layout">
      <Sidebar />
      <div className="dashboard-main">
        <div style={{ marginBottom: '40px' }}>
          <h2 style={{ fontSize: '32px', marginBottom: '8px' }}>Welcome back, <span className="text-gradient">{user?.name ? user.name.split(' ')[0] : 'User'}</span></h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '16px' }}>Here is a summary of your workspace and recent activity.</p>
        </div>
        
        {/* Stats Cards */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '24px', marginBottom: '48px' }}>
          <div className="stat-card glass-panel" style={{ background: 'white' }}>
            <div style={{ background: 'var(--primary-gradient)', color: 'white', padding: '20px', borderRadius: '16px', boxShadow: 'var(--shadow-primary)' }}>
              <FiFileText size={28} />
            </div>
            <div>
              <div style={{ fontSize: '14px', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: '600', marginBottom: '4px' }}>Total Conversions</div>
              <div style={{ fontSize: '36px', fontWeight: '800', color: 'var(--text-primary)', lineHeight: '1' }}>{stats.total_conversions}</div>
            </div>
          </div>
          
          <div className="stat-card glass-panel" style={{ background: 'white' }}>
            <div style={{ background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)', color: 'white', padding: '20px', borderRadius: '16px', boxShadow: '0 10px 25px -5px rgba(16, 185, 129, 0.4)' }}>
              <FiActivity size={28} />
            </div>
            <div>
              <div style={{ fontSize: '14px', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: '600', marginBottom: '4px' }}>Recent Activity</div>
              <div style={{ fontSize: '36px', fontWeight: '800', color: 'var(--text-primary)', lineHeight: '1' }}>{stats.recent_conversions.length} <span style={{ fontSize: '14px', color: 'var(--success)', fontWeight: '600' }}>This week</span></div>
            </div>
          </div>
        </div>

        {/* History Table */}
        <div className="table-container">
          <div style={{ padding: '24px 32px', borderBottom: '1px solid var(--border-light)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'white' }}>
            <h3 style={{ margin: 0, fontSize: '20px', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <FiClock style={{ color: 'var(--primary)' }} /> Conversion History
            </h3>
          </div>
          <div style={{ overflowX: 'auto', background: 'white' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              <thead>
                <tr>
                  <th>File Name</th>
                  <th>Conversion Type</th>
                  <th>Date & Time</th>
                  <th>Status</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {history.length > 0 ? history.map((item) => (
                  <tr key={item._id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <FiFileText style={{ color: 'var(--text-muted)' }} size={20} />
                        <span style={{ fontWeight: '600' }}>{item.file_name}</span>
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-primary">
                        {item.conversion_type}
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', flexDirection: 'column' }}>
                        <span>{new Date(item.created_at).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })}</span>
                        <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>{new Date(item.created_at).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}</span>
                      </div>
                    </td>
                    <td>
                      <span className={`badge ${item.status === 'Success' ? 'badge-success' : 'badge-danger'}`}>
                        {item.status}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <button onClick={() => handleDelete(item._id)} className="btn btn-ghost" style={{ padding: '8px 12px', color: 'var(--danger)' }} title="Delete Record">
                        <FiTrash2 size={18} /> Delete
                      </button>
                    </td>
                  </tr>
                )) : (
                  <tr>
                    <td colSpan="5" style={{ padding: '60px', textAlign: 'center' }}>
                      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
                        <div style={{ width: '64px', height: '64px', background: 'var(--bg-main)', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
                          <FiFileText size={32} />
                        </div>
                        <div>
                          <p style={{ fontWeight: '600', fontSize: '16px', color: 'var(--text-primary)' }}>No conversions yet</p>
                          <p style={{ color: 'var(--text-secondary)' }}>Your history will appear here once you process files.</p>
                        </div>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
