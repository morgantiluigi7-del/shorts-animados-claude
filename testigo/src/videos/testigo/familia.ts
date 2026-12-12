// Reparto humano de los Shorts: mismo lenguaje gráfico que el Testigo (contorno negro grueso, colores planos, cara
// sencilla de ojos ovalados y cejas gruesas) pero con piel, pelo y ropa propios para que el Testigo destaque.
// Lienzo de diseño ANCHO x 1000, pies en y = 975, igual que personaje.ts.
import { TINTA, Cara, Pose, ANCHO } from "./personaje";

type P2 = [number, number];
const rad = (d: number) => (d * Math.PI) / 180;

export type Ficha = {
  nombre: string;
  piel: string; pelo: string; peinado: "calvo_lados" | "corto" | "melena" | "mono" | "flequillo" | "rizos" | "cresta";
  camisa: string; pantalon: string; zapato: string;
  alto: number;      // 1 = adulto (3,5 cabezas); niños ~0,62
  ancho: number;     // 1 = normal; >1 = más robusto
  bigote?: string; gafas?: boolean; barba?: string; jersey?: string; collar?: string; pendientes?: string;
};

export const FAMILIA: Record<string, Ficha> = {
  abuelo: { nombre: "Abuelo Paco", piel: "#f2c9a4", pelo: "#e8e6e1", peinado: "calvo_lados", camisa: "#5b6b4a", jersey: "#7a3b2e", pantalon: "#3b3a40", zapato: "#2a1d18", alto: 0.95, ancho: 1.15, bigote: "#ecebe6", gafas: true },
  primo: { nombre: "Primo Javi", piel: "#eab48c", pelo: "#3a2418", peinado: "cresta", camisa: "#2f6fb5", pantalon: "#2b3550", zapato: "#f2f0ea", alto: 1.02, ancho: 0.95 },
  tia: { nombre: "Tía Mari", piel: "#f5cfae", pelo: "#7a3a1e", peinado: "melena", camisa: "#b0306a", pantalon: "#2d2a3a", zapato: "#5a1e2e", alto: 0.95, ancho: 1.05, pendientes: "#D6B26E", collar: "#D6B26E" },
  cunado: { nombre: "Cuñado Toni", piel: "#e2a982", pelo: "#1e1a1a", peinado: "corto", camisa: "#d9d4c4", jersey: "#2c4a3a", pantalon: "#4a3a2a", zapato: "#1d1512", alto: 1.04, ancho: 1.2, barba: "#2a2220" },
  padre: { nombre: "Padre", piel: "#efbf98", pelo: "#4a3020", peinado: "corto", camisa: "#3d5a8a", pantalon: "#2a2f3a", zapato: "#22180f", alto: 1.0, ancho: 1.05, gafas: true },
  nina: { nombre: "Niña", piel: "#f3c8a2", pelo: "#2e1a12", peinado: "mono", camisa: "#e0463c", pantalon: "#2f4f8a", zapato: "#f0eee8", alto: 0.62, ancho: 0.9 },
  nino: { nombre: "Niño", piel: "#d9a07a", pelo: "#1e1410", peinado: "flequillo", camisa: "#2e8a57", pantalon: "#3a3a52", zapato: "#e04a3c", alto: 0.6, ancho: 0.9 },
  // reparto histórico (Short Papá Noel vs Reyes): magos sin corona (Mateo no dice que fueran reyes) y el obispo Nicolás
  melchor: { nombre: "Mago 1", piel: "#f2c9a4", pelo: "#e8e6e1", peinado: "calvo_lados", camisa: "#5b2a7a", pantalon: "#5b2a7a", zapato: "#2a1d18", alto: 1.0, ancho: 1.1, barba: "#ecebe6", collar: "#D6B26E" },
  gaspar: { nombre: "Mago 2", piel: "#eab48c", pelo: "#a0522d", peinado: "rizos", camisa: "#b8402e", pantalon: "#b8402e", zapato: "#2a1d18", alto: 1.02, ancho: 1.05, barba: "#a0522d", collar: "#D6B26E" },
  baltasar: { nombre: "Mago 3", piel: "#6b3e26", pelo: "#1a1210", peinado: "corto", camisa: "#2e7d5b", pantalon: "#2e7d5b", zapato: "#2a1d18", alto: 1.04, ancho: 1.05, barba: "#1a1210", collar: "#D6B26E" },
  obispo: { nombre: "Nicolás", piel: "#f2c9a4", pelo: "#ecebe6", peinado: "calvo_lados", camisa: "#b8262c", pantalon: "#b8262c", zapato: "#3a2418", alto: 1.0, ancho: 1.1, barba: "#f4f2ee", collar: "#D6B26E" },
};

const linea = (g: CanvasRenderingContext2D, pts: P2[], w: number, col = TINTA) => {
  g.lineCap = "round"; g.lineJoin = "round"; g.strokeStyle = col; g.lineWidth = w;
  g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
};
const elipse = (g: CanvasRenderingContext2D, cx: number, cy: number, rx: number, ry: number, fill: string | null, ol = 0, rot = 0) => {
  g.beginPath(); g.ellipse(cx, cy, rx, ry, rot, 0, Math.PI * 2);
  if (fill) { g.fillStyle = fill; g.fill(); }
  if (ol) { g.lineWidth = ol; g.strokeStyle = TINTA; g.stroke(); }
};
const forma = (g: CanvasRenderingContext2D, pts: P2[], fill: string, ol = 10) => {
  g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath();
  g.fillStyle = fill; g.fill(); g.lineWidth = ol; g.strokeStyle = TINTA; g.lineJoin = "round"; g.stroke();
};

/** dibuja a un miembro de la familia. Pose compartida con el Testigo (cara, mira, brazos, rebote...). */
export function dibujaPersona(g: CanvasRenderingContext2D, f: Ficha, p: Pose) {
  const cx = ANCHO / 2, suelo = 965 - p.rebote;
  const H = 820 * f.alto;                  // altura total en unidades
  const R = 108 * (0.85 + 0.15 * f.alto) * (f.alto < 0.8 ? 1.25 : 1); // los niños, cabeza más grande en proporción
  const cabY = suelo - H + R;
  const hombroY = cabY + R + 28, cadera = hombroY + H * 0.34, w = 70 * f.ancho;
  const ropaArriba = f.jersey ?? f.camisa;
  // ---- piernas y zapatos ----
  const s = p.paso ? Math.sin(p.paso * Math.PI * 2) : 0;
  for (const l of [-1, 1] as const) {
    const lift = Math.max(0, s * l) * 24;
    const fin: P2 = [cx + l * 30 * f.ancho + s * l * 34, suelo - 22 - lift];
    linea(g, [[cx + l * 26 * f.ancho, cadera - 10], fin], 46 * Math.min(1.2, f.ancho), TINTA);
    linea(g, [[cx + l * 26 * f.ancho, cadera - 10], fin], 32 * Math.min(1.2, f.ancho), f.pantalon);
    elipse(g, fin[0] + l * 16, fin[1] + 14, 40, 20, f.zapato, 8);
  }
  // ---- brazos con manga y mano de piel ----
  const brazo = (l: -1 | 1, [a1, a2]: [number, number]) => {
    const L1 = 95 * f.alto + 20, L2 = 90 * f.alto + 18, hx = cx + l * (w - 8), hy = hombroY + 16;
    const b1 = rad(a1 + 10), b2 = rad(a1 + 10 + a2);
    const ex = hx + l * Math.sin(b1) * L1, ey = hy + Math.cos(b1) * L1;
    const mx = ex + l * Math.sin(b2) * L2, my = ey + Math.cos(b2) * L2;
    linea(g, [[hx, hy], [ex, ey], [mx, my]], 40, TINTA);
    linea(g, [[hx, hy], [ex, ey], [mx, my]], 28, ropaArriba);
    elipse(g, mx, my, 22, 21, f.piel, 8);
  };
  brazo(-1, p.brazoI); brazo(1, p.brazoD);
  // ---- tronco ----
  forma(g, [[cx - w, hombroY + 10], [cx + w, hombroY + 10], [cx + w * 1.05, cadera], [cx - w * 1.05, cadera]], ropaArriba, 12);
  if (f.jersey) { forma(g, [[cx - 26, hombroY + 8], [cx + 26, hombroY + 8], [cx, hombroY + 60]], f.camisa, 7); linea(g, [[cx - w * 1.02, cadera - 22], [cx + w * 1.02, cadera - 22]], 6); }
  if (f.collar) { g.beginPath(); g.arc(cx, hombroY + 8, 36, rad(20), rad(160)); g.lineWidth = 7; g.strokeStyle = f.collar; g.stroke(); }
  // ---- cabeza ----
  g.save(); g.translate(cx + p.mira * 8, cabY); g.rotate(rad(p.inclina));
  // pelo de atrás
  if (f.peinado === "melena") { g.beginPath(); g.moveTo(-R * 1.15, R * 1.1); g.quadraticCurveTo(-R * 1.35, -R * 1.25, 0, -R * 1.12); g.quadraticCurveTo(R * 1.35, -R * 1.25, R * 1.15, R * 1.1); g.quadraticCurveTo(0, R * 0.95, -R * 1.15, R * 1.1); g.closePath(); g.fillStyle = f.pelo; g.fill(); g.lineWidth = 10; g.strokeStyle = TINTA; g.stroke(); }
  if (f.peinado === "mono") elipse(g, R * 0.9, -R * 0.5, R * 0.42, R * 0.42, f.pelo, 9);
  elipse(g, 0, 0, R, R * 1.02, f.piel, 12);
  elipse(g, -R * 1.0, R * 0.1, R * 0.16, R * 0.24, f.piel, 8); elipse(g, R * 1.0, R * 0.1, R * 0.16, R * 0.24, f.piel, 8); // orejas
  if (f.pendientes) { elipse(g, -R * 1.0, R * 0.42, 7, 7, f.pendientes, 4); elipse(g, R * 1.0, R * 0.42, 7, 7, f.pendientes, 4); }
  // pelo de delante
  const casco = (y0: number) => { g.save(); g.beginPath(); g.ellipse(0, 0, R + 4, R * 1.02 + 4, 0, Math.PI, 2 * Math.PI); g.lineTo(R + 4, y0); g.lineTo(-R - 4, y0); g.closePath(); g.clip(); };
  switch (f.peinado) {
    case "calvo_lados":
      for (const l of [-1, 1]) { g.beginPath(); g.moveTo(l * R * 0.98, -R * 0.35); g.quadraticCurveTo(l * R * 1.18, 0, l * R * 0.98, R * 0.35); g.lineWidth = 22; g.strokeStyle = f.pelo; g.lineCap = "round"; g.stroke(); }
      g.beginPath(); g.ellipse(-R * 0.35, -R * 0.62, R * 0.2, R * 0.1, rad(-20), 0, 7); g.fillStyle = "rgba(255,255,255,0.35)"; g.fill();
      break;
    case "corto": casco(-R * 0.45); g.fillStyle = f.pelo; g.fillRect(-R - 8, -R - 8, 2 * R + 16, R * 0.62); g.restore(); g.beginPath(); g.ellipse(0, 0, R, R * 1.02, 0, Math.PI * 1.05, Math.PI * 1.95); g.lineWidth = 12; g.strokeStyle = TINTA; g.stroke(); break;
    case "cresta": casco(-R * 0.5); g.fillStyle = f.pelo; g.fillRect(-R - 8, -R - 8, 2 * R + 16, R * 0.6); g.restore();
      forma(g, [[-R * 0.5, -R * 0.82], [-R * 0.2, -R * 1.35], [0, -R * 0.95], [R * 0.25, -R * 1.4], [R * 0.45, -R * 0.85]], f.pelo, 9); break;
    case "melena": casco(-R * 0.3); g.fillStyle = f.pelo; g.fillRect(-R - 8, -R - 8, 2 * R + 16, R * 0.75); g.restore(); break;
    case "mono": casco(-R * 0.4); g.fillStyle = f.pelo; g.fillRect(-R - 8, -R - 8, 2 * R + 16, R * 0.66); g.restore(); break;
    case "flequillo": casco(-R * 0.25); g.fillStyle = f.pelo; g.fillRect(-R - 8, -R - 8, 2 * R + 16, R * 0.8); g.restore(); break;
    case "rizos": for (let k = 0; k < 9; k++) { const a = Math.PI * (1 + k / 8); elipse(g, Math.cos(a) * R * 0.9, Math.sin(a) * R * 0.95, R * 0.28, R * 0.28, f.pelo, 7); } break;
  }
  // cara (mismo repertorio que el Testigo, a escala)
  const k = R / 150, ox = p.mira * 30 * k, ex = 48 * k, ey = 4 * k;
  const ojos = (rx: number, ry: number) => {
    for (const l of [-1, 1]) {
      if (p.parpadeo) { g.beginPath(); g.arc(ox + l * ex, ey, 16 * k, rad(20), rad(160)); g.lineWidth = 8; g.strokeStyle = TINTA; g.stroke(); continue; }
      elipse(g, ox + l * ex, ey, rx * k, ry * k, TINTA);
      elipse(g, ox + l * ex - rx * k * 0.3, ey - ry * k * 0.45, rx * k * 0.3, ry * k * 0.22, "#ffffff");
    }
  };
  const ceja = (l: number, dy: number, rot: number) => { g.save(); g.translate(ox + l * ex, ey - 44 * k + dy * k); g.rotate(rad(rot * l)); linea(g, [[-22 * k, 4 * k], [0, -4 * k], [22 * k, 4 * k]], 10, f.peinado === "calvo_lados" ? "#9a958c" : TINTA); g.restore(); };
  const boca = (c: Cara) => {
    g.lineWidth = 9; g.strokeStyle = TINTA; g.lineCap = "round";
    if (c === "sorpresa") { elipse(g, ox, 64 * k, 16 * k, 22 * k, "#2a0f12", 6); return; }
    if (c === "sonrisa") { g.beginPath(); g.moveTo(ox - 40 * k, 48 * k); g.quadraticCurveTo(ox, 110 * k, ox + 40 * k, 48 * k); g.closePath(); g.fillStyle = "#2a0f12"; g.fill(); g.stroke(); return; }
    if (c === "duda") { linea(g, [[ox - 28 * k, 70 * k], [ox + 28 * k, 62 * k]], 9); return; }
    if (c === "picaro") { g.beginPath(); g.moveTo(ox - 34 * k, 60 * k); g.quadraticCurveTo(ox, 84 * k, ox + 36 * k, 52 * k); g.stroke(); return; }
    g.beginPath(); g.moveTo(ox - 30 * k, 56 * k); g.quadraticCurveTo(ox, 80 * k, ox + 30 * k, 56 * k); g.stroke();
  };
  ojos(14, 20);
  if (p.cara === "sorpresa") { ceja(-1, -16, -4); ceja(1, -16, -4); } else if (p.cara === "duda") { ceja(-1, 0, 10); ceja(1, -14, -8); } else if (p.cara === "picaro") { ceja(-1, 4, 16); ceja(1, 4, 16); } else { ceja(-1, 0, 4); ceja(1, 0, 4); }
  elipse(g, ox, 30 * k, 12 * k, 10 * k, "rgba(190,90,70,0.35)"); // nariz
  if (f.barba) { g.save(); g.beginPath(); g.ellipse(0, 0, R, R * 1.02, 0, 0.2 * Math.PI, 0.8 * Math.PI); g.closePath(); g.fillStyle = f.barba; g.globalAlpha = 0.55; g.fill(); g.restore(); }
  boca(p.cara);
  if (f.bigote) { forma(g, [[ox - 44 * k, 50 * k], [ox, 34 * k], [ox + 44 * k, 50 * k], [ox, 46 * k]], f.bigote, 7); }
  if (f.gafas) { for (const l of [-1, 1]) elipse(g, ox + l * ex, ey, 30 * k, 26 * k, null, 7); linea(g, [[ox - ex + 30 * k, ey], [ox + ex - 30 * k, ey]], 6); }
  g.restore();
}
