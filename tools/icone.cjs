// npx electron tools/icone.cjs : desenha app/icon.png
const { app, BrowserWindow } = require('electron'), fs = require('fs'), path = require('path');
app.setPath('userData', path.join(app.getPath('temp'), 'hz-icone'));
app.whenReady().then(async () => {
  const w = new BrowserWindow({ show: false }); await w.loadURL('data:text/html,<canvas id=c width=512 height=512>');
  const u = await w.webContents.executeJavaScript(`(()=>{const v=document.getElementById('c'),c=v.getContext('2d');c.beginPath();c.roundRect(16,16,480,480,104);c.clip();
  let g=c.createLinearGradient(0,0,0,330);g.addColorStop(0,'#0d3350');g.addColorStop(.6,'#3f7fa0');g.addColorStop(1,'#ffc08a');c.fillStyle=g;c.fillRect(0,0,512,512);
  c.fillStyle='#ff8f45';c.beginPath();c.arc(256,330,104,0,7);c.fill();g=c.createLinearGradient(0,330,0,512);g.addColorStop(0,'#14485c');g.addColorStop(1,'#071921');c.fillStyle=g;c.fillRect(0,330,512,182);
  c.fillStyle='rgba(255,143,69,.75)';[[200,346,9],[150,372,8],[100,400,7],[56,430,6]].forEach(([a,y,h])=>c.fillRect(256-a/2,y,a,h));
  c.translate(256,214);c.rotate(.62);c.scale(13.5,13.5);c.fillStyle='#f6f8f7';c.beginPath();for(const [a,b] of [[0,-13],[1.5,-9],[1.7,-3.5],[12,3],[12,5.2],[1.7,2.4],[1.2,8.4],[4.6,11],[4.6,12.5],[0,11.4],[-4.6,12.5],[-4.6,11],[-1.2,8.4],[-1.7,2.4],[-12,5.2],[-12,3],[-1.7,-3.5],[-1.5,-9]])c.lineTo(a,b);c.closePath();c.fill();return v.toDataURL()})()`);
  fs.writeFileSync(path.join(__dirname, '..', 'app', 'icon.png'), Buffer.from(u.split(',')[1], 'base64')); app.quit();
});
