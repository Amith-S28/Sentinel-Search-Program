import { useState, useEffect } from 'react';
import { getDocuments, getDocumentStats } from '../services/api';

export default function LibraryPage() {
  const [docs, setDocs] = useState([]);
  const [stats, setStats] = useState(null);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    const load = async () => {
      const params = filter !== 'all' ? { modality: filter } : {};
      const [d, s] = await Promise.all([getDocuments(params), getDocumentStats()]);
      setDocs(d); setStats(s);
    };
    load();
  }, [filter]);

  const fmtSize = (b) => {
    if (!b) return '—';
    if (b < 1024) return b + ' B';
    if (b < 1048576) return (b / 1024).toFixed(1) + ' KB';
    return (b / 1048576).toFixed(1) + ' MB';
  };

  const icon = (m) => m === 'text' ? '📄' : m === 'image' ? '🖼' : '♫';
  const statusColor = (s) => s === 'indexed' ? 'var(--green)' : s === 'error' ? 'var(--red)' : 'var(--amber)';

  const filters = [
    { key: 'all',   label: 'All',    count: stats?.total },
    { key: 'text',  label: 'Text',   count: stats?.text },
    { key: 'image', label: 'Images', count: stats?.image },
    { key: 'audio', label: 'Audio',  count: stats?.audio },
  ];

  return (
    <div className="library-page">
      <div className="page-header">
        <h2 className="page-header__title">Library</h2>
        <div className="filter-bar">
          {filters.map(f => (
            <button
              key={f.key}
              className={`filter-chip ${filter === f.key ? 'filter-chip--active' : ''}`}
              onClick={() => setFilter(f.key)}
            >
              {f.label}{f.count != null ? ` (${f.count})` : ''}
            </button>
          ))}
        </div>
      </div>

      {docs.length === 0 ? (
        <div className="empty-state animate-in" style={{marginTop: 60}}>
          <div className="empty-state__icon">☰</div>
          <div className="empty-state__title">No documents yet</div>
          <div className="empty-state__desc">Add folders and run indexing to populate your library</div>
        </div>
      ) : (
        <div className="file-list">
          {/* Header */}
          <div className="file-row" style={{color:'var(--text-faint)', fontSize:10.5, fontWeight:600, textTransform:'uppercase', letterSpacing:'1px', cursor:'default'}}>
            <span className="file-row__icon" />
            <span className="file-row__name">File Name</span>
            <span className="file-row__meta">
              <span style={{width:50, textAlign:'right'}}>Size</span>
              <span style={{width:50, textAlign:'right'}}>Chunks</span>
              <span style={{width:60, textAlign:'right'}}>Type</span>
              <span style={{width:5}} />
            </span>
          </div>
          {docs.map(doc => (
            <div key={doc.id} className="file-row animate-in" onClick={() => window.electronAPI?.openInExplorer?.(doc.file_path)} title={doc.file_path}>
              <span className="file-row__icon">{icon(doc.modality)}</span>
              <span className="file-row__name">{doc.file_name}</span>
              <span className="file-row__meta">
                <span className="file-row__size" style={{width:50, textAlign:'right'}}>{fmtSize(doc.file_size)}</span>
                <span style={{width:50, textAlign:'right'}}>{doc.chunk_count || '—'}</span>
                <span style={{width:60, textAlign:'right'}}><span className={`badge badge--${doc.modality}`}>{doc.modality}</span></span>
                <span className="file-row__status" style={{background: statusColor(doc.index_status)}} title={doc.index_status} />
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
