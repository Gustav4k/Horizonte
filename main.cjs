const { app, BrowserWindow, Menu, protocol, net, ipcMain, shell } = require('electron');
const path = require('path'), fs = require('fs'), { pathToFileURL } = require('url');
const TEST = !!process.env.HZ_TEST;
app.commandLine.appendSwitch('force_high_performance_gpu');
app.commandLine.appendSwitch('disk-cache-size', String(2 * 1024 ** 3));
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
if (TEST) {
  app.setPath('userData', process.env.HZ_TEST);
  app.commandLine.appendSwitch('mute-audio');
  app.commandLine.appendSwitch('disable-renderer-backgrounding');
  app.commandLine.appendSwitch('disable-features', 'CalculateNativeWinOcclusion');
}
protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true } }]);
if (!TEST && !app.requestSingleInstanceLock()) app.quit();
let win;
const root = path.join(__dirname, 'app');
app.whenReady().then(() => {
  Menu.setApplicationMenu(null);
  protocol.handle('app', req => {
    const f = path.normalize(path.join(root, decodeURIComponent(new URL(req.url).pathname)));
    return f.startsWith(root + path.sep) && fs.existsSync(f) ? net.fetch(pathToFileURL(f).href) : new Response('', { status: 404 });
  });
  win = new BrowserWindow({
    width: 1600, height: 960, minWidth: 1024, minHeight: 640, show: !TEST, fullscreen: !TEST, backgroundColor: '#0b171e', title: 'Horizonte',
    icon: path.join(root, 'icon.png'),
    webPreferences: { preload: path.join(root, 'preload.js'), backgroundThrottling: false }
  });
  win.webContents.setWindowOpenHandler(({ url }) => { if (url.startsWith('https://')) shell.openExternal(url); return { action: 'deny' }; });
  if (!TEST) win.webContents.on('render-process-gone', (e, d) => { if (d.reason !== 'clean-exit') win.reload(); }); // o voo salvo aparece em Continuar
  win.webContents.on('will-navigate', e => e.preventDefault());
  win.webContents.on('before-input-event', (e, i) => { if (i.type === 'keyDown' && i.key === 'F11') win.setFullScreen(!win.isFullScreen()); });
  ipcMain.handle('photo', async () => {
    const dir = path.join(app.getPath('pictures'), 'Horizonte'); fs.mkdirSync(dir, { recursive: true });
    const f = path.join(dir, `horizonte-${new Date().toISOString().replace(/[:.]/g, '-')}.png`);
    fs.writeFileSync(f, (await win.webContents.capturePage()).toPNG()); return f;
  });
  ipcMain.handle('quit', () => app.quit());
  // Atualização: o instalado baixa a nova versão sozinho do GitHub; ao reiniciar, ela substitui a antiga
  const send = d => win && !win.isDestroyed() && win.webContents.send('upd', d);
  let up = null; ipcMain.handle('upd-install', () => up?.quitAndInstall(true, true));
  if (app.isPackaged && !TEST && !process.env.PORTABLE_EXECUTABLE_DIR) {
    const mark = path.join(app.getPath('userData'), 'versao.txt'), was = fs.existsSync(mark) ? fs.readFileSync(mark, 'utf8') : '';
    if (was !== app.getVersion()) { fs.rmSync(path.join(process.env.LOCALAPPDATA || '', 'horizonte-updater'), { recursive: true, force: true }); fs.writeFileSync(mark, app.getVersion()); } // instalador da versão anterior não fica ocupando espaço
    up = require('electron-updater').autoUpdater; up.autoInstallOnAppQuit = true; up.logger = null;
    up.on('update-available', i => send({ s: 'baixando', v: i.version, p: 0 })); up.on('download-progress', p => send({ s: 'baixando', p: Math.round(p.percent) })); up.on('update-downloaded', i => send({ s: 'pronta', v: i.version })); up.on('error', () => {});
    win.webContents.once('did-finish-load', () => up.checkForUpdates().catch(() => {}));
  }
  if (TEST) require(process.env.HZ_DRIVE)(win, app);
  win.loadURL('app://horizonte/index.html');
});
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
app.on('window-all-closed', () => app.quit());
