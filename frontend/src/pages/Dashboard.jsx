import { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { uploadExcelToPdf, previewData, generateReport } from '../api';
import Sidebar from '../components/Sidebar';
import DataPreview from '../components/DataPreview';
import ShareModal from '../components/ShareModal';
import { FiUploadCloud, FiFileText, FiSettings, FiArrowRight, FiFile, FiCheck, FiX } from 'react-icons/fi';

export default function Dashboard() {
  const location = useLocation();
  const [files, setFiles] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState({ text: '', type: '' });
  const [previewState, setPreviewState] = useState(null);
  const [shareFilename, setShareFilename] = useState(null);
  
  // Form State
  const [resultType, setResultType] = useState('regular');
  const [year, setYear] = useState('second');
  const [semester, setSemester] = useState('III');
  const [department, setDepartment] = useState('COMPUTER SCIENCE & ENGINEERING');
  const [academicYear, setAcademicYear] = useState('2025-26');
  
  // Calculate mode directly from URL
  let conversionMode = 'pdf';
  if (location.pathname.includes('excel-to-excel')) conversionMode = 'excel';
  if (location.pathname.includes('excel-to-pdf')) conversionMode = 'excel-to-pdf';
  
  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndSetFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      validateAndSetFiles(Array.from(e.target.files));
    }
  };

  const validateAndSetFiles = (newFiles) => {
    const invalidPdf = conversionMode === 'pdf' && newFiles.some(f => !f.name.toLowerCase().endsWith('.pdf'));
    const invalidExcel = (conversionMode === 'excel' || conversionMode === 'excel-to-pdf') && newFiles.some(f => !(f.name.toLowerCase().endsWith('.xlsx') || f.name.toLowerCase().endsWith('.xls')));

    if (invalidPdf) {
      setMessage({ text: 'Please upload only valid PDF files for this tool.', type: 'error' });
      return;
    }
    if (invalidExcel) {
      setMessage({ text: 'Please upload only valid Excel files for this tool.', type: 'error' });
      return;
    }
    setFiles(newFiles);
    setMessage({ text: '', type: '' });
  };

  const removeFile = (indexToRemove) => {
    setFiles(files.filter((_, idx) => idx !== indexToRemove));
  };

  const handleUpload = async () => {
    if (files.length === 0) return;

    setLoading(true);
    setMessage({ text: '', type: '' });
    
    const formData = new FormData();
    files.forEach(f => formData.append('file', f));
    formData.append('resultType', resultType);
    formData.append('year', year);
    formData.append('semester', semester);
    formData.append('department', department);
    formData.append('academicYear', academicYear);

    try {
      if (conversionMode === 'excel-to-pdf') {
        const response = await uploadExcelToPdf(formData);
        const generatedFileName = files[0].name.replace(/\.[^/.]+$/, '_converted.pdf');
        downloadBlob(response.data, generatedFileName, 'application/pdf');
        setMessage({ text: 'PDF Generated successfully!', type: 'success' });
        setFiles([]);
        setShareFilename(generatedFileName);
      } else {
        const response = await previewData(formData);
        setPreviewState(response.data);
        setMessage({ text: 'Data extracted successfully. Please review below.', type: 'success' });
      }
    } catch (err) {
      handleError(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async (editedStudents) => {
    setLoading(true);
    try {
      const fallbackExt = `_${year}_year_extracted.xlsx`;
      const generatedFileName = files[0].name.replace(/\.[^/.]+$/, fallbackExt);
      
      const payload = {
        students_data: editedStudents,
        subject_names: previewState.subject_names,
        resultType, year, semester, department, academicYear,
        is_fy_excel: conversionMode === 'excel',
        output_filename: generatedFileName
      };
      
      const response = await generateReport(payload);
      downloadBlob(response.data, generatedFileName, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
      
      setMessage({ text: 'Final Excel generated successfully!', type: 'success' });
      setPreviewState(null);
      setFiles([]);
      setShareFilename(generatedFileName);
    } catch (err) {
      handleError(err);
    } finally {
      setLoading(false);
    }
  };

  const downloadBlob = (data, filename, type) => {
      const blob = new Blob([data], { type });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
  };

  const handleError = async (err) => {
      const isBlobError = err.response?.data instanceof Blob;
      let errMsg = 'Failed to process file.';
      if (isBlobError) {
        const text = await err.response.data.text();
        try {
            const json = JSON.parse(text);
            errMsg = json.error || errMsg;
        } catch (_e) {
            // Keep default errMsg if text is not JSON
        }
      } else {
        errMsg = err.response?.data?.error || err.message || errMsg;
      }
      setMessage({ text: errMsg, type: 'error' });
  };

  return (
    <div className="dashboard-layout">
      <Sidebar />
      <div className="dashboard-main" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: files.length === 0 ? 'center' : 'flex-start', minHeight: 'calc(100vh - 96px)' }}>
        
        {files.length === 0 ? (
          /* STATE 1: INITIAL UPLOAD (MASSIVE DROPZONE) */
          <div style={{ width: '100%', maxWidth: '800px', textAlign: 'center' }}>
            <h1 style={{ fontSize: '40px', marginBottom: '16px' }}>
              {conversionMode === 'pdf' ? 'PDF to Excel' : conversionMode === 'excel' ? 'Excel Formatter' : 'Excel to PDF'}
            </h1>
            <p style={{ fontSize: '18px', color: 'var(--text-secondary)', marginBottom: '40px' }}>
              {conversionMode === 'pdf' ? 'Convert DBATU result PDFs to structured Excel data.' : 
               conversionMode === 'excel' ? 'Clean, format, and organize raw extracted Excel data.' : 
               'Convert formatted Excel spreadsheets into un-editable PDFs.'}
            </p>
            
            <div 
              className={`massive-dropzone ${dragActive ? 'drag-active' : ''}`}
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              style={{ background: 'white' }}
            >
              <input id="file-upload" type="file" multiple accept={conversionMode === 'pdf' ? ".pdf" : ".xlsx,.xls"} onChange={handleFileChange} style={{ display: 'none' }} />
              
              <FiUploadCloud className="upload-icon" />
              <h3 className="upload-title">Drop your files here</h3>
              <p className="upload-text">or click to choose files</p>
              
              <label htmlFor="file-upload" className="btn btn-primary btn-lg" style={{ padding: '16px 48px', fontSize: '18px', borderRadius: '30px' }}>
                Select Files
              </label>
            </div>

            {message.text && (
              <div style={{ marginTop: '24px', padding: '16px', borderRadius: '12px', background: 'var(--danger-light)', color: '#991b1b' }}>
                {message.text}
              </div>
            )}
          </div>
        ) : (
          /* STATE 2: CONFIGURATION & PROCESSING */
          <div style={{ width: '100%', maxWidth: '1000px' }}>
            
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '32px' }}>
              <h2 style={{ fontSize: '28px' }}>Configure Extraction</h2>
              <button onClick={() => setFiles([])} className="btn btn-ghost" style={{ fontSize: '14px' }}>
                Cancel & Upload Different Files
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 350px', gap: '32px' }}>
              {/* Left Column: File List & Config Form */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
                
                {/* File List Card */}
                <div className="glass-panel" style={{ padding: '24px', borderRadius: 'var(--radius-lg)', background: 'white' }}>
                  <h3 style={{ fontSize: '16px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}><FiFileText /> Selected Files ({files.length})</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    {files.map((file, idx) => (
                      <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', border: '1px solid var(--border)', borderRadius: 'var(--radius)' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                          <FiFile style={{ color: 'var(--primary)', fontSize: '20px' }} />
                          <div>
                            <p style={{ fontWeight: '600', fontSize: '14px', margin: 0 }}>{file.name}</p>
                            <p style={{ fontSize: '12px', color: 'var(--text-muted)', margin: 0 }}>{(file.size / 1024).toFixed(2)} KB</p>
                          </div>
                        </div>
                        <button onClick={() => removeFile(idx)} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', padding: '4px' }}><FiX size={18} /></button>
                      </div>
                    ))}
                  </div>
                  <div style={{ marginTop: '16px' }}>
                    <label htmlFor="add-more-files" className="btn btn-outline" style={{ width: '100%', borderStyle: 'dashed' }}>
                      + Add more files
                    </label>
                    <input id="add-more-files" type="file" multiple accept={conversionMode === 'pdf' ? ".pdf" : ".xlsx,.xls"} onChange={handleFileChange} style={{ display: 'none' }} />
                  </div>
                </div>

                {/* Configuration Card */}
                <div className="glass-panel" style={{ padding: '32px', borderRadius: 'var(--radius-lg)', background: 'white' }}>
                  <h3 style={{ fontSize: '18px', marginBottom: '24px', display: 'flex', alignItems: 'center', gap: '8px' }}><FiSettings /> Settings</h3>
                  
                  <div className="form-row">
                    <div>
                      <label className="form-label">Academic Year</label>
                      <select className="form-control" value={academicYear} onChange={(e) => setAcademicYear(e.target.value)}>
                        <option value="2023-24">2023-24</option>
                        <option value="2024-25">2024-25</option>
                        <option value="2025-26">2025-26</option>
                      </select>
                    </div>
                    <div>
                      <label className="form-label">Year</label>
                      <select className="form-control" value={year} onChange={(e) => setYear(e.target.value)}>
                        <option value="first">First Year</option>
                        <option value="second">Second Year</option>
                        <option value="third">Third Year</option>
                        <option value="fourth">Fourth Year</option>
                      </select>
                    </div>
                  </div>

                  <div className="form-row">
                    <div>
                      <label className="form-label">Semester</label>
                      <select className="form-control" value={semester} onChange={(e) => setSemester(e.target.value)}>
                        <option value="I">Semester I</option>
                        <option value="II">Semester II</option>
                        <option value="III">Semester III</option>
                        <option value="IV">Semester IV</option>
                        <option value="V">Semester V</option>
                        <option value="VI">Semester VI</option>
                        <option value="VII">Semester VII</option>
                        <option value="VIII">Semester VIII</option>
                      </select>
                    </div>
                    <div>
                      <label className="form-label">Department</label>
                      <select className="form-control" value={department} onChange={(e) => setDepartment(e.target.value)}>
                        <option value="COMPUTER SCIENCE & ENGINEERING">Computer Science & Engg</option>
                        <option value="ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING">AI & ML</option>
                        <option value="ELECTRONICS & TELECOMMUNICATION ENGINEERING">E&TC Engg</option>
                        <option value="MECHANICAL ENGINEERING">Mechanical Engg</option>
                        <option value="CIVIL ENGINEERING">Civil Engg</option>
                      </select>
                    </div>
                  </div>

                  {conversionMode === 'pdf' && (
                    <div style={{ display: 'flex', gap: '24px', marginTop: '16px', padding: '16px', background: 'var(--bg-main)', borderRadius: 'var(--radius)' }}>
                      <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '14px', fontWeight: '500' }}>
                        <input type="radio" name="resultType" value="regular" checked={resultType === 'regular'} onChange={() => setResultType('regular')} style={{ accentColor: 'var(--primary)' }} /> 
                        Regular Result
                      </label>
                      <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '14px', fontWeight: '500' }}>
                        <input type="radio" name="resultType" value="supplementary" checked={resultType === 'supplementary'} onChange={() => setResultType('supplementary')} style={{ accentColor: 'var(--primary)' }} /> 
                        Supplementary Result
                      </label>
                    </div>
                  )}
                </div>
              </div>

              {/* Right Column: Action Panel */}
              <div>
                <div className="glass-panel" style={{ padding: '32px', borderRadius: 'var(--radius-lg)', background: 'white', position: 'sticky', top: '100px' }}>
                  <h3 style={{ fontSize: '18px', marginBottom: '24px' }}>Ready to process?</h3>
                  
                  {message.text && (
                    <div style={{ padding: '12px 16px', borderRadius: '8px', marginBottom: '24px', fontSize: '14px', background: message.type === 'error' ? 'var(--danger-light)' : 'var(--success-light)', color: message.type === 'error' ? '#991b1b' : '#065f46' }}>
                      {message.text}
                    </div>
                  )}

                  <button 
                    className="btn btn-primary" 
                    onClick={handleUpload} 
                    disabled={files.length === 0 || loading || previewState}
                    style={{ width: '100%', padding: '16px', fontSize: '16px', marginBottom: '16px' }}
                  >
                    {loading ? (
                      <><div className="spinner" style={{ width: '20px', height: '20px', borderWidth: '2px' }}></div> Processing...</>
                    ) : (
                      <>{conversionMode === 'excel-to-pdf' ? 'Convert to PDF' : 'Extract Data'} <FiArrowRight /></>
                    )}
                  </button>
                  
                  <p style={{ fontSize: '13px', color: 'var(--text-muted)', textAlign: 'center', margin: 0 }}>
                    <FiCheck style={{ color: 'var(--success)', verticalAlign: 'middle', marginRight: '4px' }} />
                    Secure processing. Files are not permanently stored.
                  </p>
                </div>
              </div>
            </div>

            {/* Data Preview Modal / Section */}
            {previewState && (
              <div style={{ marginTop: '40px' }}>
                <DataPreview 
                  data={previewState.students_data} 
                  subjectNames={previewState.subject_names} 
                  onGenerate={handleGenerate}
                  onCancel={() => setPreviewState(null)}
                  mode={conversionMode}
                />
              </div>
            )}
          </div>
        )}

        {/* Share Modal */}
        {shareFilename && (
          <ShareModal 
            filename={shareFilename} 
            onClose={() => setShareFilename(null)} 
          />
        )}
      </div>
    </div>
  );
}
