import { useState, useEffect, createContext, useContext } from 'react';
import { getHealth, getDocumentStats } from './services/api';

const AppContext = createContext(null);
export const useApp = () => useContext(AppContext);

import SearchPage from './pages/SearchPage';
import FoldersPage from './pages/FoldersPage';
import LibraryPage from './pages/LibraryPage';
import GraphPage from './pages/GraphPage';
import SettingsPage from './pages/SettingsPage';

const NAV = [
  { id: 'search',  label: 'Search',  icon: '⌕' },
  { id: 'folders', label: 'Folders', icon: '◫' },
  { id: 'library', label: 'Library', icon: '☰' },
  { id: 'graph',   label: 'Graph',   icon: '◎' },
  { id: 'settings',label: 'Settings',icon: '⚙' },
];

const APP_NAME = 'SYNAPSE';

export default function App() {
  const [page, setPage] = useState('search');
  const [health, setHealth] = useState(null);
  const [stats, setStats] = useState(null);

  useEffect(() => {
    const poll = async () => {
      try {
        const [h, s] = await Promise.all([getHealth(), getDocumentStats()]);
        setHealth(h);
        setStats(s);
      } catch { setHealth(null); }
    };
    poll();
    const iv = setInterval(poll, 8000);
    return () => clearInterval(iv);
  }, []);

  const isElectron = typeof window !== 'undefined' && window.electronAPI;
  const backendOk = health?.status === 'ready';
  const ollamaOk = health?.ollama?.available;

  return (
    <AppContext.Provider value={{ health, stats, page, setPage }}>
      {isElectron && (
        <div className="titlebar">
          <div className="titlebar__brand">
            <div className="titlebar__logo" />
            <span className="titlebar__name">{APP_NAME}</span>
          </div>
          <div className="titlebar__controls">
            <button className="titlebar__btn" onClick={() => window.electronAPI.minimize()}>─</button>
            <button className="titlebar__btn" onClick={() => window.electronAPI.maximize()}>□</button>
            <button className="titlebar__btn titlebar__btn--close" onClick={() => window.electronAPI.close()}>✕</button>
          </div>
        </div>
      )}

      <div className="app-layout">
        <aside className="sidebar">
          <nav className="sidebar__nav">
            {NAV.map(n => (
              <button
                key={n.id}
                className={`sidebar__link ${page === n.id ? 'sidebar__link--active' : ''}`}
                onClick={() => setPage(n.id)}
              >
                <span className="icon">{n.icon}</span>
                {n.label}
              </button>
            ))}
          </nav>
          <div className="sidebar__divider" />
          <div className="sidebar__section">Index</div>
          <div className="sidebar__stats">
            <div className="stat-row">
              <span className="icon">📄</span>
              <span className="stat-row__label">Text</span>
              <span className="stat-row__value">{stats?.text ?? 0}</span>
            </div>
            <div className="stat-row">
              <span className="icon">🖼</span>
              <span className="stat-row__label">Images</span>
              <span className="stat-row__value">{stats?.image ?? 0}</span>
            </div>
            <div className="stat-row">
              <span className="icon">♫</span>
              <span className="stat-row__label">Audio</span>
              <span className="stat-row__value">{stats?.audio ?? 0}</span>
            </div>
            <div className="sidebar__divider" />
            <div className="stat-row">
              <span className="icon">✓</span>
              <span className="stat-row__label">Indexed</span>
              <span className="stat-row__value">{stats?.indexed ?? 0}</span>
            </div>
            {(stats?.error ?? 0) > 0 && (
              <div className="stat-row">
                <span className="icon">✗</span>
                <span className="stat-row__label">Errors</span>
                <span className="stat-row__value" style={{background:'var(--red-soft)',color:'var(--red)'}}>{stats.error}</span>
              </div>
            )}
          </div>
        </aside>

        <main className="main-content">
          {page === 'search'   && <SearchPage />}
          {page === 'folders'  && <FoldersPage />}
          {page === 'library'  && <LibraryPage />}
          {page === 'graph'    && <GraphPage />}
          {page === 'settings' && <SettingsPage />}
        </main>
      </div>

      <div className="statusbar">
        <div className="statusbar__item">
          <span className={`statusbar__dot ${backendOk ? 'statusbar__dot--ok' : 'statusbar__dot--err'}`} />
          {backendOk ? 'Backend' : 'Offline'}
        </div>
        <div className="statusbar__item">
          <span className={`statusbar__dot ${ollamaOk ? 'statusbar__dot--ok' : 'statusbar__dot--warn'}`} />
          {ollamaOk ? health?.ollama?.model : 'Ollama'}
        </div>
        <div className="statusbar__item" style={{marginLeft:'auto'}}>
          {stats?.total ?? 0} documents
        </div>
      </div>
    </AppContext.Provider>
  );
}
