const fs = require('fs'), path = require('path');
module.exports = (win, app) => {
  const { BrowserWindow } = require('electron'), out = path.join(__dirname, '..', 'fotos'); win.setPosition(-5000, 0); win.showInactive();
  win.webContents.on('console-message', e => { if (e.level === 'error') console.log(e.message.slice(0, 600)); });
  win.webContents.once('did-finish-load', async () => { try {
    const h = await win.webContents.executeJavaScript('(async()=>{while(!window.ok)await new Promise(r=>setTimeout(r,200));return album()})()'), tmp = path.join(app.getPath('userData'), 'album.html'); fs.writeFileSync(tmp, h);
    const w = new BrowserWindow({ show: false }); await w.loadFile(tmp); fs.writeFileSync(path.join(out, 'avioes.pdf'), await w.webContents.printToPDF({ printBackground: true, preferCSSPageSize: true })); if (process.env.HZ_OUT) { w.setContentSize(1588, 1123); w.setPosition(-5000, 0); w.showInactive(); await w.webContents.insertCSS('@media screen{body{display:flex;flex-wrap:wrap;width:1588px}section{width:794px;height:1123px!important}}'); for (let i = 0; i < 6; i++) { await w.webContents.executeJavaScript(`scrollTo(0,${i * 1123});new Promise(r=>setTimeout(r,500))`); fs.writeFileSync(path.join(process.env.HZ_OUT, 'alb' + i + '.png'), (await w.webContents.capturePage()).toPNG()); } } fs.unlinkSync(tmp); console.log('ok', (h.match(/<article>/g) || []).length); } catch (e) { console.log('ERRO', e); } app.exit(0); });
};
