// Rendu plus réaliste : pelage dessiné poil par poil, matières et ombres. Remplace les dessins simples d'anim.js.
function alea(g) { return () => { g |= 0; g = g + 0x6D2B79F5 | 0; let t = Math.imul(g ^ g >>> 15, 1 | g); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const cacheS = {};
function sprite(cle, x, y, l, h, f, res = 2) {           // dessiné une fois, puis recopié
  let s = cacheS[cle];
  if (!s) {
    s = cacheS[cle] = document.createElement('canvas'); s.width = l * res; s.height = h * res;
    const avant = c; c = s.getContext('2d'); c.scale(res, res); c.translate(-x, -y); f(); c = avant;
  }
  c.drawImage(s, x, y, l, h);
}
const melange = (a, b, k) => a.map((v, i) => v + (b[i] - v) * clamp(k));
const rgb = (v, a = 1) => `rgba(${v.map(x => Math.round(clamp(x, 0, 255)))},${a})`;
const bosse = (x, y, cx, cy, rx, ry) => clamp(1.4 - Math.hypot((x - cx) / rx, (y - cy) / ry) * 1.2);
// chemin(p) remplit un Path2D ; motif(x, y) donne la couleur ; sens(x, y) la direction du poil.
function pelage(cle, [x, y, l, h], chemin, motif, sens, { long = 15, dens = 0.34, graine = 7 } = {}) {
  const m = 24;
  sprite(cle, x - m, y - m, l + 2 * m, h + 2 * m, () => {
    const p = new Path2D(); chemin(p); const r = alea(graine), test = document.createElement('canvas').getContext('2d');
    const lum = (a, b) => { const u = (a - x) / l * 2 - 1, v = (b - y) / h * 2 - 1; return -0.5 * v - 0.18 * u - 0.28 * Math.max(0, u * u + v * v - 0.6); };
    const col = (a, b, d) => { const k = lum(a, b) + d; return melange(motif(a, b), k > 0 ? [255, 244, 222] : [38, 18, 30], Math.abs(k) * (k > 0 ? 0.55 : 0.95)); };
    c.save(); c.clip(p);
    for (let b = y; b < y + h; b += 5) for (let a = x; a < x + l; a += 5) { c.fillStyle = rgb(col(a, b, -0.12)); c.fillRect(a, b, 5.6, 5.6); }
    c.restore(); c.lineCap = 'round';
    const n = l * h * dens;
    for (let i = 0; i < n; i++) {
      const a = x + r() * l, b = y + r() * h; if (!test.isPointInPath(p, a, b)) { r(); r(); r(); continue; }
      const an = sens(a, b) + (r() - 0.5) * 0.75, L = long * (0.55 + r() * 0.75), d = (r() - 0.5) * 0.42, ca = Math.cos(an) * L, sa = Math.sin(an) * L;
      c.strokeStyle = rgb(col(a, b, d), 0.8); c.lineWidth = 1 + (i % 3) * 0.45; c.beginPath(); c.moveTo(a, b); c.quadraticCurveTo(a + ca * 0.5 - sa * 0.12, b + sa * 0.5 + ca * 0.12, a + ca, b + sa); c.stroke();
    }
  });
}
function ombre(f, a = 0.4, flou = 22, dy = 9) { c.save(); c.shadowColor = `rgba(15,6,25,${a})`; c.shadowBlur = flou; c.shadowOffsetY = dy; f(); c.restore(); }
function solOmbre(x, y, rx, a = 0.5) { avec(x, y, () => { const g = c.createRadialGradient(0, 0, 0, 0, 0, rx); g.addColorStop(0, `rgba(12,5,20,${a})`); g.addColorStop(0.55, `rgba(12,5,20,${a * 0.6})`); g.addColorStop(1, 'rgba(12,5,20,0)'); c.fillStyle = g; c.fillRect(-rx, -rx, 2 * rx, 2 * rx); }, { sx: 1, sy: 0.17 }); }

// --- chat roux tigré
const ROUX = [232, 138, 58], RAYE = [158, 74, 24], CLAIR = [255, 236, 208];
function oreille() {
  for (const k of [-1, 1]) avec(0, 0, () => {
    pelage('oreille', [18, -122, 64, 92], p => { p.moveTo(18, -56); p.quadraticCurveTo(40, -100, 66, -121); p.quadraticCurveTo(84, -84, 80, -32); p.closePath(); }, () => melange(ROUX, RAYE, 0.25), () => -1.1, { long: 11 });
    const g = c.createLinearGradient(0, -110, 0, -40); g.addColorStop(0, '#E8A79A'); g.addColorStop(1, '#9C5148');
    forme(() => { c.moveTo(34, -58); c.quadraticCurveTo(48, -90, 63, -104); c.quadraticCurveTo(72, -78, 69, -44); c.closePath(); }, g, null);
    for (let i = 0; i < 9; i++) forme(() => { c.moveTo(36 + i * 3.4, -50); c.quadraticCurveTo(40 + i * 3, -70, 46 + i * 2.2, -84 + (i % 3) * 7); }, null, 'rgba(255,240,220,.75)', 1.8);
  }, { sx: k });
}
function oeilChat(x, regard, grand, ferme, surpris) {
  avec(x, -5, () => {
    if (ferme) { forme(() => { c.moveTo(-19, 0); c.quadraticCurveTo(0, 9, 19, 0); }, null, '#E88A3A', 4); return; }
    const contour = () => { c.moveTo(-21, 3); c.bezierCurveTo(-13, -20, 11, -22, 21, -5); c.bezierCurveTo(16, 17, -8, 20, -21, 3); };
    c.save(); c.beginPath(); contour(); c.fillStyle = '#F4F6E8'; c.fill(); c.clip();
    const ix = regard[0] * 6, iy = regard[1] * 5 - 1, g = c.createRadialGradient(ix, iy + 5, 2, ix, iy, 18);
    g.addColorStop(0, '#E6F08A'); g.addColorStop(0.55, '#8DBB4C'); g.addColorStop(1, '#31591F');
    forme(rond(ix, iy, 17.5), g, '#1E3212', 2);
    for (let i = 0; i < 20; i++) avec(ix, iy, () => forme(ligne([7, 0], [15, 0]), null, 'rgba(240,255,180,.28)', 1), { r: i * 0.314 });
    forme(rond(ix, iy, surpris ? 10.5 : 7, surpris ? 12 : 13), '#0B0A10', null);
    forme(rond(ix + 5, iy - 7, 4.6), '#fff', null); forme(rond(ix - 5, iy + 6, 2.2), 'rgba(255,255,255,.7)', null);
    const o = c.createLinearGradient(0, -20, 0, 2); o.addColorStop(0, 'rgba(10,5,15,.6)'); o.addColorStop(1, 'rgba(10,5,15,0)'); c.fillStyle = o; c.fillRect(-25, -25, 50, 27);
    c.restore(); forme(contour, null, '#1A0E12', 4);
  }, { s: grand * 1.06, sx: undefined });
}
teteChat = function (t, { regard = [0.6, 0], bouche = 'sourire', grand = 1, masque = true } = {}) {
  const ferme = (t % 3.1) < 0.12;
  oreille();
  pelage('tete', [-90, -78, 180, 152], p => { p.moveTo(0, -76); p.bezierCurveTo(52, -78, 82, -42, 84, -4); p.bezierCurveTo(90, 28, 70, 46, 46, 56); p.bezierCurveTo(30, 74, -30, 74, -46, 56); p.bezierCurveTo(-70, 46, -90, 28, -84, -4); p.bezierCurveTo(-82, -42, -52, -78, 0, -76); },
    (x, y) => {
      const ax = Math.abs(x); let v = ROUX;
      if (y < -22) v = melange(v, RAYE, (Math.sin(ax * 0.3 + 1.3 + (y + 50) * 0.02) > 0.45 && ax < 50 ? 0.85 : 0));
      if (ax > 48 && y > -5) v = melange(v, RAYE, Math.sin(y * 0.27 + ax * 0.06) > 0.45 ? 0.75 : 0);
      return melange(v, CLAIR, Math.max(bosse(x, y, 17, 36, 30, 22), bosse(x, y, -17, 36, 30, 22), bosse(x, y, 0, 58, 36, 18)) * 1.3);
    }, (x, y) => y < -25 && Math.abs(x) < 35 ? -1.57 + x * 0.012 : Math.atan2(y - 12, x), { long: 13, dens: 0.5 });
  if (masque) ombre(() => sprite('masque', -125, -50, 230, 90, () => {
    forme(() => { c.moveTo(-78, -22); c.bezierCurveTo(-105, -30, -112, -8, -120, 8); c.lineTo(-104, 9); c.lineTo(-112, 30); c.bezierCurveTo(-98, 22, -90, 8, -80, 0); }, '#15131C', null);
    const g = c.createLinearGradient(0, -36, 0, 28); g.addColorStop(0, '#3C3849'); g.addColorStop(0.4, '#211E2B'); g.addColorStop(1, '#0D0B13');
    forme(() => { c.moveTo(-86, -26); c.quadraticCurveTo(0, -46, 86, -26); c.lineTo(86, 12); c.quadraticCurveTo(46, 32, 0, 11); c.quadraticCurveTo(-46, 32, -86, 12); c.closePath(); }, g, null);
    for (const k of [-1, 1]) for (let i = 0; i < 4; i++) forme(() => { c.moveTo(k * 85, -18 + i * 9); c.quadraticCurveTo(k * 72, -15 + i * 7, k * 62, -11 + i * 6); }, null, 'rgba(255,255,255,.09)', 2.5);
  }), 0.45, 10, 4);
  for (const k of [-1, 1]) avec(0, 0, () => oeilChat(36, [regard[0] * k, regard[1]], grand, ferme, bouche === 'o'), { sx: k });
  const g = c.createLinearGradient(0, 16, 0, 32); g.addColorStop(0, '#F2A39B'); g.addColorStop(1, '#B85A5C');
  const y = 31;
  if (bouche === 'o') { forme(rond(0, 51, 12, 14), '#4A1320', '#2A0A12', 2.5); forme(rond(0, 58, 8, 6), '#D9707A', null); }
  const b = { sourire: 9, o: 5, plat: 3, triste: -6 }[bouche];
  forme(() => { c.moveTo(0, y - 2); c.lineTo(0, y + 7); for (const k of [-1, 1]) { c.moveTo(0, y + 7); c.quadraticCurveTo(k * 11, y + 7 + b, k * 23, y + 7 - (b > 0 ? b * 0.5 : b * 1.4)); } }, null, '#5B2A22', 3.4);
  forme(() => { c.moveTo(-12, 18); c.quadraticCurveTo(0, 13, 12, 18); c.quadraticCurveTo(9, 28, 0, 31); c.quadraticCurveTo(-9, 28, -12, 18); }, g, '#8A4040', 1.5); forme(rond(-3, 19, 4, 1.8), 'rgba(255,255,255,.55)', null);
  for (const k of [-1, 1]) for (let i = 0; i < 4; i++) { forme(rond(k * (19 + i * 4), 34 + (i % 2) * 7, 1.4), '#7A4A32', null); forme(() => { c.moveTo(k * (20 + i * 3), 34 + i * 3); c.quadraticCurveTo(k * 62, 24 + i * 9 + Math.sin(t * 2) * 2, k * 112, 20 + i * 15); }, null, 'rgba(255,255,255,.8)', 1.5); }
};
const poilPatte = loin => (x, y) => melange(melange(ROUX, RAYE, Math.sin(y * 0.3) > 0.55 && y < 70 ? 0.7 : 0), loin ? [60, 25, 20] : CLAIR, loin ? 0.38 : y > 78 ? 0.95 : 0);
patte = function (x, y, x2, y2, l = 31, loin = false) {
  const L = Math.hypot(x2 - x, y2 - y);
  avec(x, y, () => pelage('patte' + loin, [-26, -14, 52, 122], p => { p.moveTo(-24, -4); p.bezierCurveTo(-27, 40, -12, 66, -14, 104); p.lineTo(14, 104); p.bezierCurveTo(13, 66, 27, 40, 24, -4); p.quadraticCurveTo(0, -18, -24, -4); }, poilPatte(loin), () => 1.57, { long: 12, dens: 0.55 }), { r: Math.atan2(y2 - y, x2 - x) - 1.571, sx: l / 31, sy: L / 100 });
  avec(x2 + 5, y2 + 2, () => { pelage('pied' + loin, [-21, -15, 48, 32], p => p.ellipse(3, 1, 23, 15, 0, 0, 7), () => loin ? [165, 125, 100] : CLAIR, () => 0.2, { long: 8, dens: 0.7 }); for (const k of [8, 17]) forme(ligne([k, 5], [k + 2, 13]), null, 'rgba(90,50,30,.6)', 2); }, { s: l / 31 });
};
function touffe(t, pts, r0, r1, motif, graine) {       // queue : poils le long d'une courbe
  const r = alea(graine), B = (k, i) => (1 - k) ** 3 * pts[0][i] + 3 * (1 - k) ** 2 * k * pts[1][i] + 3 * (1 - k) * k * k * pts[2][i] + k ** 3 * pts[3][i];
  for (let i = 0; i <= 40; i++) { const k = i / 40; forme(rond(B(k, 0), B(k, 1), lerp(r0, r1, k) * 0.92), rgb(melange(motif(k), [38, 18, 30], 0.3)), null); }
  c.lineCap = 'round';
  for (let i = 0; i < 620; i++) { const k = r(), x = B(k, 0), y = B(k, 1), d = 0.01, an = Math.atan2(B(k + d, 1) - y, B(k + d, 0) - x), u = r() * 2 - 1, R = lerp(r0, r1, k), px = x - Math.sin(an) * u * R, py = y + Math.cos(an) * u * R, q = an + u * 0.6 + (r() - 0.5) * 0.5, L = 10 + r() * 9, lu = -u * 0.28 * Math.sign(Math.cos(an) || 1) + (r() - 0.5) * 0.4; c.strokeStyle = rgb(melange(motif(k), lu > 0 ? [255, 240, 215] : [38, 18, 30], Math.abs(lu))); c.lineWidth = 1.7; c.beginPath(); c.moveTo(px, py); c.lineTo(px + Math.cos(q) * L, py + Math.sin(q) * L); c.stroke(); }
}
queue = function (t, x, y) { const f = Math.sin(t * 4) * 22; touffe(t, [[x, y], [x - 85, y + 5], [x - 105 + f, y - 75], [x - 62 + f, y - 140]], 17, 13, k => Math.sin(k * 34) > 0.3 || k > 0.9 ? melange(ROUX, RAYE, 0.8) : ROUX, 11); };
chat = function (t, x, y, o = {}) {
  const { pose = 'debout', s = 1, sens = 1, r = 0, marche = 0 } = o;
  if (pose !== 'saut') solOmbre(x - 5 * sens, y + 2, 165 * s);
  avec(x, y, () => {
    if (pose === 'assis') {
      queue(t, -50, -28);
      pelage('assis', [-84, -176, 166, 178], p => { p.moveTo(-76, -6); p.bezierCurveTo(-98, -80, -52, -172, 4, -174); p.bezierCurveTo(56, -170, 84, -80, 72, -6); p.quadraticCurveTo(0, 8, -76, -6); },
        (X, Y) => melange(melange(ROUX, RAYE, X < -22 && Math.sin(Y * 0.17 + X * 0.05) > 0.4 ? 0.75 : 0), CLAIR, bosse(X, Y, 14, -95, 42, 75) * 1.2), (X, Y) => 1.57 - X * 0.006, { long: 18, dens: 0.42 });
      patte(-6, -78, -6, -14, 26, true);
      ombre(() => pelage('cuisse', [-88, -84, 92, 84], p => p.ellipse(-42, -40, 42, 39, 0.3, 0, 7), (X, Y) => melange(ROUX, RAYE, Math.sin(Y * 0.2 - X * 0.08) > 0.5 ? 0.7 : 0), (X, Y) => 1.1, { long: 14, dens: 0.45 }), 0.3, 12, 3);
      patte(32, -84, 32, -14, 27);
      ombre(() => avec(5, -212 + Math.sin(t * 3) * 3, () => teteChat(t, o)));
      return;
    }
    const saut = pose === 'saut', ph = marche * 9, a = saut ? 0 : Math.abs(Math.sin(ph)) * 6;
    const jambe = (x0, d, loin) => saut ? patte(x0, -84, x0 + (x0 > 0 ? 66 : -62), -46, 29, loin) : patte(x0, -92, x0 + Math.sin(ph + d) * 30 * (marche ? 1 : 0), -14, 29, loin);
    queue(t, -95, -118 - a); jambe(-60, 0, true); jambe(68, 2, true);
    avec(0, -a, () => pelage('corps', [-120, -172, 244, 124], p => { p.moveTo(-112, -125); p.bezierCurveTo(-98, -166, -40, -160, 10, -156); p.bezierCurveTo(50, -162, 92, -182, 116, -150); p.bezierCurveTo(128, -110, 104, -62, 66, -58); p.bezierCurveTo(30, -66, -20, -72, -48, -62); p.bezierCurveTo(-98, -46, -126, -84, -112, -125); },
      (X, Y) => melange(melange(ROUX, RAYE, Y < -76 && Math.sin(X * 0.17 + Math.sin(Y * 0.06) * 1.3) > 0.45 ? 0.8 : 0), CLAIR, Math.max(bosse(X, Y, 15, -58, 95, 17), bosse(X, Y, 108, -98, 28, 42))), (X, Y) => 2.75 - (Y + 110) * 0.008, { long: 17, dens: 0.45 }));
    jambe(-86, 3.1); jambe(44, 5.2);
    ombre(() => avec(104, -196 - a, () => teteChat(t, o), { r: saut ? -0.15 : 0 }));
  }, { sx: s * sens, sy: s, r });
};

// --- beagle
const BRUN = [176, 104, 52], NOIR = [58, 42, 42], BLANC = [246, 238, 226];
chien = function (t, x, y, { etat = 'dort', s = 1, sens = 1, creme = false } = {}) {
  solOmbre(x, y + 2, 265 * s, 0.55);
  avec(x, y, () => {
    const dort = etat === 'dort', b = Math.sin(t * 2.2) * (dort ? 0.03 : 0.01), f = dort ? 0 : Math.sin(t * 16) * 26;
    touffe(t, [[168, -45], [215, -45], [245, -60 + f], [232, -118 + f]], 15, 9, k => k > 0.72 ? BLANC : NOIR, 5);
    avec(0, 0, () => pelage('chien', [-150, -152, 350, 152], p => { p.moveTo(-132, -2); p.bezierCurveTo(-165, -95, -95, -142, -20, -138); p.bezierCurveTo(60, -152, 185, -140, 196, -45); p.quadraticCurveTo(198, -2, 160, -2); p.closePath(); },
      (X, Y) => melange(melange(BRUN, NOIR, bosse(X, Y, 45, -125, 130, 62) * 2), BLANC, Math.max(bosse(X, Y, -112, -45, 48, 62), bosse(X, Y, 20, 2, 150, 32)) * 1.5), (X, Y) => 0.35 + (Y + 70) * 0.004, { long: 16, dens: 0.4 }), { sy: 1 + b });
    ombre(() => pelage('hanche', [58, -112, 132, 112], p => p.ellipse(124, -55, 64, 54, 0.2, 0, 7), (X, Y) => melange(BRUN, NOIR, bosse(X, Y, 120, -115, 80, 40) * 1.2), () => 1, { long: 15, dens: 0.45 }), 0.35, 14, 3);
    const pied = (X, l) => ombre(() => avec(X, 0, () => { pelage('pc' + l, [0, -36, l, 36], p => p.roundRect(2, -34, l - 4, 33, 16), () => BLANC, () => 3.1, { long: 10, dens: 0.55 }); for (const k of [12, 22]) forme(ligne([k, -19], [k - 7, -12]), null, 'rgba(90,60,45,.55)', 2.5); }), 0.3, 10, 3);
    pied(85, 105); pied(-222, 125);
    ombre(() => avec(-150, dort ? -70 + b * 60 : -160, () => {
      if (!dort) {
        pelage('cou', [0, 0, 110, 120], p => { p.moveTo(5, 10); p.lineTo(88, 5); p.bezierCurveTo(95, 50, 105, 80, 108, 118); p.lineTo(18, 118); p.closePath(); }, (X, Y) => melange(BRUN, BLANC, bosse(X, Y, 18, 80, 40, 80) * 1.4), () => 1.4);
        const m = etat === 'mange' ? 8 + Math.abs(Math.sin(t * 13)) * 18 : 20;
        forme(() => { c.moveTo(-112, 26); c.quadraticCurveTo(-96, 36 + m * 1.6, -30, 46); c.lineTo(-30, 20); c.closePath(); }, '#4A1320', '#2A0A12', 3); forme(rond(-76, 33 + m * 0.5, 26, 6 + m * 0.2, 0.1), '#D9707A', null);
      }
      pelage('tetechien', [-132, -72, 222, 132], p => { p.moveTo(86, -30); p.bezierCurveTo(70, -72, -8, -80, -36, -42); p.bezierCurveTo(-58, -28, -92, -28, -118, -18); p.bezierCurveTo(-134, -8, -132, 22, -112, 32); p.bezierCurveTo(-80, 44, -50, 40, -30, 50); p.bezierCurveTo(10, 66, 88, 62, 88, 30); p.closePath(); },
        (X, Y) => melange(BRUN, BLANC, Math.max(clamp((-46 - X) / 20), bosse(X, Y, -30, 46, 60, 20)) * 1.2), (X, Y) => X < -50 ? 0.15 + Y * 0.01 : 0.35 + Y * 0.012, { long: 12, dens: 0.55 });
      const g = c.createRadialGradient(-124, -16, 1, -120, -8, 19); g.addColorStop(0, '#8B8088'); g.addColorStop(0.4, '#2C2529'); g.addColorStop(1, '#0E0B0D');
      forme(rond(-121, -7, 17, 14, 0.2), g, null); forme(rond(-128, -3, 4, 3), '#000', null);
      if (dort) { forme(() => { c.moveTo(-46, -14); c.quadraticCurveTo(-30, -3, -12, -15); }, null, '#2A1712', 5); forme(() => { c.moveTo(-112, 16); c.quadraticCurveTo(-82, 32, -48, 20); }, null, '#4A2C22', 3.5); }
      else { forme(rond(-30, -19, 17, 16), '#F3EEE6', '#22120E', 4); const q = c.createRadialGradient(-33, -18, 2, -34, -20, 12); q.addColorStop(0, '#9A5A28'); q.addColorStop(1, '#3A1C0C'); forme(rond(-34, -20, 12), q, null); forme(rond(-34, -20, 6.5), '#0A0607', null); forme(rond(-30, -25, 3.6), '#fff', null); }
      if (creme) for (const [X, Y, R, k] of [[-116, 15, 14, '#FFF8EE'], [-98, 27, 13, '#FFB3C7'], [-70, 32, 12, '#FFF8EE'], [-86, 18, 8, '#FFF8EE']]) { const q = c.createRadialGradient(X - 4, Y - 5, 1, X, Y, R); q.addColorStop(0, '#fff'); q.addColorStop(1, k); ombre(() => forme(rond(X, Y, R, R * 0.8), q, null), 0.3, 6, 3); }
      ombre(() => pelage('orchien', [14, -62, 92, 140], p => { p.moveTo(22, -56); p.bezierCurveTo(75, -68, 112, 0, 92, 58); p.bezierCurveTo(78, 86, 46, 76, 36, 44); p.bezierCurveTo(28, 14, 14, -10, 22, -56); }, (X, Y) => melange(BRUN, [96, 50, 26], 0.55 + Y * 0.004), () => 1.35, { long: 15, dens: 0.5 }), 0.4, 12, 4);
    }, { r: dort ? 0 : Math.sin(t * 7) * 0.03 }), 0.4, 18, 6);
    if (dort) for (let i = 0; i < 3; i++) { const k = (t * 0.5 + i / 3) % 1; avec(-190 + k * 70, -165 - k * 150, () => texte('Z', 0, 0, 50, CREME, { contour: 9 }), { s: 0.5 + k * 0.7, a: Math.sin(k * 3.14) }); }
  }, { sx: s * sens, sy: s });
};

// --- matières
function degrade(x, y, x2, y2, ...cs) { const g = c.createLinearGradient(x, y, x2, y2); cs.forEach((k, i) => g.addColorStop(i / (cs.length - 1), k)); return g; }
gateau = function (x, y, { s = 1, r = 0, halo = 0, t = 0 } = {}) {
  avec(x, y, () => {
    if (halo) avec(0, -70, () => { const g = c.createRadialGradient(0, 0, 40, 0, 0, 230); g.addColorStop(0, 'rgba(255,214,120,.75)'); g.addColorStop(1, 'rgba(255,214,120,0)'); c.fillStyle = g; c.fillRect(-230, -230, 460, 460); for (let i = 0; i < 10; i++) avec(0, 0, () => forme(ligne([135, -7], [205, 0], [135, 7]), 'rgba(255,225,140,.8)', null), { r: i * 0.628 + t * 0.5 }); }, { a: halo });
    sprite('gateau', -125, -190, 250, 200, () => {
      forme(rond(0, -2, 112, 11), degrade(-112, 0, 112, 0, '#B9C0CC', '#FFFFFF', '#AEB6C4'), null); forme(rond(0, -5, 92, 7), 'rgba(40,20,40,.28)', null);
      c.save(); c.beginPath(); c.roundRect(-82, -98, 164, 92, 10); c.clip(); c.fillStyle = degrade(-82, 0, 82, 0, '#C98B45', '#F6CE85', '#F2C478', '#B57436'); c.fillRect(-82, -98, 164, 92);
      const a = alea(4); for (let i = 0; i < 330; i++) forme(rond(-82 + a() * 164, -98 + a() * 92, 1 + a() * 2), a() > 0.5 ? 'rgba(130,75,25,.28)' : 'rgba(255,240,200,.35)', null);
      c.fillStyle = '#FFF6EA'; c.fillRect(-82, -58, 164, 13); c.fillStyle = degrade(-82, 0, 82, 0, '#A32740', '#E5536B', '#9C2239'); c.fillRect(-82, -46, 164, 9); c.restore();
      ombre(() => forme(() => { c.moveTo(-88, -102); c.bezierCurveTo(-80, -124, 80, -124, 88, -102); c.lineTo(87, -84); const d = [20, 9, 26, 12, 22, 8]; for (let i = 0; i < 6; i++) { const X = 87 - i * 29; c.bezierCurveTo(X, -84 + d[i] * 1.4, X - 29, -84 + d[i] * 1.4, X - 29, -84); } c.closePath(); }, degrade(-88, -120, 70, -60, '#FFD3DF', '#F98FAF', '#D95F87'), null), 0.35, 8, 4);
      forme(rond(-28, -107, 36, 5, -0.06), 'rgba(255,255,255,.55)', null);
      for (const X of [-58, -32, 32, 58]) { const g = c.createRadialGradient(X - 4, -119, 1, X, -114, 14); g.addColorStop(0, '#fff'); g.addColorStop(1, '#E9D8CF'); forme(() => { c.moveTo(X - 15, -106); c.quadraticCurveTo(X - 11, -124, X, -131); c.quadraticCurveTo(X + 11, -124, X + 15, -106); c.closePath(); }, g, null); }
      const g = c.createRadialGradient(-7, -139, 2, 0, -130, 22); g.addColorStop(0, '#FFB0A8'); g.addColorStop(0.3, '#E0283C'); g.addColorStop(1, '#7A0A1C'); forme(rond(0, -130, 20), g, null); forme(rond(-7, -138, 5, 3.5, -0.6), 'rgba(255,255,255,.85)', null); forme(() => { c.moveTo(2, -147); c.quadraticCurveTo(8, -172, 26, -178); }, null, '#4F6B2A', 4);
    }, 2.5);
  }, { s, r });
};
function bois(cle, x, y, l, h, r = 8, sombre = 0) {
  sprite(`bois${cle}`, x - 2, y - 2, l + 4, h + 4, () => {
    c.save(); c.beginPath(); c.roundRect(x, y, l, h, r); c.clip(); const v = l < h;
    c.fillStyle = v ? degrade(x, 0, x + l, 0, '#C98953', '#A3643A', '#6E3E22') : degrade(0, y, 0, y + h, '#D99A62', '#B3713F', '#7D4727'); c.fillRect(x, y, l, h);
    const a = alea(x * 7 + y + l); for (let i = 0; i < (v ? l : h) / 2.6; i++) { const k = a() * (v ? l : h), d = a() * 7; forme(() => { if (v) { c.moveTo(x + k, y); c.bezierCurveTo(x + k + d, y + h * 0.3, x + k - d, y + h * 0.7, x + k, y + h); } else { c.moveTo(x, y + k); c.bezierCurveTo(x + l * 0.3, y + k + d, x + l * 0.7, y + k - d, x + l, y + k); } }, null, `rgba(70,32,12,${0.1 + a() * 0.25})`, 0.8 + a() * 1.8); }
    if (sombre) { c.fillStyle = `rgba(20,8,20,${sombre})`; c.fillRect(x, y, l, h); }
    forme(ligne([x, y + 1.5], [x + l, y + 1.5]), null, 'rgba(255,225,180,.45)', 3); c.restore();
  });
}
cuisine = function (t, { gris = 0 } = {}) {
  sprite('cuisine' + gris, -400, -400, 1880, 2400, () => {
    c.fillStyle = degrade(0, -200, 0, SOL, '#223B68', '#4B6F9E'); c.fillRect(-400, -400, 1880, 1500); const a = alea(9);
    for (let y = -400; y < SOL - 80; y += 92) for (let x = -400 - ((y + 400) / 92 % 2) * 92; x < 1480; x += 184) { const k = a() * 0.09; forme(boite(x + 3, y + 3, 178, 86, 7), degrade(0, y, 0, y + 92, `rgba(190,215,245,${0.13 + k})`, `rgba(140,170,215,${0.04 + k})`), null); forme(ligne([x + 9, y + 6], [x + 174, y + 6]), null, 'rgba(255,255,255,.13)', 2.5); forme(ligne([x + 6, y + 90], [x + 180, y + 90]), null, 'rgba(8,12,35,.3)', 3); }
    ombre(() => forme(boite(76, 166, 318, 318, 12), degrade(76, 166, 394, 484, '#F7F0E2', '#B9AC98'), null), 0.5, 26, 12);
    c.save(); c.beginPath(); c.rect(102, 192, 266, 266); c.clip(); c.fillStyle = degrade(0, 190, 0, 460, '#080F2C', '#24396F'); c.fillRect(100, 190, 270, 270);
    for (let i = 0; i < 45; i++) forme(rond(102 + a() * 266, 192 + a() * 266, 0.7 + a() * 1.8), `rgba(255,255,255,${0.3 + a() * 0.7})`, null);
    let g = c.createRadialGradient(285, 290, 20, 285, 290, 170); g.addColorStop(0, 'rgba(255,245,205,.55)'); g.addColorStop(1, 'rgba(255,245,205,0)'); c.fillStyle = g; c.fillRect(100, 190, 270, 270);
    g = c.createRadialGradient(272, 276, 5, 285, 290, 50); g.addColorStop(0, '#FFFDF0'); g.addColorStop(1, '#E3D6A8'); forme(rond(285, 290, 46), g, null); for (const [x, y, r] of [[270, 280, 9], [300, 300, 12], [290, 268, 6], [275, 311, 7]]) forme(rond(x, y, r), 'rgba(160,145,105,.35)', null);
    c.restore(); c.fillStyle = '#E9DFCE'; c.fillRect(229, 190, 12, 270); c.fillRect(100, 319, 270, 12);
    forme(ligne([110, 480], [390, 480], [1000, SOL - 80], [520, SOL - 80]), 'rgba(205,225,255,.07)', null);
    c.fillStyle = degrade(0, SOL - 84, 0, SOL - 52, '#F2E8D8', '#A99C88'); c.fillRect(-400, SOL - 84, 1880, 32);
    c.fillStyle = '#1C0F0C'; c.fillRect(-400, SOL - 52, 1880, 1400);
    for (let i = 0; i < 9; i++) { const y = SOL - 52 + i * 105; for (let j = -1; j < 5; j++) bois(`sol${i}-${j}`, -400 + j * 470 + (i % 2) * 210, y, 467, 102, 2, 0.28 + a() * 0.14); }
    c.fillStyle = degrade(0, SOL - 52, 0, SOL + 60, 'rgba(10,5,20,.5)', 'rgba(10,5,20,0)'); c.fillRect(-400, SOL - 52, 1880, 112);
    g = c.createRadialGradient(540, 760, 450, 540, 760, 1250); g.addColorStop(0, 'rgba(8,5,25,0)'); g.addColorStop(1, 'rgba(8,5,25,.6)'); c.fillStyle = g; c.fillRect(-400, -400, 1880, 2400);
    if (gris) { c.globalCompositeOperation = 'saturation'; c.fillStyle = '#808080'; c.fillRect(-400, -400, 1880, 2400); c.globalCompositeOperation = 'source-over'; c.fillStyle = 'rgba(150,155,170,.3)'; c.fillRect(-400, -400, 1880, 2400); }
  }, 1.4);
};
table = function () { solOmbre(905, SOL + 2, 210, 0.45); for (const x of [790, 985]) bois('pied' + x, x, TABLE + 10, 28, SOL - TABLE - 10, 5); ombre(() => bois('table', 735, TABLE, 340, 34, 9), 0.5, 18, 12); };
etagere = function ({ r = 0, dy = 0, fissure = 0 } = {}) {
  avec(120, 640 + dy, () => {
    if (!dy) for (const x of [55, 445]) { bois('eq' + x, x, 30, 18, 72, 4, 0.25); }
    ombre(() => bois('etagere', 0, 0, 530, 34, 7), 0.5, 20, 16);
    if (fissure) { forme(ligne([300, 1], [318, 12], [304, 20], [322 + fissure * 8, 33]), null, '#1E0D08', 3 + fissure * 7); forme(ligne([304, 2], [322, 12], [309, 20]), null, 'rgba(255,214,160,.7)', 2); }
  }, { r });
};
caisses = function () {
  solOmbre(70, SOL + 2, 190, 0.5);
  for (const [n, x, y, l, h] of [['a', -30, SOL - 150, 190, 150], ['b', -20, SOL - 285, 140, 135]]) { ombre(() => { for (let i = 0; i < 3; i++) bois(`c${n}${i}`, x, y + i * h / 3, l, h / 3 - 3, 3, 0.1); }, 0.35, 14, 6); for (const X of [x, x + l - 22]) bois(`m${n}${X}`, X, y, 22, h, 3); for (const X of [x + 11, x + l - 11]) for (const Y of [y + 14, y + h - 16]) forme(rond(X, Y, 3.5), '#3B3030', null); }
};
