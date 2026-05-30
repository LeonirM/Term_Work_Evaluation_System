export default function Footer() {
  return (
    <footer style={{ padding: '40px 20px', textAlign: 'center', borderTop: '1px solid var(--border)', background: 'var(--bg-light)', color: 'var(--text-muted)' }}>
      <p>&copy; {new Date().getFullYear()} DataExtractor Tool. All rights reserved.</p>
    </footer>
  );
}
