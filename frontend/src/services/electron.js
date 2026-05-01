const isElectron = typeof window !== 'undefined' && window.electronAPI;

export const selectFolder = async () => {
  if (isElectron) return window.electronAPI.selectFolder();
  return prompt('Enter folder path:');
};

export const selectFile = async (filters) => {
  if (isElectron) return window.electronAPI.selectFile(filters);
  return prompt('Enter file path:');
};

export const openInExplorer = (path) => {
  if (isElectron) window.electronAPI.openInExplorer(path);
};

export const openFile = (path) => {
  if (isElectron) window.electronAPI.openFile(path);
};

export { isElectron };
