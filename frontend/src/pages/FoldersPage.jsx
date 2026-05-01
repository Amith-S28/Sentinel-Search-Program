import { useState, useEffect } from 'react';
import { getFolders, addFolder, removeFolder, startIndexing, getIndexingStatus } from '../services/api';
import { selectFolder } from '../services/electron';

export default function FoldersPage() {
  const [folders, setFolders] = useState([]);
  const [ix, setIx] = useState(null);
  const [loading, setLoading] = useState(false);

  const refresh = async () => {
    const [f, s] = await Promise.all([getFolders(), getIndexingStatus()]);
    setFolders(f); setIx(s);
  };

  useEffect(() => { refresh(); }, []);

  useEffect(() => {
    if (!ix?.is_running) return;
    const iv = setInterval(async () => {
      const s = await getIndexingStatus();
      setIx(s);
      if (!s.is_running) { clearInterval(iv); refresh(); }
    }, 800);
    return () => clearInterval(iv);
  }, [ix?.is_running]);

  const handleAdd = async () => {
    const path = await selectFolder();
    if (!path) return;
    try { await addFolder(path); refresh(); }
    catch (e) { alert(e.response?.data?.detail || 'Failed to add folder'); }
  };

  const handleRemove = async (id) => {
    if (!confirm('Remove this folder and its index data?')) return;
    await removeFolder(id); refresh();
  };

  const handleIndex = async (fid) => {
    setLoading(true);
    try { await startIndexing(fid); refresh(); }
    catch (e) { alert(e.response?.data?.detail || 'Failed to start indexing'); }
    setLoading(false);
  };

  const pct = ix?.total > 0 ? Math.round((ix.processed / ix.total) * 100) : 0;

  return (
    <div className="folders-page">
      <div className="page-header">
        <h2 className="page-header__title">Folders</h2>
        <div style={{display:'flex', gap:6}}>
          <button className="btn btn--primary btn--sm" onClick={handleAdd}>+ Add Folder</button>
          <button className="btn btn--ghost btn--sm" onClick={() => handleIndex()} disabled={loading || ix?.is_running || !folders.length}>
            {ix?.is_running ? 'Indexing…' : '▶ Index All'}
          </button>
        </div>
      </div>

      {ix?.is_running && (
        <div className="progress-banner animate-in">
          <div className="progress-banner__header">
            <span className="progress-banner__file">{ix.current_file || 'Starting…'}</span>
            <span className="progress-banner__count">{ix.processed} / {ix.total} files  ·  {pct}%{ix.errors > 0 && `  ·  ${ix.errors} errors`}</span>
          </div>
          <div className="progress"><div className="progress__fill" style={{width:`${pct}%`}} /></div>
        </div>
      )}

      {folders.length === 0 ? (
        <div className="empty-state animate-in" style={{marginTop: 60}}>
          <div className="empty-state__icon">◫</div>
          <div className="empty-state__title">No folders added</div>
          <div className="empty-state__desc">Add a folder to start indexing your documents</div>
        </div>
      ) : (
        <div style={{marginTop: 16}}>
          {folders.map(f => (
            <div key={f.id} className="card folder-row animate-in">
              <div className="folder-row__icon">📂</div>
              <div className="folder-row__info">
                <div className="folder-row__path">{f.path}</div>
                <div className="folder-row__meta">
                  {f.file_count} files · {f.last_scan_time ? `Scanned ${new Date(f.last_scan_time).toLocaleDateString()}` : 'Not scanned'}
                </div>
              </div>
              <div className="folder-row__actions">
                <button className="btn btn--ghost btn--sm" onClick={() => handleIndex(f.id)} disabled={ix?.is_running}>Index</button>
                <button className="btn btn--ghost btn--sm btn--danger" onClick={() => handleRemove(f.id)}>Remove</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
