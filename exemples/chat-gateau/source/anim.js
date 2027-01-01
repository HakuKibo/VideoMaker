// Dessin animé du short, calé sur les mots de la voix (minutage.json). Aucune image externe.
const W = 1080, H = 1920, ENCRE = '#1B1530', JAUNE = '#FFC53D', ROUGE = '#FF4D5E', VERT = '#3DDC97', CREME = '#FFF4E0';
let c, M;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, k) => a + (b - a) * k;
const doux = k => { k = clamp(k); return k * k * (3 - 2 * k); };
const P = (t, a, d) => doux((t - a) / d);                    // progression douce
const pop = (t, a) => { const k = clamp((t - a) / 0.32); return k <= 0 ? 0 : 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2; };
const nu = s => s.normalize('NFD').replace(/[^a-zA-Z0-9]/g, '').toLowerCase();
function Q(scene, mot, n = 0) {                              // instant où un mot est dit
  const l = M.scenes[scene - 1].mots.filter(m => nu(m.mot) === nu(mot));
  if (!l[n]) throw new Error(`mot absent : scène ${scene}, ${mot}`);
  return l[n].debut;
}
const S = n => M.scenes[n - 1].debut;

// --- outils de dessin
function avec(x, y, f, { s = 1, sx = s, sy = s, r = 0, a = 1 } = {}) {
  if (!sx || !sy || a <= 0) return;
  c.save(); c.translate(x, y); c.rotate(r); c.scale(sx, sy); c.globalAlpha *= a; f(); c.restore();
}
function forme(chemin, fond, trait = ENCRE, ep = 9) {
  c.beginPath(); chemin(); c.lineJoin = c.lineCap = 'round';
  if (fond) { c.fillStyle = fond; c.fill(); }
  if (trait) { c.strokeStyle = trait; c.lineWidth = ep; c.stroke(); }
}
const rond = (x, y, rx, ry = rx, r = 0) => () => c.ellipse(x, y, rx, ry, r, 0, 7);
const boite = (x, y, l, h, r = 20) => () => c.roundRect(x, y, l, h, r);
const ligne = (...p) => () => p.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
function texte(s, x, y, taille, couleur = '#fff', { contour = 0, align = 'center' } = {}) {
  c.font = `${taille}px Mont`; c.textAlign = align; c.textBaseline = 'middle'; c.lineJoin = 'round';
  if (contour) { c.strokeStyle = ENCRE; c.lineWidth = contour; c.strokeText(s, x, y); }
  c.fillStyle = couleur; c.fillText(s, x, y);
}
function pastille(s, x, y, couleur, ech, r = -0.05, taille = 96) {
  avec(x, y, () => {
    c.font = `${taille}px Mont`; const l = c.measureText(s).width + taille * 0.9, h = taille * 1.55;
    forme(boite(-l / 2, -h / 2 + 12, l, h, h * 0.3), ENCRE, null);
    forme(boite(-l / 2, -h / 2, l, h, h * 0.3), couleur, ENCRE, 9);
    texte(s, 0, 4, taille, couleur === JAUNE || couleur === VERT || couleur === CREME ? ENCRE : '#fff');
  }, { s: ech, r });
}
function fond(a = '#3B2A78', b = '#1D1646') {
  const g = c.createRadialGradient(540, 700, 100, 540, 800, 1300); g.addColorStop(0, a); g.addColorStop(1, b);
  c.fillStyle = g; c.fillRect(0, 0, W, H);
}

// --- personnages : pieds en (0,0), tournés vers la droite
const POIL = '#FF9A3C', POIL2 = '#FFD9A0';
let teteChat = function (t, { regard = [0.6, 0], bouche = 'sourire', grand = 1, masque = true } = {}) {
  const cligne = (t % 3.1) < 0.12 ? 0.1 : 1;
  for (const k of [-1, 1]) {
    forme(ligne([k * 72, -28], [k * 66, -104], [k * 16, -66]), POIL);
    forme(ligne([k * 59, -50], [k * 57, -82], [k * 34, -64]), '#FF6F91', null);
  }
  forme(rond(0, 0, 84, 74), POIL);
  for (const k of [-1, 0, 1]) forme(ligne([k * 17, -68], [k * 12, -47]), null, '#D96F1C', 8);
  forme(rond(0, 34, 42, 27), POIL2, null);
  if (masque) {
    forme(() => { c.moveTo(-83, -24); c.quadraticCurveTo(0, -42, 83, -24); c.lineTo(82, 15); c.quadraticCurveTo(45, 32, 0, 12); c.quadraticCurveTo(-45, 32, -82, 15); c.closePath(); }, ENCRE, ENCRE, 5);
  }
  for (const k of [-1, 1]) {
    forme(rond(k * 35, -6, 21 * grand, 22 * grand * cligne), '#fff', masque ? null : ENCRE, 6);
    if (cligne === 1) { forme(rond(k * 35 + regard[0] * 9, -6 + regard[1] * 9, 11.5), ENCRE, null); forme(rond(k * 35 + regard[0] * 9 + 4, -11 + regard[1] * 9, 4), '#fff', null); }
  }
  forme(ligne([-9, 21], [9, 21], [0, 31]), '#FF6F91', ENCRE, 4);
  if (bouche === 'sourire') forme(() => { c.arc(-12, 32, 12, 0, 3.1); c.moveTo(24, 32); c.arc(12, 32, 12, 0, 3.1); }, null, ENCRE, 6);
  if (bouche === 'o') forme(rond(0, 47, 12, 15), '#8C1D3F', ENCRE, 5);
  if (bouche === 'triste') forme(() => c.arc(0, 58, 17, 3.5, 5.9), null, ENCRE, 6);
  if (bouche === 'plat') forme(ligne([-15, 46], [15, 46]), null, ENCRE, 6);
}
let patte = function (x, y, x2, y2, l = 31) { forme(ligne([x, y], [x2, y2]), null, ENCRE, l + 15); forme(ligne([x, y], [x2, y2]), null, POIL, l); }
let queue = function (t, x, y) { const f = Math.sin(t * 4) * 22; const q = () => { c.moveTo(x, y); c.bezierCurveTo(x - 85, y + 5, x - 105 + f, y - 75, x - 62 + f, y - 135); }; forme(q, null, ENCRE, 43); forme(q, null, POIL, 28); }
let chat = function (t, x, y, o = {}) {
  const { pose = 'debout', s = 1, sens = 1, r = 0, marche = 0 } = o;
  avec(x, y, () => {
    if (pose === 'assis') {
      queue(t, -45, -35);
      forme(() => { c.moveTo(-72, -5); c.bezierCurveTo(-95, -95, -45, -165, 5, -165); c.bezierCurveTo(60, -160, 78, -70, 66, -5); c.closePath(); }, POIL);
      forme(rond(12, -72, 32, 48), POIL2, null);
      patte(-8, -60, -8, -15, 27); patte(34, -60, 34, -15, 27);
      avec(5, -212 + Math.sin(t * 3) * 3, () => teteChat(t, o));
      return;
    }
    const saut = pose === 'saut', ph = marche * 9, a = saut ? 0 : Math.abs(Math.sin(ph)) * 6;
    const jambe = (x0, d) => saut ? patte(x0, -82, x0 + (x0 > 0 ? 62 : -58), -48) : patte(x0, -80, x0 + Math.sin(ph + d) * 30 * (marche ? 1 : 0), -18);
    queue(t, -95, -105 - a); jambe(-62, 0); jambe(66, 2);
    forme(boite(-112, -158 - a, 212, 104, 52), POIL);
    for (const k of [-60, -25, 10]) forme(ligne([k, -153 - a], [k + 4, -124 - a]), null, '#D96F1C', 10);
    jambe(-84, 3.1); jambe(44, 5.2);
    avec(104, -190 - a, () => teteChat(t, o), { r: saut ? -0.15 : 0 });
  }, { sx: s * sens, sy: s, r });
}
const CHIEN = '#9C7BD8', CHIEN2 = '#6E4FB0';
let chien = function (t, x, y, { etat = 'dort', s = 1, sens = 1, creme = false } = {}) {
  avec(x, y, () => {
    const dort = etat === 'dort', b = Math.sin(t * 2.2) * (dort ? 6 : 2);
    forme(() => { c.moveTo(165, -45); c.quadraticCurveTo(240, -50 + (dort ? 0 : Math.sin(t * 16) * 30), 235, -110); }, null, ENCRE, 36);
    forme(() => { c.moveTo(165, -45); c.quadraticCurveTo(240, -50 + (dort ? 0 : Math.sin(t * 16) * 30), 235, -110); }, null, CHIEN, 21);
    forme(() => { c.moveTo(-130, 0); c.bezierCurveTo(-150, -150 - b, 190, -190 - b, 195, -40); c.quadraticCurveTo(195, 0, 160, 0); c.closePath(); }, CHIEN);
    forme(rond(70, -95, 42, 30, 0.2), CHIEN2, null);
    forme(boite(105, -40, 95, 40, 20), CHIEN); forme(boite(-215, -36, 110, 36, 18), CHIEN);
    avec(-150, dort ? -72 + b * 0.4 : -165, () => {
      forme(boite(-100, -62, 185, 124, 58), CHIEN);
      forme(rond(-82, 16, 52, 40), '#CDB8F2');
      forme(rond(-118, -8, 19, 15), ENCRE, null);
      if (dort) forme(() => c.arc(-22, -16, 17, 0.3, 2.9), null, ENCRE, 8);
      else {
        forme(rond(-28, -20, 21), '#fff', ENCRE, 6); forme(rond(-34, -23, 10), ENCRE, null);
        const m = etat === 'mange' ? 8 + Math.abs(Math.sin(t * 13)) * 16 : 15;
        forme(rond(-82, 36, 24, m), '#8C1D3F', ENCRE, 6);
      }
      if (creme) { forme(rond(-112, 22, 15, 12), '#fff', null); forme(rond(-55, 44, 17, 11), '#FF8FB1', null); forme(rond(-90, 52, 13, 9), '#fff', null); }
      forme(() => { c.moveTo(22, -55); c.bezierCurveTo(85, -65, 105, 15, 72, 62); c.bezierCurveTo(40, 72, 22, 10, 22, -55); }, CHIEN2);
    }, { r: dort ? 0 : Math.sin(t * 7) * 0.03 });
    if (dort) for (let i = 0; i < 3; i++) { const k = (t * 0.5 + i / 3) % 1; avec(-190 + k * 70, -165 - k * 150, () => texte('Z', 0, 0, 50, CREME, { contour: 9 }), { s: 0.5 + k * 0.7, a: Math.sin(k * 3.14) }); }
  }, { sx: s * sens, sy: s });
}
let gateau = function (x, y, { s = 1, r = 0, halo = 0, t = 0 } = {}) {
  avec(x, y, () => {
    if (halo) for (let i = 0; i < 10; i++) avec(0, -70, () => forme(ligne([150, -10], [215, 0], [150, 10]), JAUNE, null), { r: i * 0.628 + t * 0.5, a: halo });
    forme(boite(-105, -14, 210, 18, 9), CREME);
    forme(boite(-82, -92, 164, 80, 14), '#FFD08A');
    forme(boite(-82, -60, 164, 18, 4), '#FF6F91', null);
    forme(() => { c.moveTo(-88, -100); c.quadraticCurveTo(0, -128, 88, -100); c.lineTo(88, -78); for (let i = 0; i < 5; i++) c.arc(70.4 - i * 35.2, -78, 17.6, 0, 3.14); c.closePath(); }, '#FF8FB1');
    forme(rond(0, -130, 21), ROUGE); forme(() => { c.moveTo(2, -150); c.quadraticCurveTo(10, -175, 28, -178); }, null, ENCRE, 7);
  }, { s, r });
}

// --- cuisine. Sol à y=1085 : les sous-titres passent dessous.
const SOL = 1085, TABLE = 790;
let cuisine = function (t, { etagere = 0, gris = 0 } = {}) {
  const g = c.createLinearGradient(0, 0, 0, SOL); g.addColorStop(0, '#27407A'); g.addColorStop(1, '#4A6FB5');
  c.fillStyle = gris ? '#7C8296' : g; c.fillRect(-400, -400, W + 800, SOL + 400);
  c.fillStyle = gris ? '#70768A' : 'rgba(255,255,255,.055)';
  for (let y = -400, j = 0; y < 960; y += 120, j++) for (let x = -400 + (j % 2) * 120; x < 1500; x += 240) c.fillRect(x, y, 112, 112);
  forme(boite(90, 180, 290, 290, 26), gris ? '#9CA2B5' : '#131C45', gris ? '#5D6274' : '#F3E3C3', 20);
  if (!gris) { forme(rond(260, 290, 58), '#FFF1B8', null); forme(rond(235, 275, 50), '#131C45', null); for (const [x, y] of [[150, 240], [170, 400], [320, 410]]) forme(rond(x, y, 5 + Math.sin(t * 3 + x) * 2), '#fff', null); }
  forme(ligne([235, 190], [235, 460]), null, gris ? '#5D6274' : '#F3E3C3', 12);
  c.fillStyle = gris ? '#565B6C' : '#8A4B32'; c.fillRect(-400, SOL - 55, W + 800, 1400);
  c.fillStyle = gris ? '#4B5060' : '#6E3826'; for (let i = 0; i < 9; i++) c.fillRect(-400, SOL + 25 + i * 115, W + 800, 9);
  c.fillStyle = gris ? '#666C7E' : '#F3E3C3'; c.fillRect(-400, SOL - 80, W + 800, 26);
  void etagere;
}
let table = function () {
  for (const x of [790, 985]) forme(boite(x, TABLE + 10, 28, SOL - TABLE - 10, 8), '#B5653A');
  forme(boite(735, TABLE, 340, 34, 14), '#E08A4F');
}
let etagere = function ({ r = 0, dy = 0, fissure = 0 } = {}) {
  avec(120, 640 + dy, () => {
    if (!dy) { forme(ligne([60, 30], [60, 95], [130, 30]), '#B5653A'); forme(ligne([440, 30], [440, 95], [370, 30]), '#B5653A'); }
    forme(boite(0, 0, 530, 34, 10), '#E08A4F');
    if (fissure) forme(ligne([300, 0], [318, 12], [304, 20], [322 + fissure * 8, 34]), null, ENCRE, 4 + fissure * 9);
  }, { r });
}
let caisses = function () {
  forme(boite(-30, SOL - 150, 190, 150, 12), '#D9A15E'); forme(ligne([-30, SOL - 75], [160, SOL - 75]), null, ENCRE, 6);
  forme(boite(-20, SOL - 285, 140, 135, 12), '#C98B49');
}
function camera(x, y, z, f) { c.save(); c.translate(540, 700); c.scale(z, z); c.translate(-x, -y); f(); c.restore(); }
// Écran de lecture : une scène dans un cadre arrondi.
function ecran(x, y, l, h, f) {
  forme(boite(x - 14, y - 14, l + 28, h + 28, 46), ENCRE, null);
  c.save(); c.beginPath(); c.roundRect(x, y, l, h, 34); c.clip(); c.translate(x, y); const z = Math.max(l / 1080, h / 950); c.scale(z, z); c.translate(-(1080 - l / z) / 2, -(1140 - h / z)); f(); c.restore();
}
const X = (x, y, s, a = 1, r = 0) => avec(x, y, () => { forme(ligne([-60, -60], [60, 60]), null, ENCRE, 48); forme(ligne([60, -60], [-60, 60]), null, ENCRE, 48); forme(ligne([-60, -60], [60, 60]), null, ROUGE, 28); forme(ligne([60, -60], [-60, 60]), null, ROUGE, 28); }, { s, a, r });
function clip(x, y, l, h, couleur, nom, o = {}) {
  avec(x + l / 2, y + h / 2, () => {
    forme(boite(-l / 2, -h / 2, l, h, 20), couleur, ENCRE, 8);
    if (l > 60) { c.save(); c.beginPath(); c.roundRect(-l / 2, -h / 2, l, h, 20); c.clip(); texte(nom, 0, 2, o.taille || 38, o.encre || ENCRE); c.restore(); }
  }, o);
}
function tete(x, y, h) { forme(ligne([x, y], [x, y + h]), null, '#fff', 8); forme(ligne([x - 22, y - 24], [x + 22, y - 24], [x, y + 10]), '#fff', null); }

// --- scènes
const sc = {};
sc[1] = t => {
  const g = Q(1, 'gâteau'), e = Q(1, 'Et'), k = P(t, e - 0.1, 0.4), z = lerp(1 + t * 0.035, 1.9, k);
  const px = lerp(150, 215, P(t, 0, 1.2));
  camera(lerp(540, px + 70, k), lerp(700, 905, k), z, () => {
    cuisine(t); etagere(); table(); gateau(905, TABLE, { s: 1.2 + 0.12 * Math.sin(Math.PI * clamp((t - g) / 0.5)), halo: P(t, g - 0.5, 0.3) * (1 - k), t });
    chat(t, px, SOL, { s: 1.15, marche: t < 1.2 ? t + 0.01 : 0, regard: k > 0.5 ? [0, 0] : [1, -0.3], bouche: k > 0.5 ? 'sourire' : 'o', grand: 1 + 0.15 * k });
  });
};
sc[2] = t => {
  const q = Q(2, 'question'), r = Q(2, 'réponse'), ici = Q(2, 'Ici') - 0.05;
  if (t < ici) {
    fond();
    const a = pop(t, S(2)), m = P(t, q - 0.35, 0.35);
    avec(lerp(540, 215, m), 640, () => texte('?', 0, 0, 620, JAUNE, { contour: 44 }), { s: a * lerp(1, 0.55, m), r: Math.sin(t * 3) * 0.06 });
    if (m > 0) {
      const k = P(t, q, r - q);
      c.setLineDash([2, 44]); forme(ligne([360, 660], [lerp(360, 700, k), 660]), null, '#fff', 16); c.setLineDash([]);
      avec(860, 650, () => {
        forme(() => c.arc(0, -62, 62, 3.14, 6.28), null, ENCRE, 52); forme(() => c.arc(0, -62, 62, 3.14, 6.28), null, '#C9D2EA', 30);
        forme(boite(-115, -55, 230, 185, 34), JAUNE); forme(rond(0, 20, 23), ENCRE, null); forme(boite(-10, 25, 20, 55, 8), ENCRE, null);
      }, { s: pop(t, q + 0.1) * (1 + 0.1 * Math.sin(Math.PI * clamp((t - r) / 0.4))), r: Math.sin(clamp((t - r) / 0.5) * 18) * 0.07 * (t > r) });
    }
  } else {
    const k = P(t, ici, 1.9);
    camera(540, 700, lerp(1.12, 1, k), () => { cuisine(t); etagere(); caisses(); table(); gateau(905, TABLE, { s: 1.1 }); chien(t, 790, SOL, { s: 1.05 }); chat(t, 250, SOL, { s: 1.05, regard: [1, 0.4], bouche: 'o', grand: 1.15 }); });
  }
};
sc[3] = t => {
  const a = Q(3, 'entre'), b = Q(3, 'marche'), d = Q(3, 'sassoit'), e = Q(3, 'tennuies'), f = Q(3, 'bloque') + 0.15, g = P(t, f, 0.45);
  fond('#4A4F63', '#23263A');
  c.save(); c.translate(0, -1500 * g);
  ecran(90, 300, 900, 620, () => {
    cuisine(t, { gris: 1 }); const x = t < b - 0.3 ? lerp(-150, 200, P(t, a - 0.25, 0.9)) : lerp(200, 620, P(t, b - 0.3, d - b));
    const assis = t > d - 0.05, bouge = (t > a - 0.25 && t < a + 0.65) || (t > b - 0.3 && !assis);
    chat(t, x, SOL, { s: 1.5, pose: assis ? 'assis' : 'debout', marche: bouge ? t : 0, regard: [0.3, 0.2], bouche: 'plat', masque: false });
  });
  pastille('VERSION 1', 300, 265, CREME, 1, -0.04, 54);
  for (const [i, m] of [Q(3, 'et', 0), Q(3, 'et', 1)].entries()) pastille('et puis', 330 + i * 420, 1010, '#8087A0', pop(t, m), i ? 0.04 : -0.04, 70);
  // Ennui : des « bof » qui montent.
  if (t > e) for (let i = 0; i < 4; i++) { const k = clamp((t - e - i * 0.18) / 1.2); avec(230 + i * 210, 880 - k * 380, () => texte('bof', 0, 0, 74, '#fff', { contour: 14 }), { a: Math.sin(k * 3.14), r: (i % 2 ? 1 : -1) * 0.12 }); }
  c.restore();
  if (g > 0) { c.save(); c.translate(0, 1500 * (1 - g)); avec(540, 640, () => { forme(ligne([0, 170], [0, -150]), null, '#fff', 34); forme(ligne([-95, -50], [0, -150], [95, -50]), null, '#fff', 34); }); c.restore(); }
};
sc[4] = t => {
  fond();
  const a = Q(4, 'arrête'), e = Q(4, 'et', 0), x = Q(4, 'puis') + 0.15, m = Q(4, 'mais'), d = Q(4, 'donc'), h = P(t, Q(4, 'On', 1) - 0.1, 0.35);
  avec(0, -760 * h, () => { pastille('et puis', 540, 640, '#8087A0', pop(t, Math.min(a, e) - 0.25), -0.04, 170); X(540, 640, pop(t, x) * 2.1); });
  pastille('MAIS', 540, 480, ROUGE, pop(t, m), -0.06, 220); pastille('DONC', 540, 880, JAUNE, pop(t, d), 0.05, 220);
};
sc[5] = t => {
  const m1 = Q(5, 'mais', 0), d1 = Q(5, 'Donc', 0), g = Q(5, 'grimpe'), m2 = Q(5, 'Mais', 1), cr = Q(5, 'craque'), d2 = Q(5, 'Donc', 1), sa = Q(5, 'sauter');
  const k = P(t, g - 0.45, 0.35), k2 = P(t, g - 0.05, 0.4), av = P(t, g + 0.4, m2 - g - 0.2), f = P(t, cr - 0.1, 0.15);
  let x = lerp(250, 70, P(t, d1, 0.3)), y = SOL, sens = 1;
  if (t > d1 && k < 1 && k2 === 0) sens = -1;
  if (k > 0) { x = lerp(70, 60, k); y = lerp(SOL, 800, k) - Math.sin(k * 3.14) * 60; sens = 1; }
  if (k2 > 0) { x = lerp(60, 230, k2); y = lerp(800, 640, k2) - Math.sin(k2 * 3.14) * 90; }
  if (av > 0) x = lerp(230, 440, av);
  const z = 1 + 0.38 * P(t, m2, 0.3), tr = f * Math.sin(t * 70) * 6, pre = P(t, sa - 0.05, 0.35);
  camera(lerp(540, 500, (z - 1) / 0.38), lerp(700, 610, (z - 1) / 0.38), z, () => {
    cuisine(t); etagere({ fissure: f * (1 + clamp(t - cr)), r: f * 0.025 }); caisses(); table(); gateau(905, TABLE, { s: 1.1, halo: t < m1 ? 1 - P(t, m1 - 0.2, 0.2) : 0, t });
    chien(t, 790, SOL, { s: 1.05 + 0.1 * Math.sin(Math.PI * clamp((t - m1) / 0.4)) });
    chat(t, x + tr, y + f * 9, { s: 1, sens, marche: (av > 0 && av < 1) || (t > d1 && t < d1 + 0.3) ? t : 0, pose: (k > 0 && k < 1) || (k2 > 0 && k2 < 1) ? 'saut' : 'debout', regard: f ? (pre > 0.3 ? [1, 0.2] : [0, 1]) : [1, 0.5], bouche: f ? 'o' : 'sourire', grand: f ? 1.25 : 1 });
    if (f) for (let i = 0; i < 6; i++) { const u = clamp((t - cr) / 0.7); avec(430 + (i - 2.5) * 26 * (1 + u), 685 + u * (110 + (i * 5 % 6) * 42), () => forme(boite(-8, -4, 16, 8, 2), '#B3713F', null), { r: i + u * 5, a: 1 - u * u }); }
  });
  const tag = (s, a, b, col) => { if (t > a - 0.05 && t < b) pastille(s, 845, 185, col, pop(t, a - 0.05), 0.05, 110); };
  tag('MAIS', m1, d1 - 0.05, ROUGE); tag('DONC', d1, m2 - 0.05, JAUNE); tag('MAIS', m2, d2 - 0.05, ROUGE); tag('DONC', d2, 99, JAUNE);
};
sc[6] = t => {
  fond();
  const p = Q(6, 'pourquoi'), f = Q(6, 'faim'), m = Q(6, 'comment') - 0.15, ch = Q(6, 'chaque'), pr = Q(6, 'problème'), id = Q(6, 'idée');
  if (t < m) {
    pastille('POURQUOI', 540, 300, JAUNE, pop(t, p), -0.03, 110);
    chat(t, 330, 1100, { s: 1.7, pose: 'assis', regard: [0.9, -0.9], bouche: t > f ? 'o' : 'sourire' });
    avec(740, 620, () => { forme(rond(-150, 165, 20), '#fff'); forme(rond(-115, 125, 32), '#fff'); forme(rond(0, 0, 200, 155), '#fff'); gateau(0, 75, { s: 1.15, r: Math.sin(t * 5) * 0.05 }); }, { s: pop(t, f - 0.3) });
  } else {
    pastille('COMMENT', 540, 300, JAUNE, pop(t, m), 0.03, 110);
    const pas = (id - ch) / 3, cases = [['#9C7BD8', () => chien(t, 30, 50, { s: 0.52 })], ['#4A6FB5', () => { bois('i1', -110, 50, 220, 26); chat(t, 0, 50, { s: 0.62, regard: [1, 0] }); }], ['#FF4D5E', () => { avec(0, 0, () => { bois('i2', -110, -10, 100, 26); }, { r: 0.25 }); avec(0, 0, () => bois('i3', 10, -10, 100, 26), { r: -0.25 }); texte('crac', 0, -72, 62, '#fff', { contour: 12 }); }]];
    const pos = [[250, 560], [540, 760], [830, 960]];
    cases.forEach(([col, des], i) => {
      const a = ch + i * pas * 0.95;
      if (i) { const [x, y] = pos[i - 1], k = P(t, a - 0.2, 0.25); if (k > 0) forme(() => { c.moveTo(x + 150, y); c.quadraticCurveTo(x + 290, y, x + 290, y + lerp(0, 75, k)); }, null, '#fff', 16); }
      avec(...pos[i], () => { forme(boite(-145, -115, 290, 230, 40), col, '#fff', 12); c.save(); c.beginPath(); c.roundRect(-140, -110, 280, 220, 36); c.clip(); des(); c.restore(); }, { s: pop(t, a) });
    });
    void pr;
  }
};
function apercu(t, f) { fond('#2B2F45', '#14162A'); ecran(120, 235, 840, 500, f); }
function piste(y = 800, h = 190) { forme(boite(50, y, 980, h, 30), '#0D0F1E', '#3B4060', 6); }
sc[7] = t => {
  const o = Q(7, 'On'), a = Q(7, 'lattente'), h = Q(7, 'hésitations'), d = Q(7, 'plans');
  const L = [['', 150, '#6FC3FF'], ['attente', 190, '#8087A0', a], ['', 130, JAUNE], ['euh…', 120, '#8087A0', h], ['', 130, ROUGE], ['double', 170, '#8087A0', d + 0.3]];
  apercu(t, () => { cuisine(t); etagere(); caisses(); table(); gateau(905, TABLE, { s: 1.1 }); chien(t, 790, SOL, { s: 1.05 });
    const aa = t > a && t < h; chat(t, 260 + (t > d ? Math.sin(t * 9) * 40 : 0), SOL, { s: 1.1, pose: aa || t < o ? 'assis' : 'debout', marche: t > d ? t : 0, regard: t > h && t < d ? [Math.sin(t * 9), 0] : [1, 0], bouche: 'plat' }); });
  piste(); let x = 75;
  for (const [nom, l, col, coupe] of L) {
    const k = coupe ? P(t, coupe + 0.28, 0.3) : 0, larg = l * (1 - k);
    if (coupe && t > coupe) avec(0, 230 * P(t, coupe + 0.15, 0.4), () => clip(x, 820, l, 150, col, nom, { r: 0.25 * P(t, coupe + 0.15, 0.4), a: 1 - P(t, coupe + 0.3, 0.3), encre: '#fff' }));
    else clip(x, 820, l, 150, col, nom, { encre: '#fff' });
    if (coupe && t > coupe - 0.25 && t < coupe + 0.3) { const ou = Math.abs(Math.cos((t - coupe) * 12)) * 0.45; avec(x + l / 2, 800, () => { for (const s of [-1, 1]) avec(0, 0, () => { forme(ligne([-9, 0], [0, 130], [9, 0]), '#E6ECFA', ENCRE, 7); forme(rond(s * 8, -48, 28, 38), null, ENCRE, 27); forme(rond(s * 8, -48, 28, 38), null, ROUGE, 14); }, { r: s * ou }); }, { s: 1.1 }); }
    x += larg + 8 * (1 - k);
  }
  tete(75 + 800 * ((t - S(7)) / 7), 800, 190);
};
sc[8] = t => {
  const a = Q(8, 'soustitres'), s = Q(8, 'sans');
  apercu(t, () => { cuisine(t); etagere(); caisses(); table(); gateau(905, TABLE, { s: 1.1 }); chien(t, 790, SOL, { s: 1.05 }); chat(t, 250, SOL, { s: 1.1, regard: [1, 0], bouche: Math.sin(t * 12) > 0 ? 'o' : 'sourire' }); });
  piste(780, 230); for (const [x, l, col] of [[75, 290, '#6FC3FF'], [373, 290, JAUNE], [671, 330, ROUGE]]) clip(x, 895, l, 100, col, '');
  ["J'AI", 'TROP', 'FAIM'].forEach((m, i) => { const u = a - 0.1 + i * 0.28; clip(85 + i * 305, 795, 280, 85, '#fff', m, { s: pop(t, u), taille: 50 }); avec(300 + i * 240, 660, () => texte(m, 0, 0, 82, i === 1 ? JAUNE : '#fff', { contour: 18 }), { s: pop(t, u) }); });
  avec(850, 330, () => { forme(rond(0, 0, 78), ENCRE, '#fff', 8); forme(ligne([-42, -17], [-18, -17], [10, -42], [10, 42], [-18, 17], [-42, 17], [-42, -17]), '#fff', null); forme(ligne([-48, -48], [48, 48]), null, ROUGE, 14); }, { s: pop(t, s - 0.3) });
};
sc[9] = t => {
  const f = Q(9, 'fin'), d = Q(9, 'début'), si = Q(9, 'Sinon'), q = Q(9, 'question'), r = Q(9, 'rester');
  const va = P(t, f - 0.1, d - f + 0.2), re = P(t, r - 0.1, 0.4);
  apercu(t, () => { fond('#3B2A78', '#1D1646');
    avec(540, 830, () => texte('?', 0, 0, 420, JAUNE, { contour: 34 }), { s: 1 - P(t, q, 0.35) * 0.999 + re, r: P(t, q, 0.35) * 0.6 * (1 - re) });
    if (t > si - 0.3 && re < 0.5) avec(540, 330, () => pastille('FIN', 0, 0, ROUGE, 1, 0, 120), { s: pop(t, si - 0.3) }); });
  piste(); const cl = [['début', '#6FC3FF'], ['mais', '#9C7BD8'], ['donc', JAUNE]], dec = va * (1 - re) * 240;
  cl.forEach(([n, col], i) => clip(75 + i * 240 + dec, 820, 232, 150, col, n, { taille: 50 }));
  const k = va * (1 - re); clip(lerp(795, 75, k), 820 - Math.sin(k * 3.14) * 190, 212, 150, ROUGE, 'FIN', { taille: 60, encre: '#fff', r: Math.sin(k * 3.14) * -0.12, s: 1 + Math.sin(k * 3.14) * 0.12 });
  if (t > d + 0.25 && re < 0.2) X(190, 895, pop(t, d + 0.25) * 1.25);
  if (re > 0.9) avec(1005, 810, () => { forme(rond(0, 0, 42), VERT); forme(ligne([-18, 2], [-4, 16], [20, -14]), null, ENCRE, 11); }, { s: pop(t, r + 0.25) });
};
sc[10] = t => {
  const l = Q(10, 'létagère'), to = Q(10, 'tombe'), g = Q(10, 'gâteau'), v = Q(10, 'senvole'), ch = Q(10, 'chien'), mg = Q(10, 'mange');
  const k = P(t, l, to - l + 0.35), ch0 = clamp((t - to) / 0.5), secousse = t > to + 0.4 && t < to + 0.75 ? Math.sin(t * 90) * 12 : 0;
  const vol = clamp((t - g - 0.15) / (ch + 0.2 - g - 0.15)), gx = lerp(905, 585, vol), gy = TABLE - 480 * 4 * vol * (1 - vol) * 0.9 + vol * 110, mange = t > ch + 0.2;
  const z = lerp(1, 1.45, P(t, ch, 0.4));
  camera(lerp(540, 690, (z - 1) / 0.45), lerp(700, 830, (z - 1) / 0.45) + secousse, z, () => {
    cuisine(t); etagere({ fissure: 1.6, dy: ch0 * ch0 * 400, r: 0.02 + ch0 * 0.12 }); caisses(); table();
    chien(t, 790, SOL, { s: 1.05, etat: t < to + 0.4 ? 'dort' : mange ? 'mange' : 'reveil', creme: t > ch + 0.35 });
    const x = t < l ? 440 : lerp(440, 890, k), y = t < l ? 650 : lerp(650, TABLE, k) - Math.sin(k * 3.14) * 190;
    chat(t, x, y, { s: 1, pose: k > 0 && k < 1 ? 'saut' : 'debout', sens: k === 1 ? -1 : 1, regard: k < 1 ? [1, 0.2] : [1, mange ? 0.9 : -0.9], bouche: mange ? 'triste' : 'o', grand: 1.25 });
    if (!mange) gateau(gx, vol ? gy : TABLE, { s: 1.1 * (1 - 0.35 * P(t, ch, 0.2)), r: vol * 6.28 });
    else { const u = clamp((t - ch - 0.2) / 0.7); for (let i = 0; i < 12; i++) avec(600, 900, () => forme(rond(40 + u * (130 + i % 3 * 50), 0, 11 - u * 6), ['#FF8FB1', '#fff', '#FFD08A'][i % 3], null), { r: i * 0.52, a: 1 - u }); }
  });
  if (t > v && t < ch) avec(300, 360, () => texte('OUPS', 0, 0, 150, JAUNE, { contour: 28 }), { s: pop(t, v), r: -0.1 }); void mg;
};
sc[11] = t => {
  const v = Q(11, 'vide'), e = Q(11, 'Et'), b = Q(11, 'bout'), k = P(t, e - 0.1, 0.35), x = lerp(640, 330, P(t, S(11), e - S(11) - 0.3)), arr = t > e - 0.3;
  camera(lerp(540, x + 30, k), lerp(700, 880, k), lerp(1, 1.8, k), () => {
    cuisine(t); caisses(); avec(300, SOL - 45, () => { bois('p1', -180, 0, 250, 32); bois('p2', 100, 10, 220, 32); }, { r: 0.03 }); table();
    forme(rond(905, TABLE - 5, 120, 10), degrade(790, 0, 1020, 0, '#B9C0CC', '#fff', '#AEB6C4'), null); chien(t, 800, SOL, { s: 1.05, creme: true });
    chat(t, x, SOL, { s: 1.1, sens: arr ? 1 : -1, pose: arr ? 'assis' : 'debout', marche: arr ? 0 : t, regard: arr ? [0, 0] : [0.5, 0.8], bouche: t > b - 0.3 ? 'sourire' : 'triste', grand: 1 + 0.1 * k });
    if (t > v - 0.5 && !arr) avec(x, SOL - 250, () => texte('grrrou', 0, 0, 64, '#fff', { contour: 12 }), { s: pop(t, v - 0.5), r: -0.1 });
  });
};
sc[12] = t => {
  const q = Q(12, 'question'), o = Q(12, 'obstacles'), r = Q(12, 'réponse'), a = Q(12, 'À'), k = P(t, a - 0.1, 0.35); fond();
  avec(0, -170 * k, () => {
    piste(430, 300); const y = 450, h = 260;
    avec(0, 0, () => { clip(75, y, 300, h, JAUNE, '', { s: pop(t, q) }); avec(225, 585, () => texte('?', 0, 0, 200, ENCRE), { s: pop(t, q) });
      clip(390, y, 300, h, ROUGE, '', { s: pop(t, o) }); avec(540, 585, () => forme(ligne([-95, 50], [-45, -45], [-5, 30], [45, -60], [95, 50], [-95, 50]), '#fff', ENCRE, 9), { s: pop(t, o) });
      clip(705, y, 300, h, VERT, '', { s: pop(t, r) }); avec(855, 585, () => forme(ligne([-65, 5], [-18, 52], [70, -52]), null, ENCRE, 36), { s: pop(t, r) }); });
    tete(75 + 930 * P(t, S(12), a - S(12)), 430, 300);
  });
  avec(0, 560 * (1 - k), () => { chat(t, 400, 1110, { s: 1.45, pose: 'assis', regard: [0, 0] }); gateau(760, 1020, { s: 1.15, halo: 0.9 * k, t }); }, { a: k });
};
function image(t) {
  let n = M.scenes.findIndex(s => t < s.fin - 1e-6) + 1 || M.scenes.length;
  c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.clearRect(0, 0, W, H); sc[n](t);
}
