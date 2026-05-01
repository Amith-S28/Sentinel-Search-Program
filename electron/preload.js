const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  // ─── Window Controls ────────────────────────────────────────
  minimize: () => ipcRenderer.send('window:minimize'),
  maximize: () => ipcRenderer.send('window:maximize'),
  close: () => ipcRenderer.send('window:close'),
  isMaximized: () => ipcRenderer.invoke('window:isMaximized'),

  // ─── File Dialogs ───────────────────────────────────────────
  selectFolder: () => ipcRenderer.invoke('dialog:selectFolder'),
  selectFile: (filters) => ipcRenderer.invoke('dialog:selectFile', filters),

  // ─── Shell ──────────────────────────────────────────────────
  openInExplorer: (path) => ipcRenderer.invoke('shell:openInExplorer', path),
  openFile: (path) => ipcRenderer.invoke('shell:openFile', path),

  // ─── App Info ───────────────────────────────────────────────
  getDataPath: () => ipcRenderer.invoke('app:getDataPath'),
  getPlatformInfo: () => ipcRenderer.invoke('app:getPlatformInfo'),

  // ─── Backend ────────────────────────────────────────────────
  getBackendStatus: () => ipcRenderer.invoke('backend:getStatus'),
  onBackendStatusChange: (callback) => {
    const handler = (_, data) => callback(data);
    ipcRenderer.on('backend:statusChange', handler);
    return () => ipcRenderer.removeListener('backend:statusChange', handler);
  },
});
