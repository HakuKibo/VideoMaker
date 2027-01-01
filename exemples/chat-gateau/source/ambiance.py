"""Musique et bruitages du short, entièrement calculés : aucun son externe."""
import json, subprocess, unicodedata
from pathlib import Path
import numpy as np, soundfile as sf
ici = Path(__file__).resolve().parent.parent
M = json.loads((ici / "sortie/minutage.json").read_text(encoding="utf-8")); R = 48000
N = int((M["duree"] + 1) * R); piste = np.zeros(N); hasard = np.random.default_rng(3)
nu = lambda s: "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isascii() and c.isalnum())
q = lambda s, m, n=0: [x["debut"] for x in M["scenes"][s - 1]["mots"] if nu(x["mot"]) == m][n]
def pose(t, son, v):
    i = int(t * R); son = son[: N - i]; piste[i : i + len(son)] += v * son
T = lambda d: np.arange(int(d * R)) / R
def note(f, d=0.45, c=9): t = T(d); return (np.sin(6.283 * f * t) + 0.35 * np.sin(12.566 * f * t) + 0.12 * np.sin(18.85 * f * t)) * np.exp(-c * t) * np.minimum(1, t * 400)
def souffle(d, a, b, f):  # bruit filtré par lissage
    x = np.convolve(hasard.normal(size=int(d * R)), np.ones(f) / f**0.5, "same"); return x * np.interp(np.linspace(0, 1, len(x)), [0, a, 1], [0, 1, b])
def pop(t, f=520, v=0.3): x = T(0.13); pose(t, np.sin(6.283 * (f * x + 1800 * x * x)) * np.exp(-28 * x), v)
# Basse « à pas de loup » en la mineur, 104 à la minute.
bat = 60 / 104; basse = [110, 0, 130.8, 0, 146.8, 0, 164.8, 155.6, 110, 0, 130.8, 0, 98, 0, 103.8, 0]; haut = {3: 440, 6: 523.3, 11: 392, 14: 415.3}
stop = [(q(5, "craque") - 0.05, M["scenes"][5]["debut"]), (q(10, "tombe"), M["scenes"][10]["debut"]), (q(3, "tennuies"), M["scenes"][3]["debut"])]
for i in range(int(M["duree"] / (bat / 2))):
    t = i * bat / 2
    if any(a <= t < b for a, b in stop): continue
    if basse[i % 16]: pose(t, note(basse[i % 16]), 0.3)
    if i % 16 in haut: pose(t, note(haut[i % 16], 0.3, 14), 0.1)
    if i % 2: pose(t, souffle(0.04, 0.05, 0, 1), 0.02)
for a in [(2, "pourquoi"), (2, "reponse"), (4, "donc"), (4, "mais"), (5, "mais"), (5, "donc"), (5, "donc", 1), (6, "pourquoi"), (6, "comment"), (6, "chaque"), (8, "soustitres"), (8, "sans"), (12, "question"), (12, "obstacles"), (12, "reponse")]: pop(q(*a))
for a in [(3, "bloque"), (5, "grimpe"), (9, "fin"), (10, "letagere")]: pose(q(*a), souffle(0.45, 0.5, 0, 14), 0.1)
for a in [(7, "lattente"), (7, "hesitations"), (7, "plans")]:
    for d in (0, 0.1): pose(q(*a) + d + (0.25 if a[1] == "plans" else 0), souffle(0.05, 0.05, 0, 2), 0.13)
for k in range(7): pose(q(5, "craque") + k * 0.045, souffle(0.03, 0.02, 0, 5), 0.2)
pose(q(9, "debut") + 0.25, note(98, 0.4, 7) + note(103.8, 0.4, 7), 0.3)
pose(q(10, "tombe") + 0.45, souffle(0.5, 0.01, 0, 30), 0.35); pose(q(10, "tombe") + 0.45, note(62, 0.5, 8), 0.7)
for k in range(4): pose(q(10, "chien") + 0.3 + k * 0.22, souffle(0.08, 0.1, 0, 20), 0.2)
pop(q(9, "rester") + 0.25, 700)
sf.write("/tmp/ambiance.wav", np.tanh(piste) * 0.8, R)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/ambiance.wav", "-b:a", "160k", str(ici / "medias/ambiance.mp3")], check=True)
