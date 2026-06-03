import React, { useState } from 'react';
import { FiDownload, FiEdit2, FiSave, FiFilter, FiX, FiMap } from 'react-icons/fi';
import ColumnMapper from './ColumnMapper';

export default function DataPreview({ data, subjectNames, onGenerate, onCancel, mode }) {
  const [students, setStudents] = useState(data || []);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState({});
  const [filterText, setFilterText] = useState('');
  const [showMapper, setShowMapper] = useState(false);

  if (!students || students.length === 0) {
    return <div>No data to preview.</div>;
  }

  // Get all unique keys from all students to ensure no columns are missed
  const allKeys = Array.from(new Set(students.flatMap(s => Object.keys(s || {}))));
  // Filter out some internal or very long keys if necessary, or just show all
  const columns = allKeys.filter(k => k !== 'subjects'); 

  const handleEdit = (student, idx) => {
    setEditingId(idx);
    setEditForm({ ...student });
  };

  const handleSave = (idx) => {
    const newStudents = [...students];
    newStudents[idx] = { ...editForm };
    setStudents(newStudents);
    setEditingId(null);
  };

  const handleChange = (key, value) => {
    setEditForm(prev => ({ ...prev, [key]: value }));
  };

  const filteredStudents = students.filter(s => {
    if (!filterText) return true;
    return Object.values(s).some(val => 
      String(val).toLowerCase().includes(filterText.toLowerCase())
    );
  });

  const handleApplyMapping = (mapping) => {
    // mapping is { oldKey: newKey }
    const newStudents = students.map(student => {
      const newStudent = { ...student };
      Object.entries(mapping).forEach(([oldKey, newKey]) => {
        if (newStudent[oldKey] !== undefined) {
          newStudent[newKey] = newStudent[oldKey];
          delete newStudent[oldKey];
        }
      });
      return newStudent;
    });
    setStudents(newStudents);
    setShowMapper(false);
  };

  return (
    <div style={{ background: 'var(--bg-card)', padding: '24px', borderRadius: 'var(--radius)', border: '1px solid var(--border)', marginTop: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h2 style={{ fontSize: '20px' }}>Data Preview</h2>
          <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>
            {students.length} records extracted. Review or edit before generating the final file.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button className="btn btn-outline" onClick={() => setShowMapper(true)}>
            <FiMap /> Map Columns
          </button>
          <button className="btn btn-ghost" onClick={onCancel}>
            <FiX /> Cancel
          </button>
          <button className="btn btn-primary" onClick={() => onGenerate(students)}>
            <FiDownload /> Generate {mode === 'excel-to-pdf' ? 'PDF' : 'Excel'}
          </button>
        </div>
      </div>

      <div style={{ marginBottom: '16px', display: 'flex', gap: '12px', alignItems: 'center' }}>
        <FiFilter style={{ color: 'var(--text-muted)' }} />
        <input 
          type="text" 
          placeholder="Filter records..." 
          className="form-control" 
          style={{ maxWidth: '300px' }}
          value={filterText}
          onChange={(e) => setFilterText(e.target.value)}
        />
      </div>

      <div style={{ overflowX: 'auto', border: '1px solid var(--border)', borderRadius: '8px' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '14px' }}>
          <thead style={{ background: 'var(--bg-light)', borderBottom: '1px solid var(--border)' }}>
            <tr>
              <th style={{ padding: '12px', borderRight: '1px solid var(--border)', width: '60px' }}>Action</th>
              {columns.map(col => (
                <th key={col} style={{ padding: '12px', borderRight: '1px solid var(--border)', whiteSpace: 'nowrap' }}>
                  {col.toUpperCase()}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filteredStudents.map((student, idx) => (
              <tr key={idx} style={{ borderBottom: '1px solid var(--border)', background: idx % 2 === 0 ? 'white' : 'var(--bg-light)' }}>
                <td style={{ padding: '12px', borderRight: '1px solid var(--border)' }}>
                  {editingId === idx ? (
                    <button onClick={() => handleSave(idx)} style={{ background: 'none', border: 'none', color: 'var(--success)', cursor: 'pointer' }}><FiSave /></button>
                  ) : (
                    <button onClick={() => handleEdit(student, idx)} style={{ background: 'none', border: 'none', color: 'var(--primary)', cursor: 'pointer' }}><FiEdit2 /></button>
                  )}
                </td>
                
                {columns.map(col => (
                  <td key={col} style={{ padding: '12px', borderRight: '1px solid var(--border)', whiteSpace: 'nowrap' }}>
                    {editingId === idx ? (
                      <input 
                        type="text" 
                        value={editForm[col] || ''} 
                        onChange={(e) => handleChange(col, e.target.value)}
                        style={{ width: '100%', padding: '4px', border: '1px solid var(--border)', borderRadius: '4px' }}
                      />
                    ) : (
                      String(student[col] || '')
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {filteredStudents.length === 0 && (
          <div style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>
            No records match your filter.
          </div>
        )}
      </div>

      {showMapper && (
        <ColumnMapper 
          currentColumns={columns}
          onApply={handleApplyMapping}
          onClose={() => setShowMapper(false)}
        />
      )}
    </div>
  );
}
