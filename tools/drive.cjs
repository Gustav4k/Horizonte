// Roteiro de teste: HZ_STEPS=arquivo.json com [{js, wait, until, shot, save}]; save grava o retorno (base64) do js
const fs = require('fs'), path = require('path');
module.exports = (win, app) => {
  const steps = JSON.parse(fs.readFileSync(process.env.HZ_STEPS, 'utf8')), out = process.env.HZ_OUT, sleep = ms => new Promise(r => setTimeout(r, ms));
  if (process.env.HZ_SIZE) { const [w, h] = process.env.HZ_SIZE.split('x').map(Number); win.setContentSize(w, h); }
  win.setPosition(-5000, 0); win.showInactive();
  win.webContents.debugger.attach(); win.webContents.debugger.sendCommand('Emulation.setFocusEmulationEnabled', { enabled: true });
  const seen = {}; win.webContents.on('console-message', e => { const k = e.message.slice(0, 90); if ((seen[k] = (seen[k] || 0) + 1) > 2 || /Security Warning/.test(k)) return; if (e.level === 'error' || e.level === 'warning' || /^LOG/.test(e.message)) console.log(`[${e.level}]`, String(e.message).slice(0, 1800)); });
  win.webContents.on('render-process-gone', (e, d) => { console.log('GONE', d.reason, d.exitCode); app.exit(1); });
  win.webContents.once('did-finish-load', async () => {
    const run = js => win.webContents.executeJavaScript(`(async()=>{${js}})()`).catch(e => 'ERRO ' + e);
    if (process.env.HZ_MEM) setInterval(() => console.log('MEM', app.getAppMetrics().map(m => m.type.slice(0, 3) + ' ' + (m.memory.workingSetSize / 1024 | 0)).join(' | ')), 30000);
    for (const s of steps) {
      if (s.js) { const r = await run(s.js); if (s.save && typeof r === 'string' && !r.startsWith('ERRO')) { const f = path.join(out, s.save); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, Buffer.from(r, 'base64')); } else if (r !== undefined) console.log('>', typeof r === 'string' ? r : JSON.stringify(r)); }
      if (s.ipc) win.webContents.send('upd', s.ipc);
      if (s.until) { const t = Date.now(); let ok; while (!(ok = await run('return !!(' + s.until + ')')) || typeof ok === 'string') { if (Date.now() - t > (s.max || 40000)) { console.log('TIMEOUT', s.until, ok); break; } await sleep(200); } }
      if (s.wait) await sleep(s.wait);
      if (s.shot) { const i = await win.webContents.capturePage(); fs.writeFileSync(path.join(out, s.shot + '.png'), (s.full ? i : i.resize({ width: 1200 })).toPNG()); }
    }
    app.exit(0);
  });
};
