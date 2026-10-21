import { useState } from 'react';
import { FiX, FiCheck, FiArrowRight } from 'react-icons/fi';

const STANDARD_COLUMNS = [
  'Enrollment No',
  'Student Name',
  'Result',
  'SGPA',
  'Total Marks'
];

export default function ColumnMapper({ currentColumns, onApply, onClose }) {
  // Initialize mapping: standard -> current
  // Default to matching if the current column already exists
  const initialMapping = {};
  STANDARD_COLUMNS.forEach(stdCol => {
    if (currentColumns.includes(stdCol)) {
      initialMapping[stdCol] = stdCol;
    } else {
      initialMapping[stdCol] = '';
    }
  });

  const [mapping, setMapping] = useState(initialMapping);

  const handleSelect = (stdCol, currentCol) => {
    setMapping(prev => ({
      ...prev,
      [stdCol]: currentCol
    }));
  };

  const handleApply = () => {
    // Only return mappings that are actually filled out and differ from the original
    const finalMapping = {};
    Object.entries(mapping).forEach(([stdCol, currentCol]) => {
      if (currentCol && currentCol !== stdCol) {
        finalMapping[currentCol] = stdCol; // Map from Current -> Standard
      }
    });
    onApply(finalMapping);
  };

  return (
    <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', backdropFilter: 'blur(4px)' }}>
      <div style={{ background: 'white', borderRadius: 'var(--radius)', width: '100%', maxWidth: '600px', padding: '32px', position: 'relative', boxShadow: 'var(--shadow-lg)', maxHeight: '90vh', overflowY: 'auto' }}>
        <button onClick={onClose} style={{ position: 'absolute', top: '16px', right: '16px', background: 'none', border: 'none', fontSize: '24px', cursor: 'pointer', color: 'var(--text-muted)' }}>
          <FiX />
        </button>
        
        <div style={{ marginBottom: '24px' }}>
          <h3 style={{ fontSize: '20px', marginBottom: '8px' }}>Custom Column Mapping</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>
            If the AI failed to identify standard DBATU columns, you can manually map your extracted columns below.
          </p>
        </div>

        <div style={{ display: 'grid', gap: '16px', marginBottom: '24px' }}>
          {STANDARD_COLUMNS.map(stdCol => (
            <div key={stdCol} style={{ display: 'grid', gridTemplateColumns: '1fr 40px 1fr', alignItems: 'center', gap: '12px' }}>
              <div style={{ fontWeight: '500', fontSize: '14px', textAlign: 'right' }}>
                {stdCol}
              </div>
              <div style={{ display: 'flex', justifyContent: 'center', color: 'var(--text-muted)' }}>
                <FiArrowRight />
              </div>
              <div>
                <select 
                  className="form-control"
                  value={mapping[stdCol] || ''}
                  onChange={(e) => handleSelect(stdCol, e.target.value)}
                  style={{ width: '100%' }}
                >
                  <option value="">-- Select Extracted Column --</option>
                  {currentColumns.map(col => (
                    <option key={col} value={col}>{col}</option>
                  ))}
                </select>
              </div>
            </div>
          ))}
        </div>

        <div style={{ background: 'var(--bg-light)', padding: '16px', borderRadius: '8px', fontSize: '13px', color: 'var(--text-muted)', marginBottom: '24px' }}>
          <strong>Note:</strong> Subject marks (like &quot;BTCOC301 ESE&quot;) are mapped dynamically and do not need to be manually mapped here. Only the core student details are required.
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={handleApply}>
            <FiCheck /> Apply Mapping
          </button>
        </div>
      </div>
    </div>
  );
}
