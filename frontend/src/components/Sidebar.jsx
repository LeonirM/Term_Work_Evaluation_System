import { Link, useLocation } from 'react-router-dom';
import { 
  FiFileText, FiLayers, FiDatabase, FiSettings, FiGrid, FiArrowLeft, FiShield
} from 'react-icons/fi';
import { useAuth } from '../context/AuthContext';

export default function Sidebar() {
  const location = useLocation();
  const { user } = useAuth();
  
  const isActive = (path) => {
    if (path === '/dashboard' && location.pathname === '/dashboard') return 'active';
    if (path !== '/dashboard' && location.pathname.includes(path)) return 'active';
    return '';
  };

  return (
    <div className="dashboard-sidebar">
      <div className="sidebar-header" style={{ borderBottom: 'none' }}>
        <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: '10px', textDecoration: 'none', color: 'var(--text-primary)', fontSize: '20px', fontWeight: '800', fontFamily: 'Outfit, sans-serif' }}>
          <div style={{ width: '36px', height: '36px', background: 'var(--primary-gradient)', color: 'white', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: '10px', fontSize: '18px', boxShadow: 'var(--shadow-sm)' }}>
            <FiLayers />
          </div>
          DataExtractor
        </Link>
      </div>
      
      <div className="sidebar-nav">
        <div style={{ fontSize: '12px', fontWeight: '700', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '8px', paddingLeft: '16px' }}>
          Tools
        </div>
        <Link to="/dashboard/pdf-to-excel" className={`nav-item ${isActive('pdf-to-excel')}`}>
          <FiFileText size={18} /> PDF to Excel
        </Link>
        <Link to="/dashboard/excel-to-excel" className={`nav-item ${isActive('excel-to-excel')}`}>
          <FiDatabase size={18} /> Excel Formatter
        </Link>
        <Link to="/dashboard/excel-to-pdf" className={`nav-item ${isActive('excel-to-pdf')}`}>
          <FiGrid size={18} /> Excel to PDF
        </Link>
        
        {user && (
          <>
            <div style={{ height: '24px' }}></div>
            
            <div style={{ fontSize: '12px', fontWeight: '700', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '8px', paddingLeft: '16px' }}>
              Account
            </div>
            
            {user.role === 'super_admin' ? (
              <Link to="/admin-dashboard" className={`nav-item`}>
                <FiShield size={18} /> Admin Dashboard
              </Link>
            ) : (
              <Link to="/user-dashboard" className={`nav-item`}>
                <FiSettings size={18} /> My Dashboard
              </Link>
            )}
          </>
        )}
        
        <div style={{ flex: 1 }}></div>
        
        <Link to="/" className="nav-item" style={{ color: 'var(--text-secondary)' }}>
          <FiArrowLeft size={18} /> Back to Home
        </Link>
      </div>
    </div>
  );
}
