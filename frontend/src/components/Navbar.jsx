import { Link, useNavigate } from 'react-router-dom';
import { FiLayers, FiUser, FiLogOut } from 'react-icons/fi';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <nav className="navbar glass-panel" style={{ border: 'none', borderBottom: '1px solid rgba(226, 232, 240, 0.8)' }}>
      <Link to="/" className="navbar-brand">
        <div className="logo-icon" style={{ background: 'var(--primary-gradient)', border: 'none' }}>
          <FiLayers />
        </div>
        <span style={{ background: 'var(--text-primary)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', display: 'inline-block' }}>
          DataExtractor
        </span>
      </Link>
      
      <div className="navbar-links">
        <Link to="/dashboard/pdf-to-excel">PDF to Excel</Link>
        <Link to="/dashboard/excel-to-excel">Excel formatter</Link>
        <Link to="/dashboard/excel-to-pdf">Excel to PDF</Link>
      </div>

      <div className="navbar-actions">
        {user ? (
          <>
            <Link to={user.role === 'super_admin' ? '/admin-dashboard' : '/user-dashboard'} className="btn btn-ghost" style={{ fontWeight: '600', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <div style={{ width: '32px', height: '32px', borderRadius: '50%', background: 'var(--primary-light)', color: 'white', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <FiUser size={16} />
              </div>
              {user?.name ? user.name.split(' ')[0] : 'User'}
            </Link>
            <button onClick={handleLogout} className="btn btn-outline" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <FiLogOut size={16} /> Logout
            </button>
          </>
        ) : (
          <>
            <Link to="/login" className="btn btn-ghost" style={{ fontWeight: '600' }}>Log In</Link>
            <Link to="/signup" className="btn btn-primary" style={{ padding: '10px 24px' }}>Sign Up Free</Link>
          </>
        )}
      </div>
    </nav>
  );
}
