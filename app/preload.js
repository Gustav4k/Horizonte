const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('desktop', { photo: () => ipcRenderer.invoke('photo'), quit: () => ipcRenderer.invoke('quit'), onUpdate: f => ipcRenderer.on('upd', (e, d) => f(d)), install: () => ipcRenderer.invoke('upd-install'), download: () => ipcRenderer.invoke('upd-download') });
