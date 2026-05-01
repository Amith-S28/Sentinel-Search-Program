const { app, BrowserWindow, ipcMain, dialog, shell, Tray, Menu, nativeTheme } = require('electron');
const path = require('path');
const { PythonManager } = require('./python-manager');

// Force dark mode
nativeTheme.themeSource = 'dark';

let mainWindow = null;
let tray = null;
let pythonManager = null;

const isDev = !app.isPackaged;
const FRONTEND_DEV_URL = 'http://localhost:5173';

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 900,
    minHeight: 600,
    frame: false,
    transparent: false,
    backgroundColor: '#101114',
    titleBarStyle: 'hidden',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
    show: false,
  });

  // Load the frontend
  if (isDev) {
    mainWindow.loadURL(FRONTEND_DEV_URL);
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  } else {
    mainWindow.loadFile(path.join(__dirname, '..', 'frontend', 'dist', 'index.html'));
  }

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// ─── IPC Handlers ────────────────────────────────────────────────

// Window controls
ipcMain.on('window:minimize', () => mainWindow?.minimize());
ipcMain.on('window:maximize', () => {
  if (mainWindow?.isMaximized()) {
    mainWindow.unmaximize();
  } else {
    mainWindow?.maximize();
  }
});
ipcMain.on('window:close', () => mainWindow?.close());
ipcMain.handle('window:isMaximized', () => mainWindow?.isMaximized());

// Folder picker
ipcMain.handle('dialog:selectFolder', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openDirectory'],
    title: 'Select a folder to index',
  });
  if (result.canceled) return null;
  return result.filePaths[0];
});

// File picker
ipcMain.handle('dialog:selectFile', async (_, filters) => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openFile'],
    title: 'Select a file',
    filters: filters || [
      { name: 'Images', extensions: ['jpg', 'jpeg', 'png', 'bmp', 'webp', 'tiff'] },
      { name: 'Audio', extensions: ['mp3', 'wav', 'flac', 'ogg', 'm4a'] },
      { name: 'All Files', extensions: ['*'] },
    ],
  });
  if (result.canceled) return null;
  return result.filePaths[0];
});

// Open file in Explorer
ipcMain.handle('shell:openInExplorer', async (_, filePath) => {
  shell.showItemInFolder(filePath);
});

// Open file with default app
ipcMain.handle('shell:openFile', async (_, filePath) => {
  shell.openPath(filePath);
});

// Get app data path
ipcMain.handle('app:getDataPath', () => {
  return isDev
    ? path.join(__dirname, '..', 'data')
    : path.join(app.getPath('userData'), 'data');
});

// Get platform info
ipcMain.handle('app:getPlatformInfo', () => ({
  platform: process.platform,
  arch: process.arch,
  isDev,
}));

// Backend status
ipcMain.handle('backend:getStatus', () => {
  return pythonManager ? pythonManager.getStatus() : { status: 'not_started' };
});

// ─── App Lifecycle ───────────────────────────────────────────────

app.whenReady().then(async () => {
  // Start Python backend
  pythonManager = new PythonManager({
    projectDir: isDev ? path.join(__dirname, '..') : path.join(process.resourcesPath),
    port: 8420,
  });

  pythonManager.on('ready', () => {
    console.log('[Electron] Python backend is ready');
    if (mainWindow) {
      mainWindow.webContents.send('backend:statusChange', { status: 'ready' });
    }
  });

  pythonManager.on('error', (err) => {
    console.error('[Electron] Python backend error:', err);
    if (mainWindow) {
      mainWindow.webContents.send('backend:statusChange', { status: 'error', error: err });
    }
  });

  await pythonManager.start();
  createWindow();
});

app.on('window-all-closed', async () => {
  if (pythonManager) {
    await pythonManager.stop();
  }
  app.quit();
});

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    createWindow();
  }
});
