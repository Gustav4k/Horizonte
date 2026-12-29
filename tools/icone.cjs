// npx electron tools/icone.cjs : desenha app/icon.png, docs/img/icone.png e, se a pasta da Unreal estiver ao lado, o Application.ico dela
const { app, BrowserWindow } = require('electron'), fs = require('fs'), path = require('path'), R = path.join(__dirname, '..'), UE = path.join(R, '..', 'HorizonteUE', 'Build', 'Windows');
app.setPath('userData', path.join(app.getPath('temp'), 'hz-icone'));
// H inclinado; a travessa é o horizonte, que sobe e vira asa. Em tamanho pequeno a letra ocupa mais o quadro
const svg = (n, mini) => `<svg xmlns="http://www.w3.org/2000/svg" width="${n}" height="${n}" viewBox="0 0 512 512"><defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#2159a8"/><stop offset="1" stop-color="#0a1c3b"/></linearGradient><linearGradient id="o" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#e2952a"/><stop offset="1" stop-color="#ffd06a"/></linearGradient><mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="512" height="512"><rect width="512" height="512" fill="#fff"/><path d="M56 334C196 320 338 268 452 138 398 300 232 392 56 334z" stroke="#000" stroke-width="${mini ? 34 : 26}" stroke-linejoin="round"/></mask></defs><rect x="${mini ? 0 : 16}" y="${mini ? 0 : 16}" width="${mini ? 512 : 480}" height="${mini ? 512 : 480}" rx="${mini ? 96 : 108}" fill="url(#f)"/><g transform="${mini ? 'translate(256 256) scale(1.22) translate(-262 -256)' : ''}"><path d="M126 408 174 104h${mini ? 78 : 70}l-48 304zM282 408 330 104h${mini ? 78 : 70}l-48 304z" fill="#f7f5ef" mask="url(#m)"/><path d="M56 334C196 320 338 268 452 138 398 300 232 392 56 334z" fill="url(#o)"/></g></svg>`;
app.whenReady().then(async () => {
  const w = new BrowserWindow({ show: false }); await w.loadURL('data:text/html,<body>');
  const png = async (n, mini) => Buffer.from((await w.webContents.executeJavaScript(`new Promise(ok=>{const i=new Image();i.onload=()=>{const c=document.createElement('canvas');c.width=c.height=${n};c.getContext('2d').drawImage(i,0,0);ok(c.toDataURL())};i.src='data:image/svg+xml,'+${JSON.stringify(encodeURIComponent(svg(n, mini)))}})`)).split(',')[1], 'base64');
  fs.writeFileSync(path.join(R, 'app', 'icon.png'), await png(512)); fs.writeFileSync(path.join(R, 'docs', 'img', 'icone.png'), await png(512));
  if (fs.existsSync(UE)) { // .ico: cabeçalho, uma entrada de 16 bytes por tamanho e os PNGs em seguida
    const T = [16, 24, 32, 48, 64, 128, 256], P = []; for (const n of T) P.push(await png(n, n <= 48)); const h = Buffer.alloc(6 + 16 * T.length); h.writeUInt16LE(1, 2); h.writeUInt16LE(T.length, 4); let o = h.length;
    T.forEach((n, i) => { const b = 6 + 16 * i; h[b] = h[b + 1] = n % 256; h.writeUInt16LE(1, b + 4); h.writeUInt16LE(32, b + 6); h.writeUInt32LE(P[i].length, b + 8); h.writeUInt32LE(o, b + 12); o += P[i].length; });
    fs.writeFileSync(path.join(UE, 'Application.ico'), Buffer.concat([h, ...P]));
  }
  app.quit();
});
