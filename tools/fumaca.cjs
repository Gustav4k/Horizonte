// Teste de fumaça no jogo de verdade, mudo e fora da tela: npm run fumaca
// Abre, decola em rota, pausa, derruba a internet, simula falta de WebGL e queda da tela, e mede quadros por segundo.
const path = require('path'), fs = require('fs'), os = require('os');
const sozinho = !process.env.HZ_DRIVE; // falso quando é o main.cjs que chama (HZ_DRIVE=este arquivo), como no jogo empacotado
if (sozinho) {
  Object.assign(process.env, { HZ_DRIVE: __filename, HZ_TEST: fs.mkdtempSync(path.join(os.tmpdir(), 'horizonte-')), HZ_QUEDA: '1' });
  if (process.env.CI) for (const s of ['enable-unsafe-swiftshader', 'ignore-gpu-blocklist']) require('electron').app.commandLine.appendSwitch(s); // máquina do CI não tem placa de vídeo
  setTimeout(() => { console.log('FALHOU: passou do tempo'); process.exit(1); }, process.env.CI ? 900000 : 240000).unref();
}
module.exports = (win, app) => {
  const dorme = ms => new Promise(r => setTimeout(r, ms)), lento = process.env.CI ? 8 : 1; let ruins = 0;
  const js = s => win.webContents.executeJavaScript(`(()=>{const $=i=>document.getElementById(i),g=window.game;return (${s})})()`).catch(e => 'ERRO ' + e);
  const ok = (nome, v, extra = '') => { if (!v) ruins++; console.log(v ? 'ok     ' : 'FALHOU ', nome, extra); return v; };
  const ate = async (nome, s, seg = 30) => { const fim = Date.now() + seg * 1000 * lento; let v; do { v = await js(s); if (v === true) return ok(nome, true); await dorme(250); } while (Date.now() < fim); return ok(nome, false, `esperava ${s}, veio ${v}`); };
  const tecla = c => js(`(dispatchEvent(new KeyboardEvent('keydown',{code:'${c}',key:'${c}'})),dispatchEvent(new KeyboardEvent('keyup',{code:'${c}'})),1)`);
  const rede = ligada => win.webContents.session.webRequest.onBeforeRequest({ urls: ['https://*/*'] }, ligada ? null : (d, f) => f({ cancel: true }));
  const erros = []; win.webContents.on('console-message', e => { if (e.level === 'error' && !/ERR_(BLOCKED|FAILED|ABORTED|INTERNET)|Failed to load resource/.test(e.message)) erros.push(e.message.slice(0, 200)); });
  const voar = async (de, para) => {
    await js(`($('t-voar').click(),1)`); for (const [c, v] of [['from', de], ['to', para]]) await js(`($('${c}').value='${v}',$('${c}').oninput(),$('${c}').nextElementSibling.querySelector('button').dispatchEvent(new MouseEvent('mousedown',{bubbles:true})),$('${c}').nextElementSibling.querySelector('button')?.click(),1)`);
    ok(`rota ${de} para ${para}`, await js(`$('sum').textContent.length>5`), await js(`$('sum').textContent`)); await js(`($('go').click(),1)`); return ate('o voo começa', `g.mode==='fly'`, 60);
  };
  win.setPosition(-5000, 0); win.showInactive(); win.webContents.debugger.attach(); win.webContents.debugger.sendCommand('Emulation.setFocusEmulationEnabled', { enabled: true });
  win.setContentSize(1024, 640);
  win.webContents.once('did-finish-load', async () => {
    await ate('o jogo abre', 'window.ready===1', 60); await js('window.HZ_KEEP=1');
    ok('primeira abertura mostra a aula', await js(`!$('desafios').hidden&&!$('novato').hidden`));
    await js(`($('t-desafios').focus(),$('tabs').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight'})),1)`); ok('setas trocam de aba', await js(`!$('hangar').hidden&&document.activeElement.id==='t-hangar'&&$('t-hangar').getAttribute('aria-selected')==='true'`));
    if (await voar('SDU', 'GIG')) {
      ok('som ligado', await js(`!!g.snd.x&&!g.snd.erro`), await js(`g.snd.x?.state`));
      await ate('o copiloto decola', 'g.k.agl>30&&!g.k.crashed', 90); await ate('leitor de tela recebe os instrumentos', `/altitude \\d/.test($('hudT').textContent)`, 5); console.log('        ', await js(`$('hudT').textContent`));
      await tecla('Escape'); const a = await js('[g.mode,g.k.lat,g.k.lon].join()'); await dorme(1500); ok('a pausa congela o voo', a.startsWith('pause') && a === await js('[g.mode,g.k.lat,g.k.lon].join()'), a);
      await tecla('Escape'); await dorme(1500); ok('e o voo retoma', await js(`g.mode==='fly'&&[g.mode,g.k.lat,g.k.lon].join()!=='${a}'`));
      if (!process.env.CI) for (const [w, h] of [[1024, 640], [1600, 900], [1920, 1080]]) { win.setContentSize(w, h); await dorme(5000); const n = await js(`Promise.resolve(g.tick)`), t = Date.now(); const q = await win.webContents.executeJavaScript(`new Promise(r=>{let n=0,t=performance.now();(function f(){n++;performance.now()-t<4000?requestAnimationFrame(f):r(n/4)})()})`); ok(`desempenho em ${w}x${h}`, q > 30, `${Math.round(q)} quadros/s, nitidez ${await js('Math.round(g.scale*100)')}%, ${Math.round(app.getAppMetrics().reduce((s, m) => s + m.memory.workingSetSize, 0) / 1024)} MB`); }
      win.setContentSize(1024, 640);
    }
    await tecla('Escape'); await js(`($('pOut').click(),1)`); rede(false);
    if (await voar('HND', 'KIX')) {
      await ate('sem servidor, avisa que usa o mapa de reserva', `g.w.offline&&/reserva/.test($('net').textContent)`, 45);
      await tecla('Escape'); ok('a pausa oferece tentar de novo', await js(`!$('pNet').hidden`)); await js(`($('pNetB').click(),1)`); await ate('tentar sem rede responde que não deu', `/Ainda sem resposta/.test($('pNetT').textContent)`, 20);
      rede(true); if (process.env.CI !== 'sem-rede') { await js(`($('pNetB').click(),1)`); await ate('com a rede de volta, o mapa volta', `!g.w.offline&&/voltou/.test($('pNetT').textContent)`, 25); }
    }
    ok('nenhum erro no console', !erros.length, erros.join(' | '));
    const { identifier } = await win.webContents.debugger.sendCommand('Page.enable').then(() => win.webContents.debugger.sendCommand('Page.addScriptToEvaluateOnNewDocument', { source: 'HTMLCanvasElement.prototype.getContext=()=>null' }));
    win.reload(); await dorme(500); await ate('sem WebGL, explica e oferece tentar', `/placa de vídeo/.test($('loadT').textContent)&&!$('loadB').hidden&&!$('load').hidden`, 20);
    await win.webContents.debugger.sendCommand('Page.removeScriptToEvaluateOnNewDocument', { identifier }); await js(`($('loadB').click(),1)`); await dorme(500); await ate('o botão reabre o jogo', 'window.ready===1', 60);
    win.webContents.forcefullyCrashRenderer(); await dorme(1500); await ate('a tela que cai volta sozinha', 'window.ready===1', 60);
    console.log(ruins ? `${ruins} FALHA(S)` : 'TUDO CERTO'); app.exit(ruins ? 1 : 0);
  });
};
if (sozinho) require('../main.cjs');
