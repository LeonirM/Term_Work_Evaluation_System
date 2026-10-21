import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import API from '../api';
import { FiUsers, FiFileText, FiActivity, FiTrash2, FiClock, FiSettings } from 'react-icons/fi';
import Sidebar from '../components/Sidebar';

export default function AdminDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [usersList, setUsersList] = useState([]);
  const [historyList, setHistoryList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsRes, usersRes, historyRes] = await Promise.all([
        API.get('/admin/stats'),
        API.get('/admin/users'),
        API.get('/admin/history')
      ]);
      setStats(statsRes.data);
      setUsersList(usersRes.data.users);
      setHistoryList(historyRes.data.history);
    } catch (error) {
      console.error('Failed to fetch admin data', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteUser = async (userId) => {
    if (!window.confirm("Are you sure you want to delete this user and all their history? This action cannot be undone.")) return;
    try {
      await API.delete(`/admin/users/${userId}`);
      setUsersList(usersList.filter(u => u._id !== userId));
      setStats({ ...stats, total_users: stats.total_users - 1 });
    } catch (error) {
      console.error('Failed to delete user', error);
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
        <div style={{ marginBottom: '40px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <h2 style={{ fontSize: '32px', marginBottom: '8px' }}>Super Admin Dashboard</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '16px' }}>Manage users, view system analytics, and monitor activity.</p>
          </div>
          <div style={{ padding: '8px 16px', background: 'var(--primary-light)', color: 'white', borderRadius: '20px', fontSize: '14px', fontWeight: 'bold' }}>
            Role: {user?.role ? user.role.toUpperCase() : 'SUPER_ADMIN'}
          </div>
        </div>

        {/* Tab Navigation */}
        <div style={{ display: 'flex', gap: '24px', borderBottom: '2px solid var(--border)', marginBottom: '32px' }}>
          <button 
            onClick={() => setActiveTab('overview')} 
            style={{ padding: '12px 16px', background: 'none', border: 'none', fontSize: '15px', fontWeight: '600', color: activeTab === 'overview' ? 'var(--primary)' : 'var(--text-secondary)', borderBottom: activeTab === 'overview' ? '3px solid var(--primary)' : '3px solid transparent', cursor: 'pointer', marginBottom: '-2px' }}
          >
            Overview
          </button>
          <button 
            onClick={() => setActiveTab('users')} 
            style={{ padding: '12px 16px', background: 'none', border: 'none', fontSize: '15px', fontWeight: '600', color: activeTab === 'users' ? 'var(--primary)' : 'var(--text-secondary)', borderBottom: activeTab === 'users' ? '3px solid var(--primary)' : '3px solid transparent', cursor: 'pointer', marginBottom: '-2px' }}
          >
            User Management
          </button>
          <button 
            onClick={() => setActiveTab('logs')} 
            style={{ padding: '12px 16px', background: 'none', border: 'none', fontSize: '15px', fontWeight: '600', color: activeTab === 'logs' ? 'var(--primary)' : 'var(--text-secondary)', borderBottom: activeTab === 'logs' ? '3px solid var(--primary)' : '3px solid transparent', cursor: 'pointer', marginBottom: '-2px' }}
          >
            Conversion Logs
          </button>
          <button 
            onClick={() => setActiveTab('settings')} 
            style={{ padding: '12px 16px', background: 'none', border: 'none', fontSize: '15px', fontWeight: '600', color: activeTab === 'settings' ? 'var(--primary)' : 'var(--text-secondary)', borderBottom: activeTab === 'settings' ? '3px solid var(--primary)' : '3px solid transparent', cursor: 'pointer', marginBottom: '-2px' }}
          >
            System Settings
          </button>
        </div>

        {activeTab === 'overview' && (
          <>
            {/* Stats Overview */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '24px', marginBottom: '48px' }}>
              <div className="stat-card glass-panel" style={{ background: 'white' }}>
                <div style={{ background: 'var(--primary-gradient)', color: 'white', padding: '20px', borderRadius: '16px', boxShadow: 'var(--shadow-primary)' }}>
                  <FiUsers size={28} />
                </div>
                <div>
                  <div style={{ fontSize: '14px', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: '600', marginBottom: '4px' }}>Total Users</div>
                  <div style={{ fontSize: '36px', fontWeight: '800', color: 'var(--text-primary)', lineHeight: '1' }}>{stats?.total_users}</div>
                </div>
              </div>
              
              <div className="stat-card glass-panel" style={{ background: 'white' }}>
                <div style={{ background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)', color: 'white', padding: '20px', borderRadius: '16px', boxShadow: '0 10px 25px -5px rgba(16, 185, 129, 0.4)' }}>
                  <FiActivity size={28} />
                </div>
                <div>
                  <div style={{ fontSize: '14px', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: '600', marginBottom: '4px' }}>Total Conversions</div>
                  <div style={{ fontSize: '36px', fontWeight: '800', color: 'var(--text-primary)', lineHeight: '1' }}>{stats?.total_conversions}</div>
                </div>
              </div>

              <div className="stat-card glass-panel" style={{ background: 'white' }}>
                <div style={{ background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)', color: 'white', padding: '20px', borderRadius: '16px', boxShadow: '0 10px 25px -5px rgba(245, 158, 11, 0.4)' }}>
                  <FiFileText size={28} />
                </div>
                <div>
                  <div style={{ fontSize: '14px', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: '600', marginBottom: '4px' }}>PDF Extractions</div>
                  <div style={{ fontSize: '36px', fontWeight: '800', color: 'var(--text-primary)', lineHeight: '1' }}>{stats?.pdf_count}</div>
                </div>
              </div>
            </div>
            
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '24px' }}>
              <div className="glass-panel" style={{ padding: '32px', borderRadius: 'var(--radius-lg)', background: 'white' }}>
                <h3 style={{ marginBottom: '16px', fontSize: '18px' }}>Excel Formatter Usage</h3>
                <p style={{ fontSize: '48px', fontWeight: '800', color: 'var(--primary)' }}>{stats?.excel_count}</p>
                <p style={{ color: 'var(--text-secondary)' }}>Total spreadsheets formatted</p>
              </div>
              <div className="glass-panel" style={{ padding: '32px', borderRadius: 'var(--radius-lg)', background: 'white' }}>
                <h3 style={{ marginBottom: '16px', fontSize: '18px' }}>Excel to PDF Usage</h3>
                <p style={{ fontSize: '48px', fontWeight: '800', color: 'var(--accent)' }}>{stats?.excel_to_pdf_count}</p>
                <p style={{ color: 'var(--text-secondary)' }}>Total documents generated</p>
              </div>
            </div>
          </>
        )}

        {activeTab === 'users' && (
          <div className="table-container">
            <div style={{ padding: '24px 32px', borderBottom: '1px solid var(--border-light)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'white' }}>
              <h3 style={{ margin: 0, fontSize: '20px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FiUsers style={{ color: 'var(--primary)' }} /> Registered Users
              </h3>
            </div>
            <div style={{ overflowX: 'auto', background: 'white' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th style={{ textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {usersList.length > 0 ? usersList.map((u) => (
                    <tr key={u._id}>
                      <td>
                        <span style={{ fontWeight: '600' }}>{u.name}</span>
                      </td>
                      <td>{u.email}</td>
                      <td>
                        <span className={`badge ${u.role === 'super_admin' ? 'badge-primary' : 'badge-success'}`}>
                          {u.role}
                        </span>
                      </td>
                      <td style={{ textAlign: 'right' }}>
                        {u.role !== 'super_admin' && (
                          <button onClick={() => handleDeleteUser(u._id)} className="btn btn-ghost" style={{ padding: '8px 12px', color: 'var(--danger)' }} title="Delete User">
                            <FiTrash2 size={18} /> Delete
                          </button>
                        )}
                      </td>
                    </tr>
                  )) : (
                    <tr>
                      <td colSpan="4" style={{ padding: '40px', textAlign: 'center' }}>No users found.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'logs' && (
          <div className="table-container">
            <div style={{ padding: '24px 32px', borderBottom: '1px solid var(--border-light)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'white' }}>
              <h3 style={{ margin: 0, fontSize: '20px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FiClock style={{ color: 'var(--primary)' }} /> System Conversion Logs
              </h3>
            </div>
            <div style={{ overflowX: 'auto', background: 'white' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
                <thead>
                  <tr>
                    <th>User</th>
                    <th>File Name</th>
                    <th>Conversion Type</th>
                    <th>Date & Time</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {historyList.length > 0 ? historyList.map((item) => (
                    <tr key={item._id}>
                      <td>
                        <span style={{ fontWeight: '600', color: 'var(--primary)' }}>{item.user_name}</span>
                      </td>
                      <td>{item.file_name}</td>
                      <td>
                        <span className="badge badge-primary">
                          {item.conversion_type}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: 'flex', flexDirection: 'column' }}>
                          <span>{new Date(item.created_at).toLocaleDateString()}</span>
                          <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>{new Date(item.created_at).toLocaleTimeString()}</span>
                        </div>
                      </td>
                      <td>
                        <span className={`badge ${item.status === 'Success' ? 'badge-success' : 'badge-danger'}`}>
                          {item.status}
                        </span>
                      </td>
                    </tr>
                  )) : (
                    <tr>
                      <td colSpan="5" style={{ padding: '60px', textAlign: 'center' }}>No system logs found.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'settings' && (
          <div className="glass-panel" style={{ padding: '60px', textAlign: 'center', borderRadius: 'var(--radius-lg)', background: 'white' }}>
            <FiSettings size={64} style={{ color: 'var(--text-muted)', marginBottom: '24px' }} />
            <h2 style={{ fontSize: '24px', marginBottom: '12px' }}>System Settings</h2>
            <p style={{ color: 'var(--text-secondary)', maxWidth: '500px', margin: '0 auto' }}>
              System settings and file management configurations are currently handled via backend environment variables. UI configuration options will be available in a future update.
            </p>
          </div>
        )}

      </div>
    </div>
  );
}
