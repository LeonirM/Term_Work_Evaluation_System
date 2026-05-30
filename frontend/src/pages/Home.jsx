import { Link } from 'react-router-dom';
import { 
  FiFileText, FiGrid, 
  FiZap, FiShield, FiCloud, FiCheckCircle, FiChevronRight, FiStar
} from 'react-icons/fi';
import { AiOutlineFilePdf, AiOutlineFileExcel, AiOutlinePicture } from 'react-icons/ai';

export default function Home() {
  return (
    <div style={{ overflowX: 'hidden' }}>
      {/* HERO SECTION */}
      <section className="section" style={{ position: 'relative', overflow: 'hidden', paddingTop: '120px', paddingBottom: '80px' }}>
        {/* Background Decorative Blobs */}
        <div style={{ position: 'absolute', top: '-10%', left: '-5%', width: '400px', height: '400px', background: 'rgba(59, 130, 246, 0.15)', filter: 'blur(80px)', borderRadius: '50%', zIndex: -1 }}></div>
        <div style={{ position: 'absolute', bottom: '-10%', right: '-5%', width: '500px', height: '500px', background: 'rgba(236, 72, 153, 0.1)', filter: 'blur(100px)', borderRadius: '50%', zIndex: -1 }}></div>
        
        <div className="container" style={{ textAlign: 'center', maxWidth: '900px' }}>
          <h1 style={{ fontSize: '56px', marginBottom: '24px', lineHeight: '1.1' }}>
            The ultimate tool to <br/>
            <span className="text-gradient">Extract & Format Data</span>
          </h1>
          <p className="section-subtitle" style={{ fontSize: '20px', marginBottom: '48px', maxWidth: '700px' }}>
            Instantly convert complex academic PDFs and messy Excel sheets into structured, presentation-ready reports. No manual data entry required.
          </p>
          
          <div style={{ display: 'flex', gap: '20px', justifyContent: 'center', flexWrap: 'wrap' }}>
            <Link to="/dashboard/pdf-to-excel" className="btn btn-primary btn-lg" style={{ padding: '16px 40px', borderRadius: '30px', fontSize: '18px' }}>
              <AiOutlineFilePdf size={24} style={{ marginRight: '8px' }} /> PDF to Excel
            </Link>
            <Link to="/dashboard/excel-to-excel" className="btn btn-outline btn-lg" style={{ padding: '16px 40px', borderRadius: '30px', fontSize: '18px', background: 'white' }}>
              <AiOutlineFileExcel size={24} style={{ marginRight: '8px' }} /> Excel Formatter
            </Link>
          </div>
        </div>
      </section>

      {/* TOOL CARDS SECTION */}
      <section className="section" style={{ background: 'white' }}>
        <div className="container">
          <div style={{ textAlign: 'center', marginBottom: '60px' }}>
            <h2 className="section-title">Everything you need in one place</h2>
            <p className="section-subtitle">Powerful extraction algorithms tailored for complex tabular data.</p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '32px' }}>
            <Link to="/dashboard/pdf-to-excel" className="tool-card" style={{ textAlign: 'left', alignItems: 'flex-start' }}>
              <div className="tool-icon-wrapper" style={{ background: 'rgba(239, 68, 68, 0.1)', color: '#ef4444' }}><AiOutlineFilePdf /></div>
              <h3 className="tool-title" style={{ fontSize: '22px' }}>PDF to Excel</h3>
              <p className="tool-desc">Upload DBATU result PDFs. Our parser automatically identifies tables, subjects, and grades, outputting a clean Excel sheet.</p>
              <div style={{ marginTop: 'auto', paddingTop: '16px', color: 'var(--primary)', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '4px' }}>
                Try it out <FiChevronRight />
              </div>
            </Link>
            
            <Link to="/dashboard/excel-to-excel" className="tool-card" style={{ textAlign: 'left', alignItems: 'flex-start' }}>
              <div className="tool-icon-wrapper" style={{ background: 'rgba(16, 185, 129, 0.1)', color: '#10b981' }}><AiOutlineFileExcel /></div>
              <h3 className="tool-title" style={{ fontSize: '22px' }}>Excel Formatter</h3>
              <p className="tool-desc">Clean up raw extracted data. Automatically resize columns, bold headers, center text, and add standard borders instantly.</p>
              <div style={{ marginTop: 'auto', paddingTop: '16px', color: 'var(--primary)', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '4px' }}>
                Try it out <FiChevronRight />
              </div>
            </Link>

            <Link to="/dashboard/excel-to-pdf" className="tool-card" style={{ textAlign: 'left', alignItems: 'flex-start' }}>
              <div className="tool-icon-wrapper" style={{ background: 'rgba(245, 158, 11, 0.1)', color: '#f59e0b' }}><AiOutlinePicture /></div>
              <h3 className="tool-title" style={{ fontSize: '22px' }}>Excel to PDF</h3>
              <p className="tool-desc">Convert your perfectly formatted Excel reports into un-editable, shareable PDF documents ready for printing.</p>
              <div style={{ marginTop: 'auto', paddingTop: '16px', color: 'var(--primary)', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '4px' }}>
                Try it out <FiChevronRight />
              </div>
            </Link>
          </div>
        </div>
      </section>

      {/* WORKFLOW SECTION */}
      <section className="section">
        <div className="container" style={{ textAlign: 'center' }}>
          <h2 className="section-title">How it works</h2>
          <p className="section-subtitle">A seamless process from raw document to polished report.</p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '40px', marginTop: '60px' }}>
            <div style={{ position: 'relative' }}>
              <div style={{ width: '80px', height: '80px', background: 'var(--primary-gradient)', borderRadius: '24px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '32px', color: 'white', margin: '0 auto 24px', boxShadow: 'var(--shadow-primary)' }}>
                1
              </div>
              <h3 style={{ fontSize: '22px', marginBottom: '12px' }}>Upload File</h3>
              <p style={{ color: 'var(--text-secondary)' }}>Drag and drop your PDF or Excel file securely onto our servers.</p>
            </div>
            
            <div style={{ position: 'relative' }}>
              <div style={{ width: '80px', height: '80px', background: 'var(--primary-gradient)', borderRadius: '24px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '32px', color: 'white', margin: '0 auto 24px', boxShadow: 'var(--shadow-primary)' }}>
                2
              </div>
              <h3 style={{ fontSize: '22px', marginBottom: '12px' }}>Configure</h3>
              <p style={{ color: 'var(--text-secondary)' }}>Select your academic year, semester, and department to customize the extraction.</p>
            </div>

            <div style={{ position: 'relative' }}>
              <div style={{ width: '80px', height: '80px', background: 'var(--primary-gradient)', borderRadius: '24px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '32px', color: 'white', margin: '0 auto 24px', boxShadow: 'var(--shadow-primary)' }}>
                3
              </div>
              <h3 style={{ fontSize: '22px', marginBottom: '12px' }}>Download</h3>
              <p style={{ color: 'var(--text-secondary)' }}>Instantly download your flawlessly formatted results report.</p>
            </div>
          </div>
        </div>
      </section>

      {/* PREMIUM CTA SECTION */}
      <section className="section" style={{ background: 'var(--bg-main)' }}>
        <div className="container">
          <div className="glass-panel" style={{ padding: '64px', borderRadius: '32px', background: 'white', textAlign: 'center', position: 'relative', overflow: 'hidden' }}>
            <div style={{ position: 'absolute', right: '-10%', top: '-20%', width: '300px', height: '300px', background: 'var(--primary-light)', opacity: 0.1, filter: 'blur(40px)', borderRadius: '50%' }}></div>
            
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', background: 'var(--warning-light)', color: '#d97706', padding: '8px 16px', borderRadius: '30px', fontWeight: '700', fontSize: '14px', marginBottom: '24px' }}>
              <FiStar /> PRO FEATURES
            </div>
            <h2 style={{ fontSize: '40px', marginBottom: '24px' }}>Unlock the full potential</h2>
            <p style={{ fontSize: '18px', color: 'var(--text-secondary)', maxWidth: '600px', margin: '0 auto 40px' }}>
              Create a free account to track your conversion history, view personalized analytics, and store your extracted reports securely.
            </p>
            <div style={{ display: 'flex', gap: '16px', justifyContent: 'center' }}>
              <Link to="/signup" className="btn btn-primary btn-lg">Create Free Account</Link>
              <Link to="/login" className="btn btn-outline btn-lg">Sign In</Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
