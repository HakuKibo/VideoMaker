// node rendre.js            → medias/animation.mp4
// node rendre.js 1.5 4 12   → une planche de contrôle
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const ici = __dirname, projet = path.dirname(ici), IPS = 30, lire = f => fs.readFileSync(path.join(ici, f));
const police = [path.join(ici, '../../../outil/polices/Montserrat-ExtraBold.ttf')].find(fs.existsSync);
const minutage = JSON.parse(fs.readFileSync(path.join(projet, 'sortie/minutage.json')));
async function page(nav) {
  const p = await nav.newPage(); p.on('pageerror', e => { console.error(e); process.exit(1); });
  await p.setContent(`<style>@font-face{font-family:Mont;src:url(data:font/ttf;base64,${fs.readFileSync(police).toString('base64')})}</style><canvas width=1080 height=1920></canvas><script>${lire('anim.js')}\n${lire('realiste.js')}</script>`);
  await p.evaluate(async m => { await document.fonts.load('50px Mont'); c = document.querySelector('canvas').getContext('2d'); M = m; }, minutage);
  return p;
}
const jpeg = (p, t) => p.evaluate(t => { image(t); return c.canvas.toDataURL('image/jpeg', 0.93).slice(23); }, t).then(b => Buffer.from(b, 'base64'));
(async () => {
  const nav = await chromium.launch(), temps = process.argv.slice(2).map(Number), tmp = fs.mkdtempSync('/tmp/anim-');
  if (temps.length) {
    const p = await page(nav);
    for (const [i, t] of temps.entries()) fs.writeFileSync(`${tmp}/${String(i).padStart(3, '0')}.jpg`, await jpeg(p, t));
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', `${tmp}/%03d.jpg`, '-vf', `scale=480:-1,crop=480:560:0:40,tile=4x${Math.ceil(temps.length / 4)}`, '-frames:v', '1', '/tmp/planche.png']);
  } else {
    const total = Math.round(minutage.duree * IPS) + 2, N = 4;
    await Promise.all([...Array(N).keys()].map(async w => {
      const p = await page(nav), ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-r', IPS, '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', `${tmp}/${w}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
      for (let i = Math.floor(total * w / N); i < Math.floor(total * (w + 1) / N); i++) if (!ff.stdin.write(await jpeg(p, i / IPS))) await new Promise(r => ff.stdin.once('drain', r));
      ff.stdin.end(); await new Promise(r => ff.on('close', r));
    }));
    fs.writeFileSync(`${tmp}/l.txt`, [...Array(N).keys()].map(w => `file '${w}.mp4'\n`).join(''));
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-i', `${tmp}/l.txt`, '-c', 'copy', path.join(projet, 'medias/animation.mp4')]);
  }
  // Chaque scène du short pointe sur son passage dans l'animation.
  if (!temps.length) { const f = path.join(projet, 'short.json'), s = JSON.parse(fs.readFileSync(f)); s.scenes.forEach((x, i) => { x.visuels = [{ fichier: 'medias/animation.mp4', debut: +(Math.round(minutage.scenes[i].debut * IPS) / IPS).toFixed(4) }]; }); fs.writeFileSync(f, JSON.stringify(s, null, 2) + '\n'); }
  fs.rmSync(tmp, { recursive: true }); await nav.close();
})();
