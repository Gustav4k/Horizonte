const { app, BrowserWindow, Menu, protocol, net, ipcMain, shell, dialog } = require('electron');
const path = require('path'), fs = require('fs'), { pathToFileURL } = require('url');
const espera = require('./recupera.cjs');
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
  const quedas = [];
  if (!TEST || process.env.HZ_QUEDA) win.webContents.on('render-process-gone', async (e, d) => { // o voo salvo aparece em Continuar
    if (d.reason === 'clean-exit') return; const ms = espera(quedas, Date.now()); console.log('queda', d.reason, ms); if (ms !== null) return setTimeout(() => win.isDestroyed() || win.reload(), ms); if (TEST) return;
    const { response } = await dialog.showMessageBox(win, { type: 'error', title: 'Horizonte', message: 'O jogo fechou várias vezes seguidas', detail: `Causa informada pelo Windows: ${d.reason} (${d.exitCode}).\n\nAtualize o driver da placa de vídeo e feche outros programas pesados. Se continuar, abra o jogo e escolha a qualidade Baixo em Opções.`, buttons: ['Tentar de novo', 'Fechar'], cancelId: 1 });
    if (response) app.quit(); else { quedas.length = 0; win.reload(); }
  });
  win.webContents.on('will-navigate', e => { if (!e.url.startsWith('app://horizonte/')) e.preventDefault(); }); // só o próprio jogo pode recarregar
  win.webContents.on('before-input-event', (e, i) => { if (i.type === 'keyDown' && i.key === 'F11') win.setFullScreen(!win.isFullScreen()); });
  ipcMain.handle('photo', async () => {
    const dir = path.join(app.getPath('pictures'), 'Horizonte'); fs.mkdirSync(dir, { recursive: true });
    const f = path.join(dir, `horizonte-${new Date().toISOString().replace(/[:.]/g, '-')}.png`);
    fs.writeFileSync(f, (await win.webContents.capturePage()).toPNG()); return f;
  });
  ipcMain.handle('quit', () => app.quit());
  // Atualização: o instalado baixa a nova versão sozinho do GitHub; ao reiniciar, ela substitui a antiga
  const send = d => win && !win.isDestroyed() && win.webContents.send('upd', d);
  let up = null; ipcMain.handle('upd-install', () => up?.quitAndInstall(true, true)); ipcMain.handle('upd-download', () => up?.downloadUpdate().catch(() => {})); // o motivo do erro chega pelo evento 'error'
  if (app.isPackaged && !TEST && !process.env.PORTABLE_EXECUTABLE_DIR) {
    const mark = path.join(app.getPath('userData'), 'versao.txt'), was = fs.existsSync(mark) ? fs.readFileSync(mark, 'utf8') : '';
    if (was !== app.getVersion()) { fs.rmSync(path.join(process.env.LOCALAPPDATA || '', 'horizonte-updater'), { recursive: true, force: true }); fs.writeFileSync(mark, app.getVersion()); } // instalador da versão anterior não fica ocupando espaço
    up = require('electron-updater').autoUpdater; up.autoInstallOnAppQuit = true; up.logger = null; up.autoDownload = false;
    // a 2.x é outro jogo, bem maior: só baixa se a pessoa pedir
    up.on('update-available', i => { const mb = Math.round((i.files[0]?.size || 0) / 1e6); if (i.version.split('.')[0] === app.getVersion().split('.')[0]) { send({ s: 'baixando', v: i.version, p: 0 }); up.downloadUpdate().catch(() => {}); } else send({ s: 'grande', v: i.version, mb }); });
    up.on('update-not-available', () => send({ s: 'em dia' })); up.on('download-progress', p => send({ s: 'baixando', p: Math.round(p.percent) })); up.on('update-downloaded', i => send({ s: 'pronta', v: i.version })); up.on('error', e => send({ s: 'erro', m: String(e?.message || e).split('\n')[0].slice(0, 160) }));
    win.webContents.once('did-finish-load', () => up.checkForUpdates().catch(() => {}));
  }
  if (TEST) require(process.env.HZ_DRIVE)(win, app);
  win.loadURL('app://horizonte/index.html');
});
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
app.on('window-all-closed', () => app.quit());
