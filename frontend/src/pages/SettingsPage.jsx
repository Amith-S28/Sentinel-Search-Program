import { useApp } from '../App';

export default function SettingsPage() {
  const { health } = useApp();
  const m = health?.models || {};

  return (
    <div className="settings-page">
      <div className="page-header" style={{padding:'20px 0 0'}}>
        <h2 className="page-header__title">Settings</h2>
      </div>

      <div className="setting-group" style={{marginTop:20}}>
        <div className="setting-group__label">Language Model</div>
        <div className="card" style={{padding:14}}>
          <div className="setting-row">
            <div>
              <div className="setting-row__label">Ollama (Local)</div>
              <div className="setting-row__desc">Runs on your GPU — fully private</div>
            </div>
            <span className={`badge ${health?.ollama?.available ? 'badge--success' : 'badge--error'}`}>
              {health?.ollama?.available ? 'Connected' : 'Offline'}
            </span>
          </div>
          {!health?.ollama?.available && (
            <div className="setup-hint">
              1. Install from <strong>ollama.com</strong><br/>
              2. Run: <code>ollama pull llama3.1:8b</code><br/>
              3. Restart the app
            </div>
          )}
          <div className="setting-row">
            <div className="setting-row__label">Model</div>
            <div className="setting-row__value">{health?.ollama?.model || '—'}</div>
          </div>
        </div>
      </div>

      <div className="setting-group">
        <div className="setting-group__label">Embedding Models</div>
        <div className="card" style={{padding:14}}>
          {[
            {key:'text_embedder', label:'Text (MiniLM)'},
            {key:'image_embedder', label:'Image (CLIP)'},
            {key:'audio_embedder', label:'Audio (Whisper+CLAP)'},
          ].map(({key, label}) => (
            <div className="setting-row" key={key}>
              <div className="setting-row__label">{label}</div>
              <span className={`badge ${m[key]==='loaded' ? 'badge--success' : 'badge--text'}`}>
                {m[key]==='loaded' ? 'Loaded' : 'On demand'}
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="setting-group">
        <div className="setting-group__label">Vector Database</div>
        <div className="card" style={{padding:14}}>
          <div className="setting-row">
            <div className="setting-row__label">Points</div>
            <div className="setting-row__value">{health?.vector_db?.points_count ?? 0}</div>
          </div>
          <div className="setting-row">
            <div className="setting-row__label">Status</div>
            <span className="badge badge--success">{health?.vector_db?.status || '—'}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
