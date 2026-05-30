import React, { useState } from 'react';
import { FiX, FiSend } from 'react-icons/fi';
import { sendEmailReport } from '../api';

export default function ShareModal({ filename, onClose }) {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const handleSend = async () => {
    if (!email) {
      setError('Please enter an email address.');
      return;
    }
    setLoading(true);
    setError('');
    setMessage('');
    
    try {
      await sendEmailReport({ email, filename });
      setMessage('Report sent successfully!');
      setTimeout(() => onClose(), 2000);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to send email. Check your .env configuration.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', backdropFilter: 'blur(4px)' }}>
      <div style={{ background: 'white', borderRadius: 'var(--radius)', width: '100%', maxWidth: '400px', padding: '32px', position: 'relative', boxShadow: 'var(--shadow-lg)' }}>
        <button onClick={onClose} style={{ position: 'absolute', top: '16px', right: '16px', background: 'none', border: 'none', fontSize: '24px', cursor: 'pointer', color: 'var(--text-muted)' }}>
          <FiX />
        </button>
        
        <div style={{ marginBottom: '24px' }}>
          <h3 style={{ fontSize: '20px', marginBottom: '8px' }}>Share Report</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>Send the generated report ({filename}) directly via email.</p>
        </div>

        <div style={{ marginBottom: '24px' }}>
          <label className="form-label">Recipient Email</label>
          <input 
            type="email" 
            className="form-control" 
            placeholder="hod@college.edu" 
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>

        {error && <div style={{ color: 'var(--danger)', fontSize: '13px', marginBottom: '16px' }}>{error}</div>}
        {message && <div style={{ color: 'var(--success)', fontSize: '13px', marginBottom: '16px' }}>{message}</div>}

        <button 
          className="btn btn-primary" 
          style={{ width: '100%', display: 'flex', justifyContent: 'center', gap: '8px' }}
          onClick={handleSend}
          disabled={loading || !email}
        >
          {loading ? (
            <><div className="spinner" style={{ width: '16px', height: '16px', borderWidth: '2px' }}></div> Sending...</>
          ) : (
            <><FiSend /> Send Email</>
          )}
        </button>
      </div>
    </div>
  );
}
