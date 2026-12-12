// Atrezo dibujado en 2D con el mismo trazo que los personajes (tinta gruesa, colores planos). Sin texto legible.
import { TINTA, ROJO, DORADO, BLANCO } from "./personaje";

type G = CanvasRenderingContext2D;
const trazo = (g: G, w = 10) => { g.lineWidth = w; g.strokeStyle = TINTA; g.lineJoin = "round"; g.lineCap = "round"; };
const rr = (g: G, x: number, y: number, w: number, h: number, r: number) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const rellena = (g: G, c: string, w = 10) => { g.fillStyle = c; g.fill(); trazo(g, w); g.stroke(); };
/** líneas de «escritura» ilegibles */
const garabatos = (g: G, x: number, y: number, w: number, n: number, paso: number, col = "#7a6a58", grosor = 6) => {
  g.strokeStyle = col; g.lineWidth = grosor; g.lineCap = "round";
  for (let i = 0; i < n; i++) { const yy = y + i * paso, ww = w * (0.6 + 0.4 * ((i * 37) % 10) / 10); g.beginPath(); g.moveTo(x, yy);
    for (let s = 0; s < ww; s += 18) g.lineTo(x + s, yy + ((s / 18) % 2 ? -3 : 3)); g.stroke(); }
};
/** cara redonda de Papá Noel genérico (sin marca) para carteles */
const caraNoel = (g: G, cx: number, cy: number, R: number) => {
  g.beginPath(); g.moveTo(cx - R * 1.1, cy); g.quadraticCurveTo(cx - R * 1.2, cy + R * 2.0, cx, cy + R * 2.3); g.quadraticCurveTo(cx + R * 1.2, cy + R * 2.0, cx + R * 1.1, cy); g.closePath(); rellena(g, BLANCO, 8);
  g.beginPath(); g.arc(cx, cy, R * 0.8, 0, 7); rellena(g, "#f2c4a0", 8);
  g.beginPath(); g.moveTo(cx - R, cy - R * 0.35); g.quadraticCurveTo(cx, cy - R * 2.4, cx + R * 1.5, cy - R * 0.9); g.lineTo(cx + R, cy - R * 0.35); g.closePath(); rellena(g, ROJO, 8);
  rr(g, cx - R * 1.1, cy - R * 0.55, R * 2.2, R * 0.4, R * 0.2); rellena(g, BLANCO, 8);
  g.beginPath(); g.arc(cx + R * 1.55, cy - R * 0.85, R * 0.25, 0, 7); rellena(g, BLANCO, 6);
  g.fillStyle = TINTA; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(cx + s * R * 0.3, cy - R * 0.05, R * 0.09, R * 0.14, 0, 0, 7); g.fill(); }
  g.beginPath(); g.arc(cx, cy + R * 0.25, R * 0.18, 0, 7); rellena(g, "#e98c7a", 6);
  g.beginPath(); g.moveTo(cx - R * 0.7, cy + R * 0.45); g.quadraticCurveTo(cx, cy + R * 0.2, cx + R * 0.7, cy + R * 0.45); g.quadraticCurveTo(cx, cy + R * 0.85, cx - R * 0.7, cy + R * 0.45); rellena(g, BLANCO, 6);
};

export const turron = (g: G) => { // tableta de turrón de almendra, 360x170
  rr(g, 14, 40, 332, 118, 14); rellena(g, "#e8d3a2");
  g.fillStyle = "#c79a5a"; for (let i = 0; i < 26; i++) { g.beginPath(); g.ellipse(40 + (i * 53) % 290, 62 + (i * 29) % 80, 12, 7, i, 0, 7); g.fill(); }
  rr(g, 8, 14, 344, 40, 10); rellena(g, "#f5ecd8", 8);
};

export const cartera = (g: G, e: { abierta: number }) => { // cartera de piel, 320x240 (2D de reserva)
  const a = e.abierta;
  rr(g, 20, 110, 280, 120, 16); rellena(g, "#7A4A2B");
  if (a > 0.05) { rr(g, 36, 110 - 100 * a, 248, 100 * a, 10); rellena(g, "#D9C3A0", 8); }
  rr(g, 20, 110 - 110 * a - 6, 280, 20, 10); rellena(g, "#6a3e22", 8);
  g.strokeStyle = "#A8703F"; g.lineWidth = 4; g.setLineDash([12, 10]); rr(g, 34, 124, 252, 92, 10); g.stroke(); g.setLineDash([]);
};

export const movil = (g: G, e: { hoja: number }) => { // móvil con calendario: pasan las hojas hasta la mochila del cole, 260x440
  rr(g, 14, 14, 232, 412, 36); rellena(g, "#22232b");
  rr(g, 32, 50, 196, 340, 14); rellena(g, "#f6f2ea", 6);
  const hojas = [ROJO, "#e08a2a", "#2f6fb5", "#2e8a57"];
  const k = Math.min(hojas.length - 1, Math.floor(e.hoja));
  rr(g, 50, 70, 160, 34, 8); rellena(g, hojas[k], 6);
  g.fillStyle = "#cfc6b8"; for (let r = 0; r < 5; r++) for (let c = 0; c < 5; c++) { g.fillRect(56 + c * 30, 120 + r * 30, 18, 18); }
  g.fillStyle = ROJO; g.fillRect(56 + 2 * 30, 120 + 1 * 30, 18, 18);
  if (e.hoja >= 3) { // mochila del cole
    rr(g, 80, 260, 100, 110, 22); rellena(g, "#2e8a57", 7); rr(g, 98, 300, 64, 40, 10); rellena(g, "#25734a", 6);
    g.beginPath(); g.arc(130, 262, 24, Math.PI, 0); trazo(g, 7); g.stroke();
  }
};

export const cartelViejo = (g: G) => { // cartel navideño antiguo, sin marca ni texto, 520x720
  rr(g, 12, 12, 496, 696, 8); rellena(g, "#efe0c0", 12);
  rr(g, 36, 36, 448, 648, 6); g.strokeStyle = ROJO; g.lineWidth = 8; g.stroke();
  g.fillStyle = "#b9302a"; g.fillRect(48, 48, 424, 360);
  caraNoel(g, 260, 210, 85);
  g.fillStyle = "#c8a86a"; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(70 + i * 48, 450, 8, 0, 7); g.fill(); }
  garabatos(g, 80, 500, 360, 4, 40, "#8a6a4a", 10);
  g.fillStyle = "rgba(120,80,40,0.18)"; for (let i = 0; i < 30; i++) g.fillRect((i * 97) % 480, (i * 53) % 690, 20, 6);
};

export const cartel1931 = (g: G) => { // anuncio de los años 30 con Papá Noel de rojo, sin logotipos, 560x760
  rr(g, 12, 12, 536, 736, 10); rellena(g, "#c8262c", 12);
  rr(g, 40, 40, 480, 680, 6); g.strokeStyle = "#f3e6c8"; g.lineWidth = 10; g.stroke();
  caraNoel(g, 280, 260, 110);
  rr(g, 90, 560, 380, 110, 14); rellena(g, "#f3e6c8", 8);
  garabatos(g, 120, 595, 320, 2, 40, "#8a2a2a", 12);
};

export const reloj = (g: G, e: { ang: number }) => { // reloj de pulsera, 420x420
  rr(g, 160, 0, 100, 420, 20); rellena(g, "#5a3a26");
  g.beginPath(); g.arc(210, 210, 150, 0, 7); rellena(g, DORADO, 12);
  g.beginPath(); g.arc(210, 210, 122, 0, 7); rellena(g, BLANCO, 8);
  trazo(g, 8); for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2; g.beginPath(); g.moveTo(210 + Math.sin(a) * 100, 210 - Math.cos(a) * 100); g.lineTo(210 + Math.sin(a) * 112, 210 - Math.cos(a) * 112); g.stroke(); }
  trazo(g, 12); g.beginPath(); g.moveTo(210, 210); g.lineTo(210 + Math.sin(e.ang * 0.08) * 60, 210 - Math.cos(e.ang * 0.08) * 60); g.stroke();
  trazo(g, 7); g.beginPath(); g.moveTo(210, 210); g.lineTo(210 + Math.sin(e.ang) * 95, 210 - Math.cos(e.ang) * 95); g.stroke();
};

export const carta = (g: G, e: { color: string; dibujo: "estrella" | "arbol" }) => { // carta a los Reyes / a Papá Noel, 240x300
  rr(g, 12, 12, 216, 276, 10); rellena(g, "#fbf6e8");
  rr(g, 12, 12, 216, 46, 10); rellena(g, e.color, 8);
  garabatos(g, 36, 100, 160, 5, 28, "#6a6a8a", 6);
  if (e.dibujo === "estrella") { g.save(); g.translate(170, 245); g.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 12 : 28, a = (i / 10) * Math.PI * 2; g.lineTo(Math.sin(a) * r, -Math.cos(a) * r); } g.closePath(); rellena(g, DORADO, 6); g.restore(); }
  else { g.beginPath(); g.moveTo(170, 210); g.lineTo(196, 270); g.lineTo(144, 270); g.closePath(); rellena(g, "#2f7a3e", 6); }
};

export const lupa = (g: G) => { // lupa del Testigo, 300x440
  trazo(g, 34); g.strokeStyle = "#6b4226"; g.beginPath(); g.moveTo(150, 290); g.lineTo(150, 420); g.stroke();
  trazo(g, 10); g.beginPath(); g.moveTo(150, 290); g.lineTo(150, 420); g.stroke();
  g.beginPath(); g.arc(150, 150, 128, 0, 7); rellena(g, DORADO, 12);
  g.beginPath(); g.arc(150, 150, 100, 0, 7); g.fillStyle = "rgba(200,230,255,0.75)"; g.fill(); trazo(g, 8); g.stroke();
  g.strokeStyle = "rgba(255,255,255,0.9)"; g.lineWidth = 14; g.beginPath(); g.arc(150, 150, 70, 3.6, 4.6); g.stroke();
};

export const bolsa = (g: G) => { // bolsita de monedas, 220x240
  g.beginPath(); g.moveTo(70, 70); g.quadraticCurveTo(10, 150, 40, 210); g.quadraticCurveTo(110, 240, 180, 210); g.quadraticCurveTo(210, 150, 150, 70); g.closePath(); rellena(g, "#b5853f");
  rr(g, 62, 54, 96, 26, 10); rellena(g, "#8a5a2a", 8);
  g.beginPath(); g.ellipse(110, 34, 34, 22, 0, 0, 7); rellena(g, "#b5853f", 8);
  for (const [x, y] of [[90, 26], [125, 22]]) { g.beginPath(); g.arc(x, y, 14, 0, 7); rellena(g, DORADO, 6); }
};

export const periodico = (g: G) => { // periódico de 1934 con anuncio grande de Papá Noel, texto ilegible, 900x1150
  rr(g, 10, 10, 880, 1130, 6); rellena(g, "#ece4d0", 12);
  g.fillStyle = "#2a2622"; g.fillRect(50, 50, 800, 90);
  g.fillStyle = "#ece4d0"; for (let i = 0; i < 9; i++) g.fillRect(90 + i * 82, 76, 50, 38);
  g.fillStyle = "#2a2622"; g.fillRect(50, 160, 800, 8);
  for (let c = 0; c < 3; c++) garabatos(g, 60 + c * 270, 200, 240, 6, 28, "#6a645a", 7);
  rr(g, 60, 400, 780, 560, 6); rellena(g, "#f5eedd", 8);
  caraNoel(g, 450, 580, 120);
  garabatos(g, 120, 900, 660, 2, 30, "#6a645a", 9);
  for (let c = 0; c < 3; c++) garabatos(g, 60 + c * 270, 1000, 240, 4, 28, "#6a645a", 7);
};

export const figurita = (g: G, e: { brilla: boolean }) => { // figurita de encuesta, 160x260
  g.beginPath(); g.arc(80, 60, 44, 0, 7); rellena(g, e.brilla ? "#ffe9a8" : "#cfc6b8");
  rr(g, 30, 112, 100, 136, 40); rellena(g, e.brilla ? DORADO : "#a89f92");
};

export const silbato = (g: G) => { // 160x110
  rr(g, 20, 30, 100, 60, 28); rellena(g, "#c0c4cc"); g.beginPath(); g.arc(110, 60, 30, 0, 7); rellena(g, "#c0c4cc");
};
